# -*- coding: utf-8 -*-
# core/context_processors.py   [UPGRADE-PERM]
"""
Fournit aux gabarits :
  menu_modules   : [{code, name, icon, pages:[{name, icon, url, current, perm}], open, flat}]
                   -> uniquement les modules / pages autorisés pour l'utilisateur (barre latérale)
  menu_items     : liste plate {page, perm} (compatibilité avec l'ancien code)
  user_is_admin  : True pour superuser / staff
  page_perm      : droits (C/I/U/D) de la page courante  ->  {% if page_perm.can_insert %}…{% endif %}
"""
import logging

logger = logging.getLogger('core.permissions')


class _AllPerm:
    can_consulte = can_insert = can_update = can_delete = True


class _NoPerm:
    can_consulte = can_insert = can_update = can_delete = False


def menu_items(request):
    user = getattr(request, 'user', None)
    if user is None or not user.is_authenticated:
        return {'menu_items': [], 'menu_modules': [], 'user_is_admin': False, 'page_perm': _NoPerm()}
    try:
        from .permissions import build_menu, is_admin, resolve_route, user_matrix
        modules = build_menu(user, request.path)
        admin = is_admin(user)
        page_perm = _AllPerm() if admin else _NoPerm()
        match = getattr(request, 'resolver_match', None)
        if match is not None and not admin:
            target = resolve_route(match.view_name or '', match.kwargs)
            if target and target[0] == 'page':
                page_perm = user_matrix(user).get(target[1]) or _NoPerm()
        flat = [{'page': p['page'], 'perm': p['perm']} for m in modules for p in m['pages']]
        return {'menu_items': flat, 'menu_modules': modules, 'user_is_admin': admin, 'page_perm': page_perm}
    except Exception:
        logger.exception('menu_items: construction du menu impossible')
        return {'menu_items': [], 'menu_modules': [], 'user_is_admin': False, 'page_perm': _NoPerm()}
