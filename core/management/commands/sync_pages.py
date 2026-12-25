# -*- coding: utf-8 -*-
# core/management/commands/sync_pages.py   [UPGRADE-PERM]
"""
Remplace le contenu de la table core_page par les interfaces réellement présentes dans le
système (core/page_catalog.py), classées par module, puis donne TOUS les droits aux administrateurs.

    python manage.py sync_pages                # remplace + reprend les droits existants + admins
    python manage.py sync_pages --dry-run      # n'écrit rien : montre le plan et le contrôle de couverture
    python manage.py sync_pages --drop-perms   # n'essaie pas de reprendre les droits des anciennes pages
    python manage.py sync_pages --check        # seulement le contrôle : routes non couvertes par une page

Les droits des utilisateurs sont sauvegardés (JSON dans _upgrade_backup/) AVANT la suppression
et réappliqués aux nouvelles pages (même code / alias / même module).
"""
import json
import os
import time

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.urls import URLPattern, URLResolver, get_resolver

from core.models import Module, Page, PermissionMatrix
from core.page_catalog import MODULES, iter_pages
from core.permissions import PUBLIC_NAMES, PUBLIC_NAMESPACES, is_admin, resolve_route, invalidate_registry


def walk_routes(patterns=None, ns=()):
    """Génère (view_name 'ns:name', pattern) pour toutes les routes nommées."""
    patterns = patterns if patterns is not None else get_resolver().url_patterns
    for p in patterns:
        if isinstance(p, URLResolver):
            sub = ns + ((p.namespace,) if p.namespace else ())
            yield from walk_routes(p.url_patterns, sub)
        elif isinstance(p, URLPattern) and p.name:
            yield ':'.join(ns + (p.name,)), str(p.pattern)


