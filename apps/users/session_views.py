# -*- coding: utf-8 -*-
# apps/users/session_views.py   [UPGRADE-ADMIN]
"""
Interface « Administration > Sessions & connexions » (réservée aux administrateurs).

  /users/sessions/                      page
  /users/api/sessions/                  données JSON (rafraîchies automatiquement)
  /users/api/sessions/<id>/kick/        déconnecter UNE session
  /users/api/sessions/user/<id>/kick/   déconnecter TOUTES les sessions d'un utilisateur
  /users/api/sessions/user/<id>/block/  bloquer / débloquer le compte
  /users/api/sessions/kick-others/      déconnecter tout le monde sauf moi
"""
from functools import wraps

from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from accounts.activity import (ONLINE_SECONDS, end_all_sessions_of, end_session,
                               parse_user_agent, reconcile, status_of)
from accounts.models_sessions import UserSession

User = get_user_model()
HISTORY_LIMIT = 200


# --------------------------------------------------------------------------- #
#  Contrôle d'accès : administrateur / personnel autorisé uniquement
# --------------------------------------------------------------------------- #
def is_manager(user):
    return user.is_authenticated and user.is_active and (user.is_superuser or user.is_staff)


def manager_required(api=False):
    def deco(view):
        @wraps(view)
        @login_required
        def wrapper(request, *args, **kwargs):
            if not is_manager(request.user):
                if api:
                    return JsonResponse({'ok': False, 'message': "Accès réservé à l'administrateur."}, status=403)
                return redirect('core:forbidden')
            return view(request, *args, **kwargs)
        return wrapper
    return deco


def _can_act_on(actor, target):
    """Un administrateur ne peut pas agir sur lui-même ; seul un superuser agit sur un superuser."""
    if actor.pk == target.pk:
        return False, "Vous ne pouvez pas agir sur votre propre compte."
    if target.is_superuser and not actor.is_superuser:
        return False, "Seul un super-administrateur peut agir sur ce compte."
    return True, ''


# --------------------------------------------------------------------------- #
#  Sérialisation
# --------------------------------------------------------------------------- #
def _fmt(dt):
    return timezone.localtime(dt).strftime('%d/%m/%Y %H:%M:%S') if dt else ''


def _duration(seconds):
    seconds = max(int(seconds), 0)
    d, r = divmod(seconds, 86400)
    h, r = divmod(r, 3600)
    m, s = divmod(r, 60)
    if d:
        return f'{d} j {h} h'
    if h:
        return f'{h} h {m:02d} min'
    if m:
        return f'{m} min {s:02d} s'
    return f'{s} s'


def _full_name(u):
    return (u.get_full_name() or '').strip()


def _session_dict(us, now, me_key, status=None):
    browser, os_name, device = parse_user_agent(us.user_agent)
    end = us.ended_at or now
    return {
        'id': us.pk,
        'user_id': us.user_id,
        'username': us.user.username,
        'full_name': _full_name(us.user),
        'is_staff': us.user.is_staff or us.user.is_superuser,
        'status': status or '',
        'ip': us.ip_address or '—',
        'session_key': us.session_key,
        'browser': browser, 'os': os_name, 'device': device,
        'user_agent': us.user_agent,
        'login_at': _fmt(us.login_at),
        'last_activity': _fmt(us.last_activity),
        'idle_seconds': int((now - us.last_activity).total_seconds()),
        'idle_text': _duration((now - us.last_activity).total_seconds()),
        'duration_text': _duration((end - us.login_at).total_seconds()),
        'last_path': us.last_path,
        'requests': us.request_count,
        'ended_at': _fmt(us.ended_at),
        'end_reason': us.end_reason,
        'end_reason_label': dict(UserSession.END_REASONS).get(us.end_reason, ''),
        'ended_by': us.ended_by.username if us.ended_by_id else '',
        'is_me': us.session_key == me_key,
    }


