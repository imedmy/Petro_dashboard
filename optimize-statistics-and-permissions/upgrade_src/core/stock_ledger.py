# -*- coding: utf-8 -*-
# core/stock_ledger.py   [UPGRADE-STOCK]
"""
Grand-livre de stock  (table MySQL ``stock_evolution``)
=======================================================

Principe (identique aux ERP connus : SAP MB5B / Odoo stock.move.line / Sage) :

  * le stock est un SOLDE COURANT par clé (article, valeur d'article, nature de
    stock) ; chaque mouvement porte « stock avant » et « stock après » ;
  * les mouvements sont rejoués dans l'ordre chronologique (date, puis ordre
    stable : entrées avant sorties, inventaire en dernier de la journée) ;
  * un mouvement INV (inventaire) est un POINT D'ANCRAGE : le solde est remis
    à la quantité comptée (``PETRO_STOCK_INV_MODE='absolute'``) ;
  * sans inventaire, le solde d'ouverture est déduit du stock actuel de la
    table STOCK :  ouverture = stock_actuel - somme(mouvements signés) ;
  * le résultat est TOUJOURS rapproché de STOCK.QTE_SURSTK. Un écart résiduel
    est enregistré dans une ligne ``DRIFT`` (jamais caché) ;
  * chaque mouvement est rattaché à SA clé (val_art, nat_stock) : on ne
    rejoue plus tous les mouvements sur toutes les clés.

Nouveaux mouvements : ``sync(mode='incremental')`` compare une signature
(nb lignes, somme, dernière date, checksum, stock actuel) par article et ne
recalcule que les articles modifiés ; ``ensure_fresh(cod_art)`` fait la même
chose pour UN article à l'ouverture de l'écran Statistiques.

Ce module n'écrit JAMAIS dans SQL Server (lecture seule).
"""
import logging
import re
import time
from collections import defaultdict
from datetime import date, datetime, timedelta

logger = logging.getLogger('core.stock_ledger')

SQL_ALIAS = 'sql_server'
EPS = 0.0005
CHUNK = 150                      # nb d'articles par requête IN (...)
INV = 'INV'
TIE_CANDIDATES = ['id', 'id_ebc', 'rowid', 'heure_b', 'heure', 'h_mvt',
                  'date_saisie', 'dat_creat', 'date_creat', 'created_at']
MONTHS_FR = ['Jan', 'Fév', 'Mar', 'Avr', 'Mai', 'Jun', 'Juil', 'Aoû', 'Sep', 'Oct', 'Nov', 'Déc']

ETAT_BY_NATURE = {
    'B1': 'Etat_b1', 'A1': 'Etat_b1', 'A2': 'Etat_b1', 'A3': 'Etat_b1', 'A4': 'Etat_b1',
    'B2': 'Etat_b2',
    'B3': 'Etat_b3', 'R1': 'Etat_b3', 'R2': 'Etat_b3', 'R3': 'Etat_b3', 'R4': 'Etat_b3',
    'B4': 'Etat_b4',
}


# ---------------------------------------------------------------------------
# Outils de normalisation
# ---------------------------------------------------------------------------
def _f(v, default=0.0):
    try:
        return float(v) if v is not None else default
    except (TypeError, ValueError):
        return default


def norm_code(v, default=''):
    s = str(v).strip() if v is not None else ''
    return s if s else default


def norm_val(v, default='1'):
    """'1', 1, 1.0, '1.00' -> '1'"""
    s = norm_code(v, default)
    if re.fullmatch(r'-?\d+\.0+', s):
        s = s.split('.')[0]
    return s


def to_date(v):
    if v is None:
        return None
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    s = str(v).strip()[:10]
    for fmt in ('%Y-%m-%d', '%d/%m/%Y'):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    return None


