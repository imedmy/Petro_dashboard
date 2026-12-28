# -*- coding: utf-8 -*-
# apps/assainissement/management/commands/register_assainissement.py   [ASSAIN]
"""
Enregistre la page « Assainissement des stocks » dans le système de permissions (core_page / core_module)
SANS vider les autres pages (contrairement à sync_pages) : source = core/page_catalog.py.

    python manage.py register_assainissement
"""
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Ajoute / met à jour la page « assainissement » (module Articles) dans core_page, droits admin inclus"

    def handle(self, *a, **o):
        from core.models import Module, Page
        from core.page_catalog import MODULES, iter_pages
        from core.permissions import grant_admin_all, invalidate_registry

        target = None
        for mi, mod, pi, page in iter_pages():
            if page['code'] == 'assainissement':
                target = (mi, mod, pi, page)
        if not target:
            self.stderr.write(self.style.ERROR("Page « assainissement » absente de core/page_catalog.py"))
            return
        mi, mod, pi, page = target
        m, _ = Module.objects.get_or_create(code=mod['code'], defaults={
            'name_fr': mod['fr'], 'name_ar': mod['ar'], 'icon': mod['icon'], 'order': mi * 10, 'is_active': True})
        m.shared_patterns = '\n'.join(mod.get('shared', []))
        m.save()
        p, created = Page.objects.update_or_create(url_name=page['code'], defaults={
            'name_fr': page['fr'], 'name_ar': page['ar'], 'order': mi * 100 + pi, 'is_active': True, 'module': m,
            'icon': page.get('icon', 'bi-dot'), 'route_name': page.get('route', ''),
            'route_args': page.get('args', ''), 'route_patterns': '\n'.join(page.get('patterns', [])),
            'show_in_menu': page.get('menu', True), 'aliases': ','.join(page.get('aliases', []))})
        invalidate_registry()
        n = grant_admin_all()
        self.stdout.write(self.style.SUCCESS("Page « %s » %s (module %s) ; droits administrateurs mis à jour (%d)."
                                             % (p.url_name, 'créée' if created else 'mise à jour', m.code, n)))
        self.stdout.write("   Pour les autres utilisateurs : écran Permissions -> cocher « Assainissement des stocks ».")
