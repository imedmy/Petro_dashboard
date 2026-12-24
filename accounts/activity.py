# -*- coding: utf-8 -*-
# accounts/activity.py   [UPGRADE-ADMIN]
"""Fonctions utilitaires pour le suivi des sessions."""
import ipaddress
import re
from datetime import timedelta

from django.conf import settings
from django.contrib.sessions.models import Session
from django.db.models import F
from django.utils import timezone

from .models_sessions import UserSession

ONLINE_SECONDS = getattr(settings, 'USER_ONLINE_SECONDS', 300)      # < 5 min  -> "En ligne"


# --------------------------------------------------------------------------- #
#  Adresse IP / navigateur
# --------------------------------------------------------------------------- #
def client_ip(request):
    """IP du client. X-Forwarded-For n'est lu que si USER_TRACKING_TRUST_PROXY = True."""
    raw = None
    if getattr(settings, 'USER_TRACKING_TRUST_PROXY', False):
        xff = request.META.get('HTTP_X_FORWARDED_FOR')
        if xff:
            raw = xff.split(',')[0].strip()
    raw = raw or request.META.get('REMOTE_ADDR') or ''
    try:
        return str(ipaddress.ip_address(raw))
    except ValueError:
        return None


def parse_user_agent(ua):
    """Retourne (navigateur, système, type d'appareil) à partir du User-Agent."""
    ua = ua or ''
    if not ua:
        return 'Inconnu', 'Inconnu', 'PC'
    if 'Edg/' in ua or 'Edge/' in ua:
        browser = 'Edge'
    elif 'OPR/' in ua or 'Opera' in ua:
        browser = 'Opera'
    elif 'Firefox/' in ua:
        browser = 'Firefox'
    elif 'Chrome/' in ua or 'CriOS' in ua:
        browser = 'Chrome'
    elif 'Safari/' in ua:
        browser = 'Safari'
    elif 'MSIE' in ua or 'Trident/' in ua:
        browser = 'Internet Explorer'
    else:
        browser = 'Autre'
    m = re.search(r'(Edg|Edge|OPR|Firefox|Chrome|CriOS|Version)/(\d+)', ua)
    if m and browser != 'Autre':
        browser += ' ' + m.group(2)

    if 'Windows NT 10' in ua:
        os_name = 'Windows 10/11'
    elif 'Windows NT 6.3' in ua:
        os_name = 'Windows 8.1'
    elif 'Windows NT 6.1' in ua:
        os_name = 'Windows 7'
    elif 'Windows' in ua:
        os_name = 'Windows'
    elif 'Android' in ua:
        os_name = 'Android'
    elif 'iPhone' in ua or 'iPad' in ua or 'iPod' in ua:
        os_name = 'iOS'
    elif 'Mac OS X' in ua or 'Macintosh' in ua:
        os_name = 'macOS'
    elif 'Linux' in ua or 'X11' in ua:
        os_name = 'Linux'
    else:
        os_name = 'Inconnu'

    if 'iPad' in ua or 'Tablet' in ua:
        device = 'Tablette'
    elif 'Mobi' in ua or 'iPhone' in ua or 'Android' in ua:
        device = 'Mobile'
    else:
        device = 'PC'
    return browser, os_name, device


# --------------------------------------------------------------------------- #
#  Etat des sessions
# --------------------------------------------------------------------------- #
def alive_session_keys(now=None):
    now = now or timezone.now()
    return set(Session.objects.filter(expire_date__gt=now).values_list('session_key', flat=True))


def reconcile(now=None):
    """Ferme (motif « expirée ») les sessions suivies dont la session Django n'existe plus."""
    now = now or timezone.now()
    alive = alive_session_keys(now)
    dead_ids = [pk for pk, key in UserSession.objects.filter(ended_at__isnull=True)
                .values_list('pk', 'session_key') if key not in alive]
    if dead_ids:
        UserSession.objects.filter(pk__in=dead_ids, ended_at__isnull=True).update(
            ended_at=F('last_activity'), end_reason=UserSession.END_EXPIRED)
    return alive


def status_of(last_activity, now=None):
    """'online' (activité récente) ou 'idle' (session ouverte mais inactive)."""
    now = now or timezone.now()
    return 'online' if (now - last_activity) <= timedelta(seconds=ONLINE_SECONDS) else 'idle'


def end_session(us, by=None, reason=UserSession.END_FORCED):
    """Détruit la session Django (l'utilisateur est expulsé à sa prochaine requête)."""
    Session.objects.filter(session_key=us.session_key).delete()
    if us.ended_at is None:
        us.ended_at = timezone.now()
        us.end_reason = reason
        us.ended_by = by
        us.notified = False
        us.save(update_fields=['ended_at', 'end_reason', 'ended_by', 'notified'])


def end_all_sessions_of(user, by=None, reason=UserSession.END_FORCED, except_key=None):
    """Expulse toutes les sessions ouvertes d'un utilisateur. Retourne le nombre de sessions fermées."""
    alive = alive_session_keys()
    n = 0
    for us in UserSession.objects.filter(user=user, ended_at__isnull=True):
        if except_key and us.session_key == except_key:
            continue
        if us.session_key in alive:
            n += 1
        end_session(us, by=by, reason=reason)
    # sessions Django non suivies (ouvertes avant l'installation du suivi)
    n += _purge_untracked_sessions(user, except_key)
    return n


def _purge_untracked_sessions(user, except_key=None):
    """Supprime les sessions Django de l'utilisateur absentes de UserSession."""
    tracked = set(UserSession.objects.filter(user=user).values_list('session_key', flat=True))
    uid = str(user.pk)
    removed = 0
    for s in Session.objects.filter(expire_date__gt=timezone.now()):
        if s.session_key in tracked or s.session_key == except_key:
            continue
        try:
            if str(s.get_decoded().get('_auth_user_id')) == uid:
                s.delete()
                removed += 1
        except Exception:
            continue
    return removed