# ---------------------------------------------------------------------------
# 1) CŒUR PUR (sans base de données) : construction du grand-livre
# ---------------------------------------------------------------------------
def build_ledger(movements, stock_now, nature_rules, inv_mode='absolute',
                 inv_same_day='last', today=None):
    """
    movements   : liste de dicts {date, qty, nature, class_cout, num, val_art,
                  nat_stock, tie(optionnel)}   (nature en MAJUSCULES)
    stock_now   : {(val_art, nat_stock): quantité actuelle (STOCK.QTE_SURSTK)}
    nature_rules: {'B1': 1, 'B2': -1, ...}  (table naturebon)
    inv_mode    : 'absolute' -> qty INV = quantité comptée (remise à niveau)
                  'delta'    -> qty INV = écart à ajouter (signe naturebon, sinon +1)
    Retourne (rows, report)
    """
    today = today or date.today()
    report = {'unknown_natures': defaultdict(int), 'drift': {}, 'negatives': 0,
              'estimated_opening': [], 'keys': 0}
    inv_sign = nature_rules.get(INV) or 1

    prepared = []
    for idx, m in enumerate(movements):
        nature = (m.get('nature') or '').upper()
        cc = (m.get('class_cout') or '').upper()
        is_inv = (nature == INV or cc == INV)
        sign = nature_rules.get(nature)
        if is_inv:
            sign_eff = (sign if sign else inv_sign) if inv_mode == 'delta' else 0
        else:
            if sign is None:
                report['unknown_natures'][nature or '(vide)'] += 1
                sign = 0
            sign_eff = sign
        if is_inv:
            rank = 2 if inv_same_day == 'last' else -1
        else:
            rank = 0 if sign_eff > 0 else 1
        prepared.append({
            'idx': idx, 'date': m['date'], 'qty': _f(m.get('qty')), 'nature': nature, 'class_cout': cc,
            'num': m.get('num') or '', 'val': m.get('val_art') or '1', 'nat': m.get('nat_stock') or '1',
            'is_inv': is_inv, 'sign': sign_eff, 'rank': rank, 'tie': m.get('tie'),
        })

    def _tie(x):
        t = x['tie']
        return '' if t is None else str(t)

    prepared.sort(key=lambda x: (x['date'], _tie(x), x['rank'], x['idx']))
    for seq, x in enumerate(prepared, 1):
        x['seq'] = seq

    by_key = defaultdict(list)
    for x in prepared:
        by_key[(x['val'], x['nat'])].append(x)
    all_keys = set(by_key) | set(stock_now)
    report['keys'] = len(all_keys)

    rows = []
    extra_seq = len(prepared)
    for key in sorted(all_keys):
        mv = by_key.get(key, [])
        a = _f(stock_now.get(key))
        if not mv:
            extra_seq += 1
            rows.append(_row(extra_seq, key, today, a, a, 0.0, '', '', '', 'INITIAL', 'INITIAL'))
            continue

        has_inv_abs = (inv_mode == 'absolute') and any(x['is_inv'] for x in mv)
        signed_sum = sum(x['qty'] * x['sign'] for x in mv if not (x['is_inv'] and inv_mode == 'absolute'))
        if has_inv_abs:
            opening = 0.0                      # avant le 1er inventaire : hypothèse « historique complet depuis 0 »
            report['estimated_opening'].append(key)
        else:
            opening = a - signed_sum           # ancrage sur le stock actuel

        bal = opening
        if abs(opening) > EPS:
            rows.append(_row(0, key, mv[0]['date'], 0.0, opening, opening, '', '', '', 'OPEN', 'OPENING'))
        for x in mv:
            before = bal
            if x['is_inv'] and inv_mode == 'absolute':
                after, mtype = x['qty'], INV
            else:
                after = before + x['qty'] * x['sign']
                mtype = INV if x['is_inv'] else (x['nature'] or '?')
            bal = after
            if bal < -EPS:
                report['negatives'] += 1
            rows.append(_row(x['seq'], key, x['date'], before, after, x['qty'], x['nature'],
                             x['class_cout'], x['num'], mtype, ''))
        drift = a - bal
        report['drift'][key] = drift
        if abs(drift) > EPS:
            extra_seq += 1
            rows.append(_row(extra_seq, key, today, bal, a, drift, '', '', '', 'DRIFT', 'DRIFT'))
    rows.sort(key=lambda r: (r['seq'], r['val_art'], r['nat_stock']))
    report['unknown_natures'] = dict(report['unknown_natures'])
    return rows, report


