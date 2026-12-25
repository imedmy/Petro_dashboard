# -*- coding: utf-8 -*-
# core/permissions_views.py   [UPGRADE-PERM]
"""Gestion des permissions par MODULE : matrice utilisateur x pages (Consultation / Ajout / Modification / Suppression)."""
import json

from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_POST

from .models import Module, Page, PermissionMatrix
from .permissions import is_admin, user_matrix


def _flags(c, i, u, d):
    c, i, u, d = bool(c), bool(i), bool(u), bool(d)
    if i or u or d:
        c = True                      # tout droit d'écriture suppose la consultation
    return c, i, u, d


@login_required
def permissions_matrix_view(request):
    User = get_user_model()
    q = request.GET.get('q', '').strip()
    users = User.objects.all().order_by('username')
    if q:
        users = users.filter(Q(username__icontains=q) | Q(first_name__icontains=q) | Q(last_name__icontains=q))
    selected = None
    if request.GET.get('user_id'):
        selected = get_object_or_404(User, pk=request.GET['user_id'])
    modules = []
    if selected:
        matrix = {p.page_id: p for p in PermissionMatrix.objects.filter(user=selected)}
        editor_matrix = {} if is_admin(request.user) else user_matrix(request.user)
        for mod in Module.objects.filter(is_active=True).order_by('order'):
            rows = []
            for page in Page.objects.filter(module=mod, is_active=True).order_by('order'):
                pm = matrix.get(page.id)
                em = editor_matrix.get(page.id)
                can_edit = is_admin(request.user) or bool(em)
                rows.append({'page': page, 'c': bool(pm and pm.can_consulte), 'i': bool(pm and pm.can_insert),
                             'u': bool(pm and pm.can_update), 'd': bool(pm and pm.can_delete),
                             'editable': can_edit,
                             'max_i': is_admin(request.user) or bool(em and em.can_insert),
                             'max_u': is_admin(request.user) or bool(em and em.can_update),
                             'max_d': is_admin(request.user) or bool(em and em.can_delete)})
            if rows:
                nb = sum(1 for r in rows if r['c'])
                modules.append({'module': mod, 'rows': rows, 'granted': nb, 'total': len(rows)})
    return render(request, 'core/permissions.html', {
        'users': users, 'selected_user': selected, 'selected_is_admin': bool(selected and is_admin(selected)),
        'modules': modules, 'query': q, 'title': 'Gestion des permissions',
    })


def _apply(editor, target, items):
    """Enregistre les droits (un non-admin ne peut pas donner plus que ce qu'il possède)."""
    editor_admin = is_admin(editor)
    em = {} if editor_admin else user_matrix(editor)
    valid = set(Page.objects.values_list('id', flat=True))
    saved = 0
    with transaction.atomic():
        for it in items:
            try:
                pid = int(it.get('page_id'))
            except (TypeError, ValueError):
                continue
            if pid not in valid:
                continue
            c, i, u, d = _flags(it.get('c'), it.get('i'), it.get('u'), it.get('d'))
            if not editor_admin:
                e = em.get(pid)
                if not e:
                    continue
                c, i, u, d = c and e.can_consulte, i and e.can_insert, u and e.can_update, d and e.can_delete
            PermissionMatrix.objects.update_or_create(user=target, page_id=pid, defaults={
                'can_consulte': c, 'can_insert': i, 'can_update': u, 'can_delete': d})
            saved += 1
    return saved


@login_required
@require_POST
def api_save_permissions_bulk(request):
    try:
        data = json.loads(request.body.decode('utf-8'))
        target = get_object_or_404(get_user_model(), pk=int(data['user_id']))
    except (ValueError, KeyError, TypeError):
        return JsonResponse({'success': False, 'error': 'Requête invalide'}, status=400)
    if is_admin(target):
        return JsonResponse({'success': False, 'error': "Les administrateurs ont toujours tous les droits."}, status=400)
    n = _apply(request.user, target, data.get('items', []))
    return JsonResponse({'success': True, 'saved': n})


@login_required
@require_POST
def api_copy_permissions(request):
    try:
        data = json.loads(request.body.decode('utf-8'))
        User = get_user_model()
        src = get_object_or_404(User, pk=int(data['from_user']))
        dst = get_object_or_404(User, pk=int(data['to_user']))
    except (ValueError, KeyError, TypeError):
        return JsonResponse({'success': False, 'error': 'Requête invalide'}, status=400)
    if is_admin(dst):
        return JsonResponse({'success': False, 'error': "Utilisateur de destination = administrateur."}, status=400)
    items = [{'page_id': p.page_id, 'c': p.can_consulte, 'i': p.can_insert, 'u': p.can_update, 'd': p.can_delete}
             for p in PermissionMatrix.objects.filter(user=src)]
    n = _apply(request.user, dst, items)
    return JsonResponse({'success': True, 'saved': n})
