# -*- coding: utf-8 -*-
# core/permissions.py   [UPGRADE-PERM]
"""
Permissions par MODULE / PAGE  (tables core_module, core_page, core_permissionmatrix)
=====================================================================================

  Module  ->  Pages (interfaces)  ->  PermissionMatrix (utilisateur x page : C / I / U / D)

* ``Page.route_patterns``  : motifs de noms de routes (``namespace:nom``, jokers ``*``,
  filtre optionnel ``?ref=centres``) rattachés à la page.
* ``Module.shared_patterns``: routes partagées (APIs communes) : autorisées si
  l'utilisateur a le droit sur AU MOINS UNE page du module.
* ``PermissionMiddleware``  : applique les droits à CHAQUE requête
    - GET / HEAD ................. droit « consultation » ;
    - routes « create/add/upload » .. droit « ajout » (même en GET : affichage du formulaire) ;
    - routes « update/edit/save »   .. droit « modification » ;
    - routes « delete/kick/kill »   .. droit « suppression » ;
    - POST « de lecture » (ajax, export, recherche) -> « consultation ».
* Les administrateurs (``is_superuser`` ou ``is_staff``) ont TOUS les droits.
* Une route non rattachée à une page est refusée aux non-administrateurs
  (``PETRO_PERMISSIONS_UNMAPPED = 'deny'`` par défaut ; mettre ``'allow'`` pour tolérer).
"""
import fnmatch
import logging
import re
import time

from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import redirect

logger = logging.getLogger('core.permissions')

PUBLIC_NAMESPACES = {'accounts', 'Magasin_SITEP', 'admin'}
PUBLIC_NAMES = {'login', 'logout', 'home', 'set_language', 'core:forbidden', 'core:page',
                'core:get_notifications', 'core:mark_notification_as_read'}

WRITE_TOKENS = {
    'delete': {'delete', 'remove', 'kick', 'kill', 'purge', 'cleanup'},
    'insert': {'create', 'add', 'new', 'upload', 'import'},
    'update': {'update', 'edit', 'save', 'sync', 'toggle', 'block', 'mark', 'assign', 'copy'},
}
FLAG = {'consulte': 'can_consulte', 'insert': 'can_insert', 'update': 'can_update', 'delete': 'can_delete'}


def is_admin(user):
    return bool(user and user.is_authenticated and (user.is_superuser or user.is_staff))


def required_action(view_name, method):
    """'consulte' | 'insert' | 'update' | 'delete'"""
    name = view_name.split(':')[-1].lower()
    tokens = set(re.split(r'[^a-z0-9]+', name))
    for action in ('delete', 'insert', 'update'):          # ordre = priorité
        if tokens & WRITE_TOKENS[action]:
            return action
    if method == 'DELETE':
        return 'delete'
    return 'consulte'


# ---------------------------------------------------------------------------
# Registre route -> page  (mis en cache quelques secondes ; invalidé à chaque modification)
# ---------------------------------------------------------------------------
_REG = {'t': 0, 'items': [], 'shared': [], 'module_pages': {}}


def invalidate_registry(*args, **kwargs):
    _REG['t'] = 0


def _split(text):
    return [p.strip() for p in re.split(r'[\n,;]+', text or '') if p.strip()]


def _parse(pattern):
    """'parametrage:liste?ref=centres' -> ('parametrage:liste', {'ref': 'centres'})"""
    if '?' in pattern:
        name, q = pattern.split('?', 1)
        return name.strip(), dict(kv.split('=', 1) for kv in q.split('&') if '=' in kv)
    return pattern, {}


def _specificity(name, kw):
    lit = len(re.split(r'[*?\[]', name)[0])
    return (0 if ('*' in name or '?' in name) else 1000) + lit + 50 * len(kw)