def _row(seq, key, d, before, after, qty, nature, class_cout, num, mtype, flag):
    return {'seq': seq, 'val_art': key[0], 'nat_stock': key[1], 'date': d,
            'stock_before': round(before, 3), 'stock_after': round(after, 3),
            'qty': round(qty, 3), 'nature': nature, 'class_cout': class_cout,
            'num': num, 'movement_type': mtype, 'flag': flag}


# ---------------------------------------------------------------------------
# 2) Lecture du grand-livre (pour l'écran Statistiques)  — MySQL uniquement
# ---------------------------------------------------------------------------
class Series:
    """Série agrégée (une ou plusieurs clés val_art/nat_stock) d'un article."""

    def __init__(self, rows):
        self.events = []
        self.by_num = defaultdict(list)
        latest = {}
        total = 0.0
        rows = sorted(rows, key=lambda r: (r['seq'], r['val_art'], r['nat_stock']))
        for r in rows:
            k = (r['val_art'], r['nat_stock'])
            if k not in latest:
                latest[k] = r['stock_before']
                total += r['stock_before']
        self.initial_total = total
        for r in rows:
            k = (r['val_art'], r['nat_stock'])
            total += r['stock_after'] - latest[k]
            latest[k] = r['stock_after']
            ev = dict(r)
            ev['total_after'] = round(total, 3)
            self.events.append(ev)
            if r['num']:
                self.by_num[r['num'].strip().upper()].append(ev)
        self.events_by_date = sorted(self.events, key=lambda e: (e['date'], e['seq']))
        self.final_total = round(total, 3)

    def empty(self):
        return not self.events

    def after_for_row(self, num=None, d=None, qty=None, val_art=None, nat_stock=None):
        """Stock total APRÈS le mouvement identifié par (bon, date, quantité)."""
        if self.empty():
            return None
        d = to_date(d)
        cands = self.by_num.get(norm_code(num).upper(), []) if num else []
        if cands:
            if val_art not in (None, ''):
                cands = [e for e in cands if e['val_art'] == norm_val(val_art)] or cands
            if nat_stock not in (None, ''):
                cands = [e for e in cands if e['nat_stock'] == norm_code(nat_stock)] or cands
            if d:
                cands = [e for e in cands if e['date'] == d] or cands
            if qty is not None and len(cands) > 1:
                q = abs(_f(qty))
                cands = [e for e in cands if abs(abs(e['qty']) - q) < 0.001] or cands
            return cands[-1]['total_after']
        if d:
            return self.at_date(d)
        return None

    def at_date(self, d):
        """Solde à la FIN de la journée d (dernier mouvement <= d)."""
        d = to_date(d)
        val = self.initial_total
        for e in self.events_by_date:
            if e['date'] <= d:
                val = e['total_after']
            else:
                break
        return val

    def month_end_series(self, date_min, date_max):
        """([libellés], [solde fin de mois]) pour le graphique."""
        d0, d1 = to_date(date_min), to_date(date_max)
        labels, values = [], []
        if not d0 or not d1:
            return labels, values
        cur = d0.replace(day=1)
        while cur <= d1:
            nxt = cur.replace(year=cur.year + 1, month=1) if cur.month == 12 else cur.replace(month=cur.month + 1)
            cut = min(nxt - timedelta(days=1), d1)
            labels.append('%s %s' % (MONTHS_FR[cur.month - 1], str(cur.year)[-2:]))
            values.append(round(self.at_date(cut), 2))
            cur = nxt
        return labels, values


def load_series(cod_art, nat_stock='', val_art=''):
    from core.models import StockEvolution
    qs = StockEvolution.objects.filter(cod_art=norm_code(cod_art))
    if nat_stock:
        qs = qs.filter(nat_stock=norm_code(nat_stock))
    if val_art:
        qs = qs.filter(val_art=norm_val(val_art))
    rows = []
    for r in qs.order_by('seq', 'id').values('seq', 'val_art', 'nat_stock', 'date_b', 'stock_value',
                                             'stock_before', 'movement_qty', 'nature_bon', 'class_cout',
                                             'num_bon', 'movement_type'):
        after = float(r['stock_value'])
        before = float(r['stock_before']) if r['stock_before'] is not None else after
        rows.append({'seq': r['seq'], 'val_art': r['val_art'], 'nat_stock': r['nat_stock'],
                     'date': r['date_b'], 'stock_before': before, 'stock_after': after,
                     'qty': float(r['movement_qty']), 'nature': r['nature_bon'] or '',
                     'class_cout': r['class_cout'] or '', 'num': r['num_bon'] or '',
                     'movement_type': r['movement_type'] or '', 'flag': ''})
    return Series(rows)


