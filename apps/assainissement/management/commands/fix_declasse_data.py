# -*- coding: utf-8 -*-
# apps/assainissement/management/commands/fix_declasse_data.py   [ASSAIN-V2]
"""
Corrige les données déjà chargées dans MySQL (assain_ligne / assain_campagne) :

  1. classe_cout  : 4 chiffres comme dans l'ERP (231 -> 0231)  [colonnes « cls » / « C_Cout » / « CLS » des fichiers Excel]
  2. nature_stock : libellés normalisés (EXPL -> EXPLOITATION, DECL -> DECLASSE …)
  3. clé de l'article : nat_stock_code (STOCK.NAT_STOCK) + val_art_code (STOCK.VAL_ART)
        déduits du libellé / du pourcentage ; les cas ambigus (nature « AUTRE ») sont résolus par lecture de l'ERP
  4. date d'effet des campagnes (31/12/<année> par défaut, modifiable dans la page de la campagne)
  5. date du dernier mouvement manquante (campagne 2016) : lue dans l'ERP (SQL Server, lecture seule)

Idempotent (relançable sans risque).  Usage :
    python manage.py fix_declasse_data [--dry-run] [--no-erp]
"""
import datetime as _dt
from collections import Counter, defaultdict

from django.core.management.base import BaseCommand
from django.db import connections, transaction

from apps.assainissement import declasse_tools as T
from apps.assainissement.models import Campagne, Ligne, DEC_DECLASSE


def _chunks(seq, n=500):
    seq = list(seq)
    for i in range(0, len(seq), n):
        yield seq[i:i + n]


def _to_date(v):
    if v is None:
        return None
    if isinstance(v, _dt.datetime):
        return v.date()
    if isinstance(v, _dt.date):
        return v
    try:
        return _dt.datetime.strptime(str(v)[:10], '%Y-%m-%d').date()
    except ValueError:
        return None


