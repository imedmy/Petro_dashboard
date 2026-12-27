# -*- coding: utf-8 -*-
# core/management/commands/fill_stock_evolution.py   [UPGRADE-STOCK v3]
"""
Remplit / met à jour la table stock_evolution (grand-livre de stock).

    python manage.py fill_stock_evolution                 # incrémental (défaut) : seulement les articles modifiés
    python manage.py fill_stock_evolution --full          # reconstruction complète (1re fois / après correction)
    python manage.py fill_stock_evolution --cod-art 0010  # un seul article
    python manage.py fill_stock_evolution --audit         # vérifie la méthode sur vos données (n'écrit rien)
    python manage.py fill_stock_evolution --diagnose      # liste les codes article écrits de plusieurs façons
    python manage.py fill_stock_evolution --dry-run       # calcule sans écrire
    python manage.py fill_stock_evolution --inv-mode auto|absolute|delta
"""
import logging
import sys
import time

from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Grand-livre de stock : remplit / met à jour la table stock_evolution'

    def add_arguments(self, parser):
        g = parser.add_mutually_exclusive_group()
        g.add_argument('--full', action='store_true', help='reconstruction complète')
        g.add_argument('--incremental', action='store_true', help='seulement les articles modifiés (défaut)')
        g.add_argument('--audit', action='store_true', help='contrôle de cohérence (aucune écriture)')
        g.add_argument('--diagnose', action='store_true',
                       help='liste les codes article écrits de plusieurs façons (casse / accents) — aucune écriture')
        parser.add_argument('--cod-art', help='recalculer un seul article')
        parser.add_argument('--inv-mode', choices=['auto', 'absolute', 'delta'],
                            help="sens de la quantité INV : absolute (quantité comptée), delta (écart) "
                                 "ou auto (le meilleur choix, article par article)")
        parser.add_argument('--dry-run', action='store_true', help="calcule sans écrire dans MySQL")
        parser.add_argument('--limit', type=int, help="(audit) limiter le nombre d'articles")

    def handle(self, *args, **o):
        from core import stock_ledger as sl
        root = logging.getLogger()
        if not any(getattr(h, '_petro_fill', False) for h in root.handlers):
            fh = logging.FileHandler('fill_stock_evolution.log', encoding='utf-8')
            sh = logging.StreamHandler(sys.stdout)
            for h in (fh, sh):
                h._petro_fill = True
                h.setFormatter(logging.Formatter('%(asctime)s %(levelname)s %(message)s'))
                root.addHandler(h)
            root.setLevel(logging.INFO)
        last = [0.0]

        def progress(done, total):
            if time.time() - last[0] > 5 or done == total:
                last[0] = time.time()
                self.stdout.write('  ... %d / %d articles' % (done, total))

        if o['diagnose']:
            return self._diagnose(sl)
        if o['audit']:
            return self._audit(sl, o, progress)

        mode = 'full' if o['full'] else 'incremental'
        if o['cod_art']:
            mode = 'article'
        self.stdout.write(self.style.MIGRATE_HEADING('stock_evolution — mode: %s%s' % (
            mode, ' (dry-run)' if o['dry_run'] else '')))
        st = sl.sync(mode='full' if mode == 'full' else 'incremental', cod_art=o['cod_art'],
                     inv_mode=o['inv_mode'], dry_run=o['dry_run'], progress=progress)
        self.stdout.write('')
        self.stdout.write('  Articles connus (STOCK + mouvements) : %s' % st.get('candidates'))
        self.stdout.write('  Articles recalculés                  : %s' % st.get('to_rebuild'))
        self.stdout.write('  Lignes écrites                       : %s' % st.get('rows', 0))
        self.stdout.write('  Articles avec écart résiduel (DRIFT) : %s' % st.get('drift_articles', 0))
        if st.get('inv_delta_articles'):
            self.stdout.write('  Articles dont INV = écart (auto)     : %s' % st['inv_delta_articles'])
        self.stdout.write('  Soldes négatifs rencontrés           : %s' % st.get('negatives', 0))
        if st.get('purged'):
            self.stdout.write('  Articles purgés (disparus de STOCK)  : %s' % st['purged'])
        if st.get('unknown_natures'):
            self.stdout.write(self.style.WARNING(
                '  ⚠ natures de bon absentes de la table naturebon (signe 0 !) : %s' % st['unknown_natures']))
        errors = st.get('errors') or []
        if errors:
            self.stdout.write(self.style.ERROR('  ✖ %d article(s) en erreur (les autres sont enregistrés) :' % len(errors)))
            for cod, msg in errors[:25]:
                self.stdout.write('     %-20s %s' % (cod, msg[:150]))
            self.stdout.write('     (détail dans fill_stock_evolution.log)')
        self.stdout.write(self.style.SUCCESS('  Terminé en %s s' % st.get('seconds')))
        if errors:
            sys.exit(2)

    def _diagnose(self, sl):
        from django.db import connections
        self.stdout.write(self.style.MIGRATE_HEADING('Codes article écrits de plusieurs façons (SQL Server)'))
        with connections[sl.SQL_ALIAS].cursor() as cursor:
            col = sl.find_code_collisions(cursor)
        if not col:
            self.stdout.write(self.style.SUCCESS('Aucun doublon de casse / accent.'))
            return
        for k, items in sorted(col.items()):
            self.stdout.write('  %-20s %s' % (k, ', '.join('%s:%r' % (t, c) for t, c in items)))
        self.stdout.write(self.style.WARNING(
            '%d article(s) concerné(s). La v3 les regroupe automatiquement (clé canonique).' % len(col)))

    def _audit(self, sl, o, progress):
        self.stdout.write(self.style.MIGRATE_HEADING('Audit du grand-livre (aucune écriture)'))
        r = sl.audit(limit=o.get('limit'), csv_path='fill_stock_evolution_audit.csv', progress=progress)
        self.stdout.write('')
        self.stdout.write('Articles analysés : %d   (dont %d avec inventaire INV)' % (r['articles'], r['with_inv']))
        if r['with_inv']:
            self.stdout.write('Articles avec INV dont le stock reconstitué = STOCK actuel :')
            self.stdout.write('   hypothèse « INV = quantité comptée » (absolute) : %d / %d' % (r['ok_abs'], r['with_inv']))
            self.stdout.write('   hypothèse « INV = écart »            (delta)    : %d / %d' % (r['ok_delta'], r['with_inv']))
            self.stdout.write(self.style.SUCCESS(
                "   => PETRO_STOCK_INV_MODE = 'auto' (recommandé) choisit la meilleure hypothèse article par article"))
        if r.get('collisions'):
            self.stdout.write(self.style.WARNING('⚠ %d code(s) article écrit(s) de plusieurs façons : %s' % (
                len(r['collisions']), ', '.join(list(r['collisions'])[:10]))))
        self.stdout.write('Signes naturebon utilisés : %s' % r['rules'])
        if r['unknown_natures']:
            self.stdout.write(self.style.WARNING('⚠ natures présentes dans fiche_ebc mais ABSENTES de naturebon : %s'
                                                 % r['unknown_natures']))
        self.stdout.write('Natures dans fiche_ebc (nb lignes / somme qté) :')
        for k, v in sorted(r['natures'].items(), key=lambda kv: -kv[1]['n']):
            self.stdout.write('   %-8s %9d  %14.2f   signe=%s' % (k, v['n'], v['qty'], r['rules'].get(k, '—')))
        self.stdout.write('Soldes négatifs détectés : %d' % r['negatives'])
        self.stdout.write('15 articles avec le plus grand écart final (stock reconstitué vs STOCK) :')
        for cod, n, inv, da, dd in r['worst']:
            self.stdout.write('   %-20s mvts=%-6d INV=%-5s écart(abs)=%-12s écart(delta)=%s' % (cod, n, inv, da, dd))
        self.stdout.write('Détail complet : fill_stock_evolution_audit.csv')