# ---------------------------------------------------------------------------
# 3) Accès SQL Server (lecture seule)
# ---------------------------------------------------------------------------
_COLS_CACHE = {}


def table_columns(cursor, table):
    key = table.lower()
    if key not in _COLS_CACHE:
        try:
            cursor.execute("SELECT LOWER(COLUMN_NAME) FROM INFORMATION_SCHEMA.COLUMNS "
                           "WHERE LOWER(TABLE_NAME) = %s", [key])
            _COLS_CACHE[key] = {r[0] for r in cursor.fetchall()}
        except Exception as exc:       # pragma: no cover
            logger.warning('colonnes %s indisponibles: %s', table, exc)
            _COLS_CACHE[key] = set()
    return _COLS_CACHE[key]


def load_nature_rules():
    from core.models import NatureBon
    rules = {}
    for nb in NatureBon.objects.all():
        if nb.sign is not None:
            rules[norm_code(nb.code_nature).upper()] = int(nb.sign)
    return rules


def _in_clause(values):
    return ','.join(['%s'] * len(values))


def fetch_stock_now(cursor, cod_arts):
    out = defaultdict(dict)
    cursor.execute("SELECT COD_ART, VAL_ART, NAT_STOCK, SUM(QTE_SURSTK) FROM STOCK "
                   "WHERE COD_ART IN (%s) GROUP BY COD_ART, VAL_ART, NAT_STOCK" % _in_clause(cod_arts),
                   list(cod_arts))
    for cod, val, nat, q in cursor.fetchall():
        out[norm_code(cod)][(norm_val(val), norm_code(nat, '1'))] = _f(q)
    return out


def _tie_column(cursor):
    from django.conf import settings
    cols = table_columns(cursor, 'fiche_ebc')
    forced = getattr(settings, 'PETRO_STOCK_TIE_COLUMN', None)
    if forced and forced.lower() in cols:
        return forced
    for c in TIE_CANDIDATES:
        if c in cols:
            return c
    return None