def _load_registry():
    if time.time() - _REG['t'] < 20 and _REG['items']:
        return _REG
    from .models import Page, Module
    items, shared, module_pages = [], [], {}
    for page in Page.objects.filter(is_active=True):
        module_pages.setdefault(page.module_id, []).append(page.id)
        for pat in _split(page.route_patterns):
            name, kw = _parse(pat)
            items.append((_specificity(name, kw), name, kw, page.id, page.module_id))
    for mod in Module.objects.filter(is_active=True):
        for pat in _split(mod.shared_patterns):
            name, kw = _parse(pat)
            shared.append((_specificity(name, kw), name, kw, mod.id))
    items.sort(key=lambda x: -x[0])
    shared.sort(key=lambda x: -x[0])
    _REG.update(t=time.time(), items=items, shared=shared, module_pages=module_pages)
    return _REG


def resolve_route(view_name, kwargs=None):
    """-> ('page', page_id) | ('module', module_id) | None"""
    kwargs = kwargs or {}
    reg = _load_registry()
    for _, name, kw, page_id, _m in reg['items']:
        if fnmatch.fnmatchcase(view_name, name) and all(str(kwargs.get(k)) == v for k, v in kw.items()):
            return ('page', page_id)
    for _, name, kw, module_id in reg['shared']:
        if fnmatch.fnmatchcase(view_name, name) and all(str(kwargs.get(k)) == v for k, v in kw.items()):
            return ('module', module_id)
    return None


def user_matrix(user):
    from .models import PermissionMatrix
    return {p.page_id: p for p in PermissionMatrix.objects.filter(user=user)}


def check_access(user, view_name, method='GET', kwargs=None):
    """Retourne (autorisé: bool, page_id|None, action)"""
    action = required_action(view_name, method)
    if is_admin(user):
        return True, None, action
    target = resolve_route(view_name, kwargs)
    if target is None:
        return (getattr(settings, 'PETRO_PERMISSIONS_UNMAPPED', 'deny') == 'allow'), None, action
    matrix = user_matrix(user)
    flag = FLAG[action]
    if target[0] == 'page':
        perm = matrix.get(target[1])
        return bool(perm and getattr(perm, flag)), target[1], action
    reg = _load_registry()
    for pid in reg['module_pages'].get(target[1], []):
        perm = matrix.get(pid)
        if perm and getattr(perm, flag):
            return True, pid, action
    return False, None, action