class Command(BaseCommand):
    help = "Corrige classe_cout / nature / clé (nature + VAL_ART) / date d'effet des campagnes d'assainissement."

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true', help="n'écrit rien")
        parser.add_argument('--no-erp', action='store_true', help="ne lit pas l'ERP (SQL Server)")

    def handle(self, *args, **opts):
        dry, use_erp = opts['dry_run'], not opts['no_erp']
        out = self.stdout.write
        out('== Correction des données d\'assainissement %s' % ('(simulation)' if dry else ''))

        # 1) date d'effet des campagnes ---------------------------------------------------------
        n_eff = 0
        for c in Campagne.objects.filter(date_effet__isnull=True):
            n_eff += 1
            if not dry:
                c.date_effet = T.default_effet(c.annee)
                c.save(update_fields=['date_effet'])
        out('   campagnes : %d date(s) d\'effet initialisée(s) au 31/12/<année>' % n_eff)
        dates_effet = {c.id: (c.date_effet or T.default_effet(c.annee)) for c in Campagne.objects.all()}

        # 2) classe / nature / codes de la clé --------------------------------------------------
        fields = ['classe_cout', 'nature_stock', 'nat_stock_code', 'val_art_code', 'date_dernier_mvt']
        todo, cnt = [], Counter()
        rows = list(Ligne.objects.all())
        for l in rows:
            changed = False
            cls = T.norm_classe(l.classe_cout)
            if cls != l.classe_cout:
                l.classe_cout, changed = cls, True
                cnt['classe_cout'] += 1
            nat = T.norm_nature(l.nature_stock)
            if nat != l.nature_stock:
                l.nature_stock, changed = nat, True
                cnt['nature_stock'] += 1
            codes = T.key_codes(l.nature_stock, l.pct_valeur)
            if not l.nat_stock_code and codes['nat_stock_code']:
                l.nat_stock_code, changed = codes['nat_stock_code'], True
                cnt['nat_stock_code'] += 1
            if not l.val_art_code and codes['val_art_code']:
                l.val_art_code, changed = codes['val_art_code'], True
                cnt['val_art_code'] += 1
            if changed:
                todo.append(l)

        # 3) ERP : résoudre les codes manquants, dates de dernier mouvement, contrôle des clés --
        erp_note = ''
        if use_erp:
            try:
                self._erp_pass(rows, todo, cnt, dates_effet)
            except Exception as e:          # SQL Server indisponible
                erp_note = "ERP non lu (%s)" % str(e)[:120]
        else:
            erp_note = 'ERP ignoré (--no-erp)'

        if todo and not dry:
            with transaction.atomic():
                for part in _chunks(todo, 500):
                    Ligne.objects.bulk_update(part, fields, batch_size=500)
        out('   lignes : %d modifiée(s) sur %d' % (len(todo), len(rows)))
        for k in fields + ['_erp_resolu']:
            if cnt.get(k):
                out('      - %-18s %d' % (k.replace('_erp_resolu', 'codes résolus via ERP'), cnt[k]))
        if erp_note:
            out('   ! ' + erp_note)
        T.invalidate_cutoffs()
        out('== Terminé.')

    # ----------------------------------------------------------------------------------------
    def _erp_pass(self, rows, todo, cnt, dates_effet):
        out = self.stdout.write
        by_cod = defaultdict(list)
        for l in rows:
            by_cod[l.cod_art.strip()].append(l)
        codes = list(by_cod)
        stock = defaultdict(set)         # cod -> {(nat, val)}
        art = {}                         # cod -> (classe, dernier_mv)
        with connections['sql_server'].cursor() as cur:
            for part in _chunks(codes, 500):
                ph = ','.join(['%s'] * len(part))
                cur.execute("SELECT COD_ART, NAT_STOCK, VAL_ART FROM STOCK WHERE COD_ART IN (%s)" % ph, part)
                for cod, nat, val in cur.fetchall():
                    stock[str(cod).strip()].add((str(nat).strip(), str(val).strip()))
                cur.execute("SELECT COD_ART, CLASS_COUT, DERNIER_MV FROM ARTICLE WHERE COD_ART IN (%s)" % ph, part)
                for cod, cls, dmv in cur.fetchall():
                    art[str(cod).strip()] = (str(cls or '').strip(), _to_date(dmv))
        todo_ids = {id(l) for l in todo}

        def mark(l):
            if id(l) not in todo_ids:
                todo.append(l)
                todo_ids.add(id(l))

        absent, non029 = [], 0
        for cod, lines in by_cod.items():
            cands = stock.get(cod, set())
            for l in lines:
                # codes manquants -> candidats ERP compatibles
                if not l.nat_stock_code or not l.val_art_code:
                    ok = [(n, v) for n, v in cands
                          if (not l.nat_stock_code or n == l.nat_stock_code)
                          and (not l.val_art_code or v == l.val_art_code)]
                    if len(ok) == 1:
                        l.nat_stock_code, l.val_art_code = ok[0]
                        cnt['_erp_resolu'] += 1
                        mark(l)
                if l.nat_stock_code and l.val_art_code and cands and (l.nat_stock_code, l.val_art_code) not in cands:
                    absent.append((cod, l.nature_stock, l.pct_valeur, l.campagne_id))
                # date du dernier mouvement manquante
                a = art.get(cod)
                if a and l.date_dernier_mvt is None and a[1] and a[1].year > 1900 \
                        and a[1] <= dates_effet.get(l.campagne_id, _dt.date.max):
                    l.date_dernier_mvt = a[1]
                    cnt['date_dernier_mvt'] += 1
                    mark(l)
                if l.decision == DEC_DECLASSE and a and not T.is_declasse_class(a[0]):
                    non029 += 1
        manquants = [c for c in codes if c not in art]
        out('   ERP : %d article(s) trouvés sur %d ; %d clé(s) (code+nature+%%) absente(s) du STOCK ; '
            '%d ligne(s) déclassée(s) dont la classe ERP n\'est pas 029x' % (len(art), len(codes), len(absent), non029))
        for x in absent[:8]:
            out('      clé absente du STOCK : %s nature=%s pct=%s campagne_id=%s' % x)
        if manquants:
            out('      %d code(s) absent(s) de l\'ERP (ex. %s)' % (len(manquants), ', '.join(manquants[:5])))