def fetch_movements(cursor, cod_arts, stock_now):
    """Retourne {cod_art: [mouvements]} avec la clé (val_art, nat_stock) résolue."""
    cols = table_columns(cursor, 'fiche_ebc')
    tie = _tie_column(cursor)
    sel = ['f.cod_art', 'f.date_b', 'f.qte_mvt', 'f.nature_bon', 'f.class_cout', 'f.num',
           'f.val_art' if 'val_art' in cols else 'NULL',
           'f.nat_stock' if 'nat_stock' in cols else 'NULL',
           ('f.%s' % tie) if tie else 'NULL']
    cursor.execute(
        "SELECT %s FROM fiche_ebc f WHERE f.cod_art IN (%s) AND f.class_cout IS NOT NULL "
        "AND LTRIM(RTRIM(f.class_cout)) <> '' ORDER BY f.cod_art, f.date_b" % (', '.join(sel), _in_clause(cod_arts)),
        list(cod_arts))
    raw = defaultdict(list)
    need_etat = defaultdict(set)
    for cod, d, q, nat_b, cc, num, val, nat, t in cursor.fetchall():
        cod = norm_code(cod)
        dd = to_date(d)
        if dd is None:
            continue
        m = {'date': dd, 'qty': _f(q), 'nature': norm_code(nat_b).upper(), 'class_cout': norm_code(cc).upper(),
             'num': norm_code(num), 'val_art': norm_code(val), 'nat_stock': norm_code(nat),
             'tie': (t.isoformat() if hasattr(t, 'isoformat') else t)}
        raw[cod].append(m)
        if (not m['nat_stock'] or not m['val_art']) and m['nature'] in ETAT_BY_NATURE:
            need_etat[ETAT_BY_NATURE[m['nature']]].add(cod)
    # compléments depuis Etat_bX (uniquement pour les lignes sans nat_stock / val_art)
    etat_map = {}
    for table, arts in need_etat.items():
        ecols = table_columns(cursor, table)
        if 'nat_stock' not in ecols or 'numero_bon' not in ecols:
            continue
        sel_e = 'numero_bon, cod_art, nat_stock, %s' % ('val_art' if 'val_art' in ecols else 'NULL')
        arts = sorted(arts)
        for i in range(0, len(arts), CHUNK):
            part = arts[i:i + CHUNK]
            try:
                cursor.execute("SELECT %s FROM %s WHERE cod_art IN (%s)" % (sel_e, table, _in_clause(part)), part)
                for nb, ca, ns, va in cursor.fetchall():
                    etat_map.setdefault((norm_code(ca), norm_code(nb)), (norm_code(ns), norm_code(va)))
            except Exception as exc:
                logger.warning('lecture %s ignorée: %s', table, exc)
    out = {}
    for cod, lst in raw.items():
        keys = list(stock_now.get(cod, {}).keys())
        for m in lst:
            e_nat, e_val = etat_map.get((cod, m['num']), ('', ''))
            val = norm_val(m['val_art'] or e_val, '1')
            nat = m['nat_stock'] or e_nat
            if not nat:
                nats = sorted({k[1] for k in keys if k[0] == val})
                if len(nats) == 1:
                    nat = nats[0]
                else:
                    nat = '1' if (not nats or '1' in nats) else nats[0]
            m['val_art'], m['nat_stock'] = val, norm_code(nat, '1')
        out[cod] = lst
    return out


def fetch_signatures(cursor, cod_arts=None):
    """{cod_art: signature} : nb lignes | somme | dernière date | checksum | stock actuel."""
    where, params = '', []
    if cod_arts:
        where = ' AND cod_art IN (%s)' % _in_clause(cod_arts)
        params = list(cod_arts)
    cursor.execute(
        "SELECT cod_art, COUNT_BIG(*), SUM(CAST(qte_mvt AS FLOAT)), MAX(date_b), "
        "CHECKSUM_AGG(CHECKSUM(nature_bon, class_cout, num, date_b, qte_mvt)) "
        "FROM fiche_ebc WHERE class_cout IS NOT NULL AND LTRIM(RTRIM(class_cout)) <> ''" + where +
        " GROUP BY cod_art", params)
    mv = {norm_code(r[0]): (int(r[1] or 0), round(_f(r[2]), 3), str(to_date(r[3]) or ''), int(r[4] or 0))
          for r in cursor.fetchall()}
    where2 = (' WHERE COD_ART IN (%s)' % _in_clause(cod_arts)) if cod_arts else ''
    cursor.execute("SELECT COD_ART, SUM(QTE_SURSTK) FROM STOCK" + where2 + " GROUP BY COD_ART", params)
    st = {norm_code(r[0]): round(_f(r[1]), 3) for r in cursor.fetchall()}
    sigs = {}
    for cod in set(mv) | set(st):
        c, s, mx, ck = mv.get(cod, (0, 0.0, '', 0))
        sigs[cod] = '%d|%.3f|%s|%d|%.3f' % (c, s, mx, ck, st.get(cod, 0.0))
    return sigs


# ---------------------------------------------------------------------------
# 4) Écriture dans MySQL
# ---------------------------------------------------------------------------
def _setting(name, default):
    from django.conf import settings
    return getattr(settings, name, default)