class PermissionMiddleware:
    """À placer APRÈS AuthenticationMiddleware."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_view(self, request, view_func, view_args, view_kwargs):
        if not getattr(settings, 'PETRO_PERMISSIONS_ENFORCE', True):
            return None
        user = getattr(request, 'user', None)
        match = getattr(request, 'resolver_match', None)
        if user is None or not user.is_authenticated or match is None:
            return None
        view_name = match.view_name or ''
        ns = (match.namespaces[0] if match.namespaces else '')
        if not view_name or ns in PUBLIC_NAMESPACES or view_name in PUBLIC_NAMES:
            return None
        try:
            ok, page_id, action = check_access(user, view_name, request.method, view_kwargs)
        except Exception:
            logger.exception('contrôle des permissions en erreur (%s) — accès autorisé par sécurité de service', view_name)
            return None
        if ok:
            return None
        logger.warning('ACCÈS REFUSÉ user=%s route=%s méthode=%s droit=%s', user.username, view_name,
                       request.method, action)
        wants_json = (request.headers.get('x-requested-with') == 'XMLHttpRequest'
                      or '/api/' in request.path or 'application/json' in request.headers.get('accept', ''))
        if wants_json:
            return JsonResponse({'error': "Accès refusé : vous n'avez pas le droit requis (%s)." % action,
                                 'forbidden': True, 'status': 'error'}, status=403)
        from django.contrib import messages
        try:
            messages.error(request, "Accès refusé : droit « %s » requis." % action)
        except Exception:       # pragma: no cover
            pass
        return redirect('core:forbidden')


# ---------------------------------------------------------------------------
# Menu (barre latérale) : modules -> pages autorisées
# ---------------------------------------------------------------------------
_URL_CACHE = {}


def page_url(page):
    key = (page.route_name, page.route_args)
    if key not in _URL_CACHE:
        from django.urls import reverse, NoReverseMatch
        try:
            args = [a for a in (page.route_args or '').split(',') if a]
            _URL_CACHE[key] = reverse(page.route_name, args=args)
        except NoReverseMatch:
            _URL_CACHE[key] = ''
    return _URL_CACHE[key]


def build_menu(user, path=''):
    from .models import Page
    pages = (Page.objects.filter(is_active=True, show_in_menu=True, module__is_active=True)
             .select_related('module').order_by('module__order', 'order', 'id'))
    admin = is_admin(user)
    matrix = {} if admin else user_matrix(user)
    modules, by_code = [], {}
    for page in pages:
        perm = matrix.get(page.id)
        if not admin and not (perm and perm.can_consulte):
            continue
        url = page_url(page)
        if not url:
            continue
        mod = by_code.get(page.module.code)
        if mod is None:
            mod = {'code': page.module.code, 'name': page.module.name_fr, 'name_ar': page.module.name_ar,
                   'icon': page.module.icon, 'pages': [], 'open': False, 'flat': False}
            by_code[page.module.code] = mod
            modules.append(mod)
        current = bool(path) and (path == url or (len(url) > 1 and path.startswith(url) and url.count('/') > 2))
        mod['pages'].append({'page': page, 'name': page.name_fr, 'icon': page.icon, 'url': url,
                             'current': current, 'perm': perm})
        mod['open'] = mod['open'] or current
    for mod in modules:
        mod['flat'] = (mod['code'] == 'dashboard' and len(mod['pages']) == 1)
    return modules


# ---------------------------------------------------------------------------
# Signaux : les administrateurs reçoivent automatiquement tous les droits
# ---------------------------------------------------------------------------
def grant_admin_all(user=None):
    from django.contrib.auth import get_user_model
    from .models import Page, PermissionMatrix
    User = get_user_model()
    admins = [user] if user is not None else list(User.objects.filter(is_active=True).filter(
        models_q_admin()))
    pages = list(Page.objects.all())
    n = 0
    for u in admins:
        have = set(PermissionMatrix.objects.filter(user=u).values_list('page_id', flat=True))
        PermissionMatrix.objects.filter(user=u).update(can_consulte=True, can_insert=True,
                                                       can_update=True, can_delete=True)
        new = [PermissionMatrix(user=u, page=p, can_consulte=True, can_insert=True, can_update=True,
                                can_delete=True) for p in pages if p.id not in have]
        PermissionMatrix.objects.bulk_create(new, ignore_conflicts=True)
        n += len(new)
    return n


def models_q_admin():
    from django.db.models import Q
    return Q(is_superuser=True) | Q(is_staff=True)


def _connect_signals():
    from django.contrib.auth import get_user_model
    from django.db.models.signals import post_delete, post_save
    from .models import Module, Page

    def _page_saved(sender, instance, created, **kw):
        invalidate_registry()
        if created:
            try:
                grant_admin_all()
            except Exception:       # pragma: no cover
                logger.debug('grant_admin_all a échoué', exc_info=True)

    def _user_saved(sender, instance, **kw):
        if instance.is_superuser or instance.is_staff:
            try:
                grant_admin_all(instance)
            except Exception:       # pragma: no cover
                logger.debug('grant_admin_all(user) a échoué', exc_info=True)

    post_save.connect(_page_saved, sender=Page, dispatch_uid='petro_page_saved')
    post_delete.connect(invalidate_registry, sender=Page, dispatch_uid='petro_page_deleted')
    post_save.connect(invalidate_registry, sender=Module, dispatch_uid='petro_module_saved')
    post_save.connect(_user_saved, sender=get_user_model(), dispatch_uid='petro_user_saved')


try:
    _connect_signals()
except Exception:       # pragma: no cover  (apps pas encore chargées : sera reconnecté par le middleware)
    pass