class Command(BaseCommand):
    help = 'Remplace core_page par les interfaces réelles du système (par module) et donne tous les droits aux administrateurs'

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true')
        parser.add_argument('--drop-perms', action='store_true')
        parser.add_argument('--check', action='store_true')

    # ------------------------------------------------------------------
    def handle(self, *a, **o):
        invalidate_registry()
        if o['check']:
            return self.coverage(None)
        User = get_user_model()
        old_pages = {p.id: p.url_name for p in Page.objects.all()}
        snapshot = [{'user': pm.user_id, 'page': old_pages.get(pm.page_id), 'c': pm.can_consulte,
                     'i': pm.can_insert, 'u': pm.can_update, 'd': pm.can_delete}
                    for pm in PermissionMatrix.objects.all()]
        self.stdout.write('Pages actuelles : %d   |   droits enregistrés : %d' % (len(old_pages), len(snapshot)))
        n_new = sum(1 for _ in iter_pages())
        self.stdout.write('Nouveau catalogue : %d modules / %d pages' % (len(MODULES), n_new))

        if o['dry_run']:
            for mi, mod, pi, page in iter_pages():
                if pi == 1:
                    self.stdout.write(self.style.MIGRATE_HEADING('[%s] %s' % (mod['code'], mod['fr'])))
                self.stdout.write('   - %-24s %s' % (page['code'], page['fr']))
            return

        # sauvegarde JSON des droits
        bdir = os.path.join(str(settings.BASE_DIR), '_upgrade_backup')
        os.makedirs(bdir, exist_ok=True)
        bpath = os.path.join(bdir, 'permissions_%s.json' % time.strftime('%Y%m%d_%H%M%S'))
        with open(bpath, 'w', encoding='utf-8') as fh:
            json.dump({'pages': old_pages, 'permissions': snapshot}, fh, ensure_ascii=False, indent=1)
        self.stdout.write('Sauvegarde des droits : %s' % bpath)

        with transaction.atomic():
            # 1) modules (upsert) ----------------------------------------
            mods = {}
            for mi, mod in enumerate(MODULES, 1):
                obj, _ = Module.objects.update_or_create(code=mod['code'], defaults={
                    'name_fr': mod['fr'], 'name_ar': mod['ar'], 'icon': mod['icon'], 'order': mi * 10,
                    'is_active': True, 'shared_patterns': '\n'.join(mod.get('shared', []))})
                mods[mod['code']] = obj
            Module.objects.exclude(code__in=mods.keys()).delete()
            # 2) vider core_page puis recréer ------------------------------
            Page.objects.all().delete()                 # (cascade : core_permissionmatrix, restaurée ensuite)
            pages = []
            for mi, mod, pi, page in iter_pages():
                pages.append(Page(
                    name_fr=page['fr'], name_ar=page['ar'], url_name=page['code'], order=mi * 100 + pi,
                    is_active=True, module=mods[mod['code']], icon=page.get('icon', 'bi-dot'),
                    route_name=page.get('route', ''), route_args=page.get('args', ''),
                    route_patterns='\n'.join(page.get('patterns', [])), show_in_menu=page.get('menu', True),
                    aliases=','.join(page.get('aliases', []))))
            Page.objects.bulk_create(pages)
            new_by_code = {p.url_name: p for p in Page.objects.select_related('module')}

            # 3) reprise des droits existants ------------------------------
            restored = 0
            if not o['drop_perms']:
                alias_map = {}
                for p in new_by_code.values():
                    alias_map.setdefault(p.url_name, set()).add(p.id)
                    for al in [x for x in p.aliases.split(',') if x]:
                        alias_map.setdefault(al, set()).add(p.id)
                module_pages = {}
                for p in new_by_code.values():
                    module_pages.setdefault(p.module.code, set()).add(p.id)
                merged = {}
                for s in snapshot:
                    old = s['page']
                    if not old:
                        continue
                    targets = set(alias_map.get(old, set())) | set(module_pages.get(old, set()))
                    for pid in targets:
                        cur = merged.setdefault((s['user'], pid), [False] * 4)
                        for idx, k in enumerate('ciud'):
                            cur[idx] = cur[idx] or bool(s[k])
                objs = [PermissionMatrix(user_id=u, page_id=pid, can_consulte=f[0], can_insert=f[1],
                                         can_update=f[2], can_delete=f[3]) for (u, pid), f in merged.items()]
                PermissionMatrix.objects.bulk_create(objs, ignore_conflicts=True)
                restored = len(objs)
            self.stdout.write('Droits repris sur les nouvelles pages : %d' % restored)

            # 4) administrateurs : TOUS les droits ---------------------------
            admins = [u for u in User.objects.filter(is_active=True) if is_admin(u)]
            all_pages = list(new_by_code.values())
            for u in admins:
                PermissionMatrix.objects.filter(user=u).delete()
                PermissionMatrix.objects.bulk_create([
                    PermissionMatrix(user=u, page=p, can_consulte=True, can_insert=True, can_update=True,
                                     can_delete=True) for p in all_pages])
            dash = new_by_code.get('dashboard')       # page d'accueil : consultation pour tous les comptes actifs
            if dash:
                for u in User.objects.filter(is_active=True):
                    if not is_admin(u):
                        PermissionMatrix.objects.get_or_create(user=u, page=dash, defaults={'can_consulte': True})
            self.stdout.write(self.style.SUCCESS('Administrateurs (%s) : tous les droits sur %d pages'
                                                 % (', '.join(u.username for u in admins) or 'aucun', len(all_pages))))
        invalidate_registry()
        self.coverage(new_by_code)

    # ------------------------------------------------------------------
    def coverage(self, _pages):
        """Contrôle : chaque route nommée doit appartenir à une page / un module (ou être publique)."""
        invalidate_registry()
        missing, total = [], 0
        for view_name, pat in walk_routes():
            ns = view_name.split(':')[0] if ':' in view_name else ''
            if ns in PUBLIC_NAMESPACES or view_name in PUBLIC_NAMES:
                continue
            total += 1
            kw = {}
            if view_name.startswith('parametrage:'):
                kw = {'ref': 'centres'}
            if resolve_route(view_name, kw) is None:
                missing.append((view_name, pat))
        self.stdout.write('')
        self.stdout.write('Contrôle de couverture : %d routes analysées, %d non rattachées à une page' % (total, len(missing)))
        for v, p in missing[:60]:
            self.stdout.write(self.style.WARNING('   non couverte : %-45s %s' % (v, p)))
        if missing:
            self.stdout.write('→ ces routes seront REFUSÉES aux non-administrateurs (PETRO_PERMISSIONS_UNMAPPED=deny). '
                              'Ajoutez-les à core/page_catalog.py puis relancez sync_pages.')