def _save(chunk_arts, ledgers, signatures, extra, dry_run=False):
    from django.db import transaction
    from core.models import StockEvolution, StockEvolutionState
    if dry_run:
        return
    from django.utils import timezone
    objs, states = [], []
    now = timezone.now()
    for cod in chunk_arts:
        rows = ledgers.get(cod, [])
        for r in rows:
            objs.append(StockEvolution(
                cod_art=cod, val_art=r['val_art'], nat_stock=r['nat_stock'], date_b=r['date'],
                stock_value=r['stock_after'], stock_before=r['stock_before'],
                movement_type=r['movement_type'] or None, movement_qty=r['qty'],
                nature_bon=r['nature'] or None, class_cout=r['class_cout'] or None,
                num_bon=(r['num'] or None), seq=r['seq']))
        ex = extra.get(cod, {})
        states.append(StockEvolutionState(
            cod_art=cod, signature=signatures.get(cod, ''), nb_rows=len(rows),
            drift=ex.get('drift', 0.0), stock_now=ex.get('stock_now', 0.0), computed_at=now))
    with transaction.atomic(using='default'):
        StockEvolution.objects.filter(cod_art__in=list(chunk_arts)).delete()
        StockEvolutionState.objects.filter(cod_art__in=list(chunk_arts)).delete()
        StockEvolution.objects.bulk_create(objs, batch_size=1000)
        StockEvolutionState.objects.bulk_create(states, batch_size=1000)


def rebuild_articles(cursor, cod_arts, nature_rules, signatures=None, inv_mode=None, dry_run=False, stats=None):
    """Recalcule et enregistre les articles donnés (un passage SQL par bloc)."""
    stats = stats if stats is not None else {}
    inv_mode = inv_mode or _setting('PETRO_STOCK_INV_MODE', 'absolute')
    same_day = _setting('PETRO_STOCK_INV_SAME_DAY', 'last')
    cod_arts = [norm_code(c) for c in cod_arts]
    for i in range(0, len(cod_arts), CHUNK):
        part = cod_arts[i:i + CHUNK]
        stock_now = fetch_stock_now(cursor, part)
        movements = fetch_movements(cursor, part, stock_now)
        sig = signatures if signatures else fetch_signatures(cursor, part)
        ledgers, extra = {}, {}
        for cod in part:
            rows, rep = build_ledger(movements.get(cod, []), stock_now.get(cod, {}), nature_rules,
                                     inv_mode=inv_mode, inv_same_day=same_day)
            ledgers[cod] = rows
            extra[cod] = {'drift': round(sum(abs(v) for v in rep['drift'].values()), 3),
                          'stock_now': round(sum(stock_now.get(cod, {}).values()), 3)}
            stats['rows'] = stats.get('rows', 0) + len(rows)
            stats['articles'] = stats.get('articles', 0) + 1
            if extra[cod]['drift'] > EPS:
                stats['drift_articles'] = stats.get('drift_articles', 0) + 1
            stats['negatives'] = stats.get('negatives', 0) + rep['negatives']
            for n, c in rep['unknown_natures'].items():
                un = stats.setdefault('unknown_natures', {})
                un[n] = un.get(n, 0) + c
        _save(part, ledgers, sig, extra, dry_run=dry_run)
    return stats


def sync(mode='incremental', cod_art=None, inv_mode=None, dry_run=False, progress=None):
    """
    mode = 'full'        : tous les articles (STOCK + ayant des mouvements)
           'incremental' : seulement les articles dont la signature a changé
           cod_art=XXX   : un seul article
    """
    from django.db import connections
    from core.models import StockEvolution, StockEvolutionState
    t0 = time.time()
    rules = load_nature_rules()
    stats = {'mode': mode, 'rules': len(rules)}
    with connections[SQL_ALIAS].cursor() as cursor:
        if cod_art:
            targets = [norm_code(cod_art)]
            sigs = fetch_signatures(cursor, targets)
        else:
            sigs = fetch_signatures(cursor)
            targets = sorted(sigs)
            if mode == 'incremental':
                known = dict(StockEvolutionState.objects.values_list('cod_art', 'signature'))
                targets = [c for c in targets if known.get(c) != sigs[c]]
        stats['candidates'] = len(sigs)
        stats['to_rebuild'] = len(targets)
        done = 0
        for i in range(0, len(targets), CHUNK):
            part = targets[i:i + CHUNK]
            rebuild_articles(cursor, part, rules, signatures=sigs, inv_mode=inv_mode, dry_run=dry_run, stats=stats)
            done += len(part)
            if progress:
                progress(done, len(targets))
    if mode == 'full' and not cod_art and not dry_run:
        known_states = set(StockEvolutionState.objects.values_list('cod_art', flat=True))
        in_table = set(StockEvolution.objects.values_list('cod_art', flat=True).distinct())
        gone = list((known_states | in_table) - set(sigs))
        for i in range(0, len(gone), 500):
            StockEvolution.objects.filter(cod_art__in=gone[i:i + 500]).delete()
            StockEvolutionState.objects.filter(cod_art__in=gone[i:i + 500]).delete()
        stats['purged'] = len(gone)
    stats['seconds'] = round(time.time() - t0, 1)
    return stats