def build_snapshot(request):
    now = timezone.now()
    alive = reconcile(now)
    me_key = request.session.session_key

    open_rows = list(UserSession.objects.filter(ended_at__isnull=True)
                     .select_related('user', 'ended_by').order_by('-last_activity'))
    sessions = []
    state_by_user = {}
    rank = {'idle': 1, 'online': 2}
    for us in open_rows:
        if us.session_key not in alive:
            continue
        st = status_of(us.last_activity, now)
        sessions.append(_session_dict(us, now, me_key, st))
        if rank[st] > rank.get(state_by_user.get(us.user_id, ''), 0):
            state_by_user[us.user_id] = st

    # dernière connexion connue de chaque utilisateur
    last_rows = {}
    for r in (UserSession.objects.order_by('-last_activity')
              .values('user_id', 'ip_address', 'last_activity', 'session_key', 'user_agent', 'end_reason')[:5000]):
        last_rows.setdefault(r['user_id'], r)
    open_count = {}
    for s in sessions:
        open_count[s['user_id']] = open_count.get(s['user_id'], 0) + 1

    users = []
    for u in User.objects.all().order_by('username'):
        last = last_rows.get(u.pk)
        if not u.is_active:
            state = 'blocked'
        else:
            state = state_by_user.get(u.pk, 'offline')
        last_dt = last['last_activity'] if last else u.last_login
        browser = os_name = ''
        if last:
            browser, os_name, _d = parse_user_agent(last['user_agent'])
        users.append({
            'id': u.pk, 'username': u.username, 'full_name': _full_name(u),
            'email': u.email or '', 'is_staff': u.is_staff or u.is_superuser,
            'is_superuser': u.is_superuser, 'is_active': u.is_active,
            'status': state, 'open_sessions': open_count.get(u.pk, 0),
            'last_seen': _fmt(last_dt) if last_dt else '',
            'last_seen_ago': _duration((now - last_dt).total_seconds()) if last_dt else '',
            'last_ip': (last['ip_address'] if last else '') or '',
            'last_browser': f'{browser} / {os_name}' if browser else '',
            'last_login': _fmt(u.last_login),
            'is_me': u.pk == request.user.pk,
        })

    history = [_session_dict(us, now, me_key)
               for us in (UserSession.objects.filter(ended_at__isnull=False)
                          .select_related('user', 'ended_by').order_by('-ended_at')[:HISTORY_LIMIT])]

    online_users = sum(1 for v in state_by_user.values() if v == 'online')
    idle_users = sum(1 for v in state_by_user.values() if v == 'idle')
    return {
        'ok': True,
        'now': _fmt(now),
        'online_seconds': ONLINE_SECONDS,
        'summary': {
            'online': online_users,
            'idle': idle_users,
            'offline': sum(1 for u in users if u['status'] == 'offline'),
            'blocked': sum(1 for u in users if u['status'] == 'blocked'),
            'sessions': len(sessions),
            'accounts': len(users),
        },
        'sessions': sessions,
        'users': users,
        'history': history,
    }


# --------------------------------------------------------------------------- #
#  Vues
# --------------------------------------------------------------------------- #
@manager_required()
def sessions_page(request):
    return render(request, 'users/sessions.html', {
        'title': 'Sessions et connexions',
        'online_minutes': max(ONLINE_SECONDS // 60, 1),
    })


@manager_required(api=True)
@require_GET
def api_sessions(request):
    return JsonResponse(build_snapshot(request))


@manager_required(api=True)
@require_POST
def api_kick_session(request, pk):
    us = get_object_or_404(UserSession.objects.select_related('user'), pk=pk)
    if us.session_key == request.session.session_key:
        return JsonResponse({'ok': False, 'message': "Vous ne pouvez pas fermer votre propre session."}, status=400)
    ok, msg = _can_act_on(request.user, us.user)
    if not ok:
        return JsonResponse({'ok': False, 'message': msg}, status=403)
    end_session(us, by=request.user, reason=UserSession.END_FORCED)
    return JsonResponse({'ok': True, 'message': f"Session de « {us.user.username} » fermée."})


@manager_required(api=True)
@require_POST
def api_kick_user(request, user_id):
    target = get_object_or_404(User, pk=user_id)
    ok, msg = _can_act_on(request.user, target)
    if not ok:
        return JsonResponse({'ok': False, 'message': msg}, status=403)
    n = end_all_sessions_of(target, by=request.user, reason=UserSession.END_FORCED)
    return JsonResponse({'ok': True, 'message': f"{n} session(s) de « {target.username} » fermée(s)."})


@manager_required(api=True)
@require_POST
def api_toggle_block(request, user_id):
    target = get_object_or_404(User, pk=user_id)
    ok, msg = _can_act_on(request.user, target)
    if not ok:
        return JsonResponse({'ok': False, 'message': msg}, status=403)
    if target.is_active:
        target.is_active = False
        target.save(update_fields=['is_active'])
        end_all_sessions_of(target, by=request.user, reason=UserSession.END_BLOCKED)
        message = f"Le compte « {target.username} » est bloqué et ses sessions sont fermées."
    else:
        target.is_active = True
        target.save(update_fields=['is_active'])
        message = f"Le compte « {target.username} » est débloqué."
    return JsonResponse({'ok': True, 'message': message, 'is_active': target.is_active})


@manager_required(api=True)
@require_POST
def api_kick_others(request):
    me_key = request.session.session_key
    total = 0
    for u in User.objects.filter(tracked_sessions__ended_at__isnull=True).distinct():
        ok, _msg = _can_act_on(request.user, u)
        if ok:
            total += end_all_sessions_of(u, by=request.user, reason=UserSession.END_FORCED, except_key=me_key)
    return JsonResponse({'ok': True, 'message': f"{total} session(s) fermée(s)."})