_FRESH = {}


def ensure_fresh(cod_art, min_interval=45):
    """Recalcule UN article si ses mouvements / son stock ont changé (écran Statistiques)."""
    from django.db import connections
    from core.models import StockEvolutionState
    cod = norm_code(cod_art)
    now = time.time()
    if now - _FRESH.get(cod, 0) < min_interval:
        return False
    _FRESH[cod] = now
    try:
        with connections[SQL_ALIAS].cursor() as cursor:
            sigs = fetch_signatures(cursor, [cod])
            sig = sigs.get(cod)
            if sig is None:
                return False
            known = StockEvolutionState.objects.filter(cod_art=cod).values_list('signature', flat=True).first()
            if known == sig:
                return False
            rebuild_articles(cursor, [cod], load_nature_rules(), signatures=sigs)
            logger.info('stock_evolution recalculé pour %s', cod)
            return True
    except Exception:
        logger.exception('ensure_fresh(%s) a échoué', cod)
        return False


# ---------------------------------------------------------------------------
# 5) Audit : vérifie la cohérence de la méthode sur vos données (n'écrit rien)
# ---------------------------------------------------------------------------
def audit(limit=None, csv_path=None, progress=None):
    import csv
    from django.db import connections
    rules = load_nature_rules()
    res = {'rules': rules, 'articles': 0, 'with_inv': 0, 'ok_abs': 0, 'ok_delta': 0,
           'unknown_natures': {}, 'negatives': 0, 'worst': [], 'natures': {}}
    lines = []
    with connections[SQL_ALIAS].cursor() as cursor:
        cursor.execute("SELECT DISTINCT COD_ART FROM STOCK ORDER BY COD_ART")
        arts = [norm_code(r[0]) for r in cursor.fetchall()]
        if limit:
            arts = arts[:limit]
        for i in range(0, len(arts), CHUNK):
            part = arts[i:i + CHUNK]
            now = fetch_stock_now(cursor, part)
            mvs = fetch_movements(cursor, part, now)
            for cod in part:
                m = mvs.get(cod, [])
                res['articles'] += 1
                for x in m:
                    n = res['natures'].setdefault(x['nature'] or '(vide)', {'n': 0, 'qty': 0.0})
                    n['n'] += 1
                    n['qty'] += x['qty']
                has_inv = any(x['nature'] == INV or x['class_cout'] == INV for x in m)
                _, rep_a = build_ledger(m, now.get(cod, {}), rules, 'absolute')
                _, rep_d = build_ledger(m, now.get(cod, {}), rules, 'delta')
                da = sum(abs(v) for v in rep_a['drift'].values())
                dd = sum(abs(v) for v in rep_d['drift'].values())
                res['negatives'] += rep_a['negatives']
                for k, v in rep_a['unknown_natures'].items():
                    res['unknown_natures'][k] = res['unknown_natures'].get(k, 0) + v
                if has_inv:
                    res['with_inv'] += 1
                    res['ok_abs'] += 1 if da <= EPS else 0
                    res['ok_delta'] += 1 if dd <= EPS else 0
                lines.append((cod, len(m), has_inv, round(da, 3), round(dd, 3)))
            if progress:
                progress(min(i + CHUNK, len(arts)), len(arts))
    lines.sort(key=lambda r: -r[3])
    res['worst'] = lines[:15]
    if csv_path:
        with open(csv_path, 'w', newline='', encoding='utf-8-sig') as fh:
            w = csv.writer(fh, delimiter=';')
            w.writerow(['cod_art', 'nb_mouvements', 'a_inventaire', 'ecart_si_INV_absolu', 'ecart_si_INV_delta'])
            w.writerows(lines)
    return res
