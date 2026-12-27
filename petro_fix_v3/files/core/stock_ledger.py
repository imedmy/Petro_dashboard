# -*- coding: utf-8 -*-
# core/stock_ledger.py   [UPGRADE-STOCK v3]
"""
Grand-livre de stock  (table MySQL ``stock_evolution``)
=======================================================

Principe (identique aux ERP connus : SAP MB5B / Odoo stock.move.line / Sage) :

  * le stock est un SOLDE COURANT par clé (article, valeur d'article, nature de
    stock) ; chaque mouvement porte « stock avant » et « stock après » ;
  * les mouvements sont rejoués dans l'ordre chronologique
    (date -> heure éventuelle -> colonne d'ordre technique numérique -> entrées avant
    sorties -> inventaire en dernier de la journée) ;
  * un mouvement INV (inventaire) est un POINT D'ANCRAGE :
        - ``absolute`` : le solde est remis à la quantité comptée ;
        - ``delta``    : la quantité INV est un écart à additionner ;
        - ``auto``     : (défaut v3) choisit, article par article, l'hypothèse qui
                         rapproche le mieux le résultat du stock actuel ;
  * sans inventaire, le solde d'ouverture est déduit du stock actuel (table STOCK) :
        ouverture = stock_actuel - somme(mouvements signés) ;
  * le résultat est TOUJOURS rapproché de STOCK.QTE_SURSTK. Un écart résiduel est
    enregistré dans une ligne ``DRIFT`` (jamais caché) ;
  * chaque ligne porte le N° de bon (``num_bon``) pour faciliter les jointures SQL.

Corrections v3 (par rapport à la version précédente)
----------------------------------------------------
  1. IntegrityError « Duplicate entry '332709115s' for key 'stock_evolution_state.PRIMARY' » :
     MySQL compare les codes article sans tenir compte de la casse / des accents
     (collation *_ci) alors que Python les distingue : « 332709115s » et
     « 332709115S » étaient deux articles pour Python mais un seul pour MySQL.
     Tous les articles sont désormais regroupés par une CLÉ CANONIQUE
     (``art_key`` : sans accents, majuscules, sans espaces) ; les variantes
     d'écriture sont conservées pour interroger SQL Server.
  2. Les mouvements d'un même article écrits avec deux casses différentes étaient
     répartis sur deux « articles » => soldes faux. Corrigé par la même clé.
  3. Tri des mouvements du même jour : la colonne technique (id…) était comparée
     comme TEXTE (« 10 » < « 9 »). Elle est maintenant comparée numériquement.
  4. Mode d'inventaire ``auto``.
  5. Rapprochement ligne d'écran -> ligne du grand-livre : N° de bon tolérant
     (zéros, tirets, espaces), consommation unique de chaque ligne (deux lignes
     identiques n'obtiennent plus le même solde), repli (date + quantité) avant le
     repli « solde fin de journée ».
  6. Graphique : série JOURNALIÈRE (solde de fin de journée + min/max du jour).
  7. Une erreur sur un article n'arrête plus toute la reconstruction (reprise
     article par article, erreurs journalisées) ; chaînes tronquées à la taille des
     colonnes (mode MySQL strict).

Ce module n'écrit JAMAIS dans SQL Server (lecture seule).
"""
import bisect
import logging
import re
import threading
import time
import unicodedata
from collections import defaultdict
from datetime import date, datetime, timedelta

logger = logging.getLogger('core.stock_ledger')

SQL_ALIAS = 'sql_server'
EPS = 0.0005
CHUNK = 120                      # nb d'articles par requête IN (...)
ALGO_VERSION = 'L3'              # change => tous les articles sont recalculés au prochain passage incrémental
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

# tailles des colonnes MySQL (mode STRICT_TRANS_TABLES => « Data too long » sinon)
LEN_NUM, LEN_NATURE, LEN_CLASS, LEN_MTYPE, LEN_VAL, LEN_ART = 40, 50, 50, 50, 10, 50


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


def art_key(v):
    """
    CLÉ CANONIQUE d'un code article = ce que MySQL (collation *_ci) considère comme
    identique : sans espaces autour, sans accents, insensible à la casse.
    """
    s = norm_code(v)
    if not s:
        return ''
    s = unicodedata.normalize('NFKD', s)
    s = ''.join(ch for ch in s if not unicodedata.combining(ch))
    return s.upper()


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


def to_tod(v):
    """Heure dans la journée (secondes) si date_b contient une heure, sinon 0."""
    if isinstance(v, datetime):
        return v.hour * 3600 + v.minute * 60 + v.second + v.microsecond / 1e6
    return 0.0


def _trunc(v, n):
    s = '' if v is None else str(v)
    return s[:n]


def _tie_key(t):
    """Clé de tri comparable pour la colonne technique : nombres d'abord (valeur numérique), puis texte."""
    if t is None or t == '':
        return (2, 0.0, '')
    if isinstance(t, bool):
        return (0, float(t), '')
    if isinstance(t, (int, float)):
        return (0, float(t), '')
    s = str(t).strip()
    if re.fullmatch(r'-?\d+(\.\d+)?', s):
        return (0, float(s), '')
    return (1, 0.0, s)


# --- N° de bon : formes de comparaison tolérantes ---------------------------
def norm_num(v):
    return re.sub(r'\s+', ' ', norm_code(v)).upper()


def num_keys(v):
    """(exact, souple, chiffres) : 'BC-00123 ' -> ('BC-00123', 'BC00123', '123')"""
    n = norm_num(v)
    if not n:
        return None, None, None
    loose = re.sub(r'[^0-9A-Z]', '', n)
    loose = loose.lstrip('0') if loose.isdigit() else loose
    digits = re.sub(r'\D', '', n).lstrip('0')
    return n, loose or None, (digits if len(digits) >= 3 else None)


# ---------------------------------------------------------------------------
# Registre des codes article : clé canonique <-> variantes d'écriture
# ---------------------------------------------------------------------------
_REG_LOCK = threading.Lock()
_VARIANTS = defaultdict(set)      # clé canonique -> {écritures rencontrées}
_DISPLAY = {}                     # clé canonique -> écriture « officielle » (celle de STOCK si possible)


def register_code(raw, prefer=False):
    raw = norm_code(raw)
    k = art_key(raw)
    if not k:
        return ''
    with _REG_LOCK:
        _VARIANTS[k].add(raw)
        if prefer or k not in _DISPLAY:
            _DISPLAY[k] = raw
    return k


def display_code(k):
    return _DISPLAY.get(k) or k


def raw_variants(cod_arts):
    """Toutes les écritures connues des articles demandés (pour les clauses IN de SQL Server)."""
    out, seen = [], set()
    for c in cod_arts:
        c = norm_code(c)
        if not c:
            continue
        with _REG_LOCK:
            vs = set(_VARIANTS.get(art_key(c), ())) | {c}
        for v in sorted(vs):
            if v not in seen:
                seen.add(v)
                out.append(v)
    return out


# ---------------------------------------------------------------------------
# 1) CŒUR PUR (sans base de données) : construction du grand-livre
# ---------------------------------------------------------------------------
def _build_ledger(movements, stock_now, nature_rules, inv_mode, inv_same_day, today):
    report = {'unknown_natures': defaultdict(int), 'drift': {}, 'negatives': 0,
              'estimated_opening': [], 'keys': 0, 'inv_mode': inv_mode}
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
            'idx': idx, 'date': m['date'], 'tod': _f(m.get('tod')), 'qty': _f(m.get('qty')),
            'nature': nature, 'class_cout': cc,
            'num': m.get('num') or '', 'val': m.get('val_art') or '1', 'nat': m.get('nat_stock') or '1',
            'is_inv': is_inv, 'sign': sign_eff, 'rank': rank, 'tie': m.get('tie'),
        })

    prepared.sort(key=lambda x: (x['date'], x['tod'], _tie_key(x['tie']), x['rank'], x['idx']))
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
            opening = 0.0                      # avant le 1er inventaire : « historique complet depuis 0 »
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


def _has_inv(movements):
    return any(((m.get('nature') or '').upper() == INV or (m.get('class_cout') or '').upper() == INV)
               for m in movements)


def build_ledger(movements, stock_now, nature_rules, inv_mode='absolute',
                 inv_same_day='last', today=None):
    """
    movements   : liste de dicts {date, qty, nature, class_cout, num, val_art, nat_stock,
                  tie(optionnel), tod(optionnel)}   (nature en MAJUSCULES)
    stock_now   : {(val_art, nat_stock): quantité actuelle (STOCK.QTE_SURSTK)}
    nature_rules: {'B1': 1, 'B2': -1, ...}  (table naturebon)
    inv_mode    : 'absolute' | 'delta' | 'auto'
    Retourne (rows, report)   -   report['inv_mode'] = mode réellement utilisé.
    """
    today = today or date.today()
    mode = (inv_mode or 'absolute').lower()
    if mode == 'auto':
        if not _has_inv(movements):
            mode = 'absolute'
        else:
            ra, rep_a = _build_ledger(movements, stock_now, nature_rules, 'absolute', inv_same_day, today)
            rd, rep_d = _build_ledger(movements, stock_now, nature_rules, 'delta', inv_same_day, today)
            da = sum(abs(v) for v in rep_a['drift'].values())
            dd = sum(abs(v) for v in rep_d['drift'].values())
            if dd + EPS < da:
                return rd, rep_d
            return ra, rep_a
    return _build_ledger(movements, stock_now, nature_rules, mode, inv_same_day, today)


def _row(seq, key, d, before, after, qty, nature, class_cout, num, mtype, flag):
    return {'seq': seq, 'val_art': key[0], 'nat_stock': key[1], 'date': d,
            'stock_before': round(before, 3), 'stock_after': round(after, 3),
            'qty': round(qty, 3), 'nature': nature, 'class_cout': class_cout,
            'num': num, 'movement_type': mtype, 'flag': flag}


# ---------------------------------------------------------------------------
# 2) Lecture du grand-livre (pour l'écran Statistiques)  — MySQL uniquement
# ---------------------------------------------------------------------------
_TECH = ('OPEN', 'INITIAL')      # lignes techniques : ne font pas partie de la chronologie du stock


class Series:
    """Série agrégée (une ou plusieurs clés val_art/nat_stock) d'un article."""

    def __init__(self, rows):
        self.events = []
        self.by_num = defaultdict(list)
        self.by_loose = defaultdict(list)
        self.by_digits = defaultdict(list)
        self.by_date = defaultdict(list)
        rows = sorted(rows, key=lambda r: (r['seq'], r['val_art'], r['nat_stock']))

        # solde de départ de chaque clé = solde d'ouverture (ligne OPEN) sinon « stock avant » du 1er mouvement
        start = {}
        for r in rows:
            k = (r['val_art'], r['nat_stock'])
            if k not in start:
                start[k] = r['stock_after'] if r['movement_type'] in _TECH else r['stock_before']
        self.initial_total = round(sum(start.values()), 3)

        latest = dict(start)
        total = self.initial_total
        for r in rows:
            k = (r['val_art'], r['nat_stock'])
            ev = dict(r)
            ev['tech'] = r['movement_type'] in _TECH
            ev['total_before'] = round(total, 3)
            if not ev['tech']:
                total += r['stock_after'] - latest[k]
                latest[k] = r['stock_after']
            ev['total_after'] = round(total, 3)
            self.events.append(ev)
            if ev['tech']:
                continue
            if r['num']:
                n, loose, digits = num_keys(r['num'])
                if n:
                    self.by_num[n].append(ev)
                if loose:
                    self.by_loose[loose].append(ev)
                if digits:
                    self.by_digits[digits].append(ev)
            self.by_date[r['date']].append(ev)
        self.timeline = [e for e in self.events if not e['tech']]          # ordre seq = ordre chronologique
        self.events_by_date = sorted(self.timeline, key=lambda e: (e['date'], e['seq']))
        self._days = []
        self._eod = []
        for e in self.events_by_date:
            if self._days and self._days[-1] == e['date']:
                self._eod[-1] = e['total_after']
            else:
                self._days.append(e['date'])
                self._eod.append(e['total_after'])
        self._day_events = defaultdict(list)
        for e in self.events_by_date:
            self._day_events[e['date']].append(e)
        self.final_total = round(total, 3)

    # --- état ---------------------------------------------------------------
    def empty(self):
        return not self.events

    def at_date(self, d):
        """Solde à la FIN de la journée d (dernier mouvement <= d)."""
        d = to_date(d)
        if d is None:
            return self.final_total
        i = bisect.bisect_right(self._days, d)
        return self._eod[i - 1] if i else self.initial_total

    def before_date(self, d):
        """Solde à l'OUVERTURE de la journée d (dernier mouvement < d)."""
        d = to_date(d)
        if d is None:
            return self.initial_total
        i = bisect.bisect_left(self._days, d)
        return self._eod[i - 1] if i else self.initial_total

    # --- rapprochement ligne d'écran -> ligne du grand-livre ------------------
    @staticmethod
    def _soft(cands, pred):
        sub = [e for e in cands if pred(e)]
        return sub or cands

    def _pick(self, cands, used):
        for e in cands:
            if e['seq'] not in used:
                used.add(e['seq'])
                return e
        return cands[-1]

    def match(self, num=None, d=None, qty=None, val_art=None, nat_stock=None, used=None):
        """
        Retourne (stock total APRÈS le mouvement, qualité) ou (None, None).
        qualité : 'bon' (N° de bon retrouvé) | 'date+qte' (repli) | 'jour' (solde fin de journée)
        ``used`` : ensemble des lignes déjà attribuées (chaque ligne n'est attribuée qu'une fois).
        """
        if self.empty():
            return None, None
        used = used if used is not None else set()
        d = to_date(d)
        cands = []
        if num:
            n, loose, digits = num_keys(num)
            for idx, key in ((self.by_num, n), (self.by_loose, loose), (self.by_digits, digits)):
                if key and idx.get(key):
                    cands = list(idx[key])
                    break
        quality = 'bon'
        if not cands and d is not None and qty is not None:
            q = abs(_f(qty))
            cands = [e for e in self.by_date.get(d, []) if abs(abs(e['qty']) - q) < 0.001]
            quality = 'date+qte'
        if cands:
            if val_art not in (None, ''):
                v = norm_val(val_art)
                cands = self._soft(cands, lambda e: e['val_art'] == v)
            if nat_stock not in (None, ''):
                ns = norm_code(nat_stock)
                cands = self._soft(cands, lambda e: e['nat_stock'] == ns)
            if d is not None:
                cands = self._soft(cands, lambda e: e['date'] == d)
            if qty is not None:
                q = abs(_f(qty))
                cands = self._soft(cands, lambda e: abs(abs(e['qty']) - q) < 0.001)
            return self._pick(cands, used)['total_after'], quality
        if d is not None:
            return self.at_date(d), 'jour'
        return None, None

    def after_for_row(self, num=None, d=None, qty=None, val_art=None, nat_stock=None):
        """Compatibilité : stock total APRÈS le mouvement identifié par (bon, date, quantité)."""
        return self.match(num, d, qty, val_art, nat_stock)[0]

    def after_by_date_qty(self, d, qty, sign=None, used=None):
        """Sans N° de bon : (date, quantité, sens) -> solde après le mouvement, sinon fin de journée."""
        d = to_date(d)
        used = used if used is not None else set()
        q = abs(_f(qty))
        cands = [e for e in self.by_date.get(d, []) if abs(abs(e['qty']) - q) < 0.001]
        if sign:
            same = [e for e in cands if (e['stock_after'] - e['stock_before']) * sign > 0]
            cands = same or cands
        if cands:
            return self._pick(cands, used)['total_after']
        return self.at_date(d)

    # --- séries pour le graphique ----------------------------------------------
    def daily_series(self, date_min, date_max, max_points=1500):
        """
        Suivi JOURNALIER : un point par jour (solde de fin de journée, reporté les jours sans mouvement).
        Retourne dict(dates=[YYYY-MM-DD], values=[...], min=[...], max=[...], moves=[nb mouvements]).
        Au-delà de ``max_points`` jours, la période est regroupée par pas de n jours (dernier solde du pas).
        """
        d0, d1 = to_date(date_min), to_date(date_max)
        out = {'dates': [], 'values': [], 'min': [], 'max': [], 'moves': [], 'step': 1}
        if not d0 or not d1 or d1 < d0:
            return out
        span = (d1 - d0).days + 1
        step = max(1, -(-span // max_points))
        out['step'] = step
        cur = d0
        while cur <= d1:
            end = min(cur + timedelta(days=step - 1), d1)
            lo = hi = self.before_date(cur)
            moves = 0
            i = bisect.bisect_left(self._days, cur)
            while i < len(self._days) and self._days[i] <= end:
                for e in self._day_events[self._days[i]]:
                    lo, hi = min(lo, e['total_after']), max(hi, e['total_after'])
                    moves += 1
                i += 1
            val = self.at_date(end)
            lo, hi = min(lo, val), max(hi, val)
            out['dates'].append(end.isoformat())
            out['values'].append(round(val, 3))
            out['min'].append(round(lo, 3))
            out['max'].append(round(hi, 3))
            out['moves'].append(moves)
            cur = end + timedelta(days=1)
        return out

    def month_end_series(self, date_min, date_max):
        """([libellés], [solde fin de mois]) — conservé pour compatibilité."""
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
    register_code(cod_art)
    qs = StockEvolution.objects.filter(cod_art__in=raw_variants([cod_art]) or [norm_code(cod_art)])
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


def _in(values):
    """(placeholders, params) pour IN (...) avec toutes les écritures connues des articles."""
    vs = raw_variants(values)
    return ','.join(['%s'] * len(vs)), vs


def fetch_stock_now(cursor, cod_arts):
    out = defaultdict(lambda: defaultdict(float))
    ph, vs = _in(cod_arts)
    cursor.execute("SELECT COD_ART, VAL_ART, NAT_STOCK, SUM(QTE_SURSTK) FROM STOCK "
                   "WHERE COD_ART IN (%s) GROUP BY COD_ART, VAL_ART, NAT_STOCK" % ph, vs)
    for cod, val, nat, q in cursor.fetchall():
        k = register_code(cod, prefer=True)
        if k:
            out[k][(norm_val(val), norm_code(nat, '1'))] += _f(q)
    return {k: dict(v) for k, v in out.items()}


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
    """Retourne {clé_article: [mouvements]} avec la clé (val_art, nat_stock) résolue."""
    cols = table_columns(cursor, 'fiche_ebc')
    tie = _tie_column(cursor)
    sel = ['f.cod_art', 'f.date_b', 'f.qte_mvt', 'f.nature_bon', 'f.class_cout', 'f.num',
           'f.val_art' if 'val_art' in cols else 'NULL',
           'f.nat_stock' if 'nat_stock' in cols else 'NULL',
           ('f.%s' % tie) if tie else 'NULL']
    ph, vs = _in(cod_arts)
    cursor.execute(
        "SELECT %s FROM fiche_ebc f WHERE f.cod_art IN (%s) AND f.class_cout IS NOT NULL "
        "AND LTRIM(RTRIM(f.class_cout)) <> '' ORDER BY f.cod_art, f.date_b" % (', '.join(sel), ph), vs)
    raw = defaultdict(list)
    need_etat = defaultdict(set)
    for cod, d, q, nat_b, cc, num, val, nat, t in cursor.fetchall():
        k = register_code(cod)
        dd = to_date(d)
        if not k or dd is None:
            continue
        m = {'date': dd, 'tod': to_tod(d), 'qty': _f(q), 'nature': norm_code(nat_b).upper(),
             'class_cout': norm_code(cc).upper(), 'num': norm_code(num),
             'val_art': norm_code(val), 'nat_stock': norm_code(nat),
             'tie': (t.isoformat() if hasattr(t, 'isoformat') else t)}
        raw[k].append(m)
        if (not m['nat_stock'] or not m['val_art']) and m['nature'] in ETAT_BY_NATURE:
            need_etat[ETAT_BY_NATURE[m['nature']]].add(k)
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
            ph2, vs2 = _in(part)
            try:
                cursor.execute("SELECT %s FROM %s WHERE cod_art IN (%s)" % (sel_e, table, ph2), vs2)
                for nb, ca, ns, va in cursor.fetchall():
                    etat_map.setdefault((art_key(ca), norm_num(nb)), (norm_code(ns), norm_code(va)))
            except Exception as exc:
                logger.warning('lecture %s ignorée: %s', table, exc)
    out = {}
    for k, lst in raw.items():
        keys = list(stock_now.get(k, {}).keys())
        for m in lst:
            e_nat, e_val = etat_map.get((k, norm_num(m['num'])), ('', ''))
            val = norm_val(m['val_art'] or e_val, '1')
            nat = m['nat_stock'] or e_nat
            if not nat:
                nats = sorted({kk[1] for kk in keys if kk[0] == val})
                if len(nats) == 1:
                    nat = nats[0]
                else:
                    nat = '1' if (not nats or '1' in nats) else nats[0]
            m['val_art'], m['nat_stock'] = val, norm_code(nat, '1')
        out[k] = lst
    return out


def _inv_mode_setting():
    return str(_setting('PETRO_STOCK_INV_MODE', 'auto') or 'auto').lower()


def fetch_signatures(cursor, cod_arts=None):
    """{clé_article: signature} : version | nb lignes | somme | dernière date | checksum | stock actuel."""
    cols = table_columns(cursor, 'fiche_ebc')
    ck_cols = [c for c in ('nature_bon', 'class_cout', 'num', 'date_b', 'qte_mvt', 'val_art', 'nat_stock') if c in cols]
    where, params = '', []
    if cod_arts:
        ph, params = _in(cod_arts)
        where = ' AND cod_art IN (%s)' % ph
    cursor.execute(
        "SELECT cod_art, COUNT_BIG(*), SUM(CAST(qte_mvt AS FLOAT)), MAX(date_b), "
        "CHECKSUM_AGG(CHECKSUM(%s)) "
        "FROM fiche_ebc WHERE class_cout IS NOT NULL AND LTRIM(RTRIM(class_cout)) <> ''" % ', '.join(ck_cols) + where +
        " GROUP BY cod_art", params)
    mv = {}
    for cod, c, s, mx, ck in cursor.fetchall():
        k = register_code(cod)
        if not k:
            continue
        a = mv.setdefault(k, [0, 0.0, '', 0])
        a[0] += int(c or 0)
        a[1] += _f(s)
        a[2] = max(a[2], str(to_date(mx) or ''))
        a[3] += int(ck or 0)
    where2, params2 = '', []
    if cod_arts:
        ph2, params2 = _in(cod_arts)
        where2 = ' WHERE COD_ART IN (%s)' % ph2
    cursor.execute("SELECT COD_ART, SUM(QTE_SURSTK) FROM STOCK" + where2 + " GROUP BY COD_ART", params2)
    st = defaultdict(float)
    for cod, q in cursor.fetchall():
        k = register_code(cod, prefer=True)
        if k:
            st[k] += _f(q)
    mode = _inv_mode_setting()
    sigs = {}
    for k in set(mv) | set(st):
        c, s, mx, ck = mv.get(k, (0, 0.0, '', 0))
        sigs[k] = '%s:%s|%d|%.3f|%s|%d|%.3f' % (ALGO_VERSION, mode, c, s, mx, ck, st.get(k, 0.0))
    return sigs


def find_code_collisions(cursor):
    """Diagnostic : codes article écrits de plusieurs façons (casse / accents) dans SQL Server."""
    seen = defaultdict(set)
    for table, col in (('STOCK', 'COD_ART'), ('fiche_ebc', 'cod_art')):
        cursor.execute("SELECT DISTINCT %s FROM %s" % (col, table))
        for (c,) in cursor.fetchall():
            if norm_code(c):
                seen[art_key(c)].add((table, norm_code(c)))
    return {k: sorted(v) for k, v in seen.items() if len({x[1] for x in v}) > 1}


# ---------------------------------------------------------------------------
# 4) Écriture dans MySQL
# ---------------------------------------------------------------------------
def _setting(name, default):
    from django.conf import settings
    return getattr(settings, name, default)


def _save_batch(chunk_arts, ledgers, signatures, extra):
    from django.db import transaction
    from django.utils import timezone
    from core.models import StockEvolution, StockEvolutionState
    objs, states = [], {}
    now = timezone.now()
    for k in chunk_arts:
        disp = _trunc(display_code(k), LEN_ART)
        rows = ledgers.get(k, [])
        for r in rows:
            objs.append(StockEvolution(
                cod_art=disp, val_art=_trunc(r['val_art'], LEN_VAL) or '1', nat_stock=_trunc(r['nat_stock'], LEN_VAL) or '1',
                date_b=r['date'], stock_value=r['stock_after'], stock_before=r['stock_before'],
                movement_type=_trunc(r['movement_type'], LEN_MTYPE) or None, movement_qty=r['qty'],
                nature_bon=_trunc(r['nature'], LEN_NATURE) or None, class_cout=_trunc(r['class_cout'], LEN_CLASS) or None,
                num_bon=_trunc(r['num'], LEN_NUM) or None, seq=r['seq']))
        ex = extra.get(k, {})
        # dictionnaire par clé canonique : IMPOSSIBLE d'insérer deux fois le même article (même pour MySQL *_ci)
        states[k] = StockEvolutionState(
            cod_art=disp, signature=signatures.get(k, ''), nb_rows=len(rows),
            drift=ex.get('drift', 0.0), stock_now=ex.get('stock_now', 0.0), computed_at=now)
    to_delete = raw_variants([display_code(k) for k in chunk_arts] + list(chunk_arts))
    with transaction.atomic(using='default'):
        for i in range(0, len(to_delete), 500):
            StockEvolution.objects.filter(cod_art__in=to_delete[i:i + 500]).delete()
            StockEvolutionState.objects.filter(cod_art__in=to_delete[i:i + 500]).delete()
        StockEvolution.objects.bulk_create(objs, batch_size=1000)
        StockEvolutionState.objects.bulk_create(list(states.values()), batch_size=1000)


def _save(chunk_arts, ledgers, signatures, extra, dry_run=False, stats=None):
    if dry_run:
        return
    try:
        _save_batch(chunk_arts, ledgers, signatures, extra)
    except Exception as exc:
        if len(chunk_arts) == 1:
            _record_error(stats, chunk_arts[0], exc)
            return
        logger.warning('Lot de %d articles en échec (%s) : reprise article par article', len(chunk_arts), exc)
        for k in chunk_arts:
            try:
                _save_batch([k], ledgers, signatures, extra)
            except Exception as exc2:
                _record_error(stats, k, exc2)


def _record_error(stats, k, exc):
    logger.error('Article %s ignoré : %s: %s', display_code(k), type(exc).__name__, exc)
    if stats is not None:
        stats.setdefault('errors', []).append((display_code(k), '%s: %s' % (type(exc).__name__, exc)))


def rebuild_articles(cursor, cod_arts, nature_rules, signatures=None, inv_mode=None, dry_run=False, stats=None):
    """Recalcule et enregistre les articles donnés (un passage SQL par bloc)."""
    stats = stats if stats is not None else {}
    inv_mode = (inv_mode or _inv_mode_setting())
    same_day = _setting('PETRO_STOCK_INV_SAME_DAY', 'last')
    keys = []
    for c in cod_arts:
        k = register_code(c)
        if k and k not in keys:
            keys.append(k)
    for i in range(0, len(keys), CHUNK):
        part = keys[i:i + CHUNK]
        stock_now = fetch_stock_now(cursor, part)
        movements = fetch_movements(cursor, part, stock_now)
        sig = signatures if signatures else fetch_signatures(cursor, part)
        ledgers, extra = {}, {}
        for k in part:
            rows, rep = build_ledger(movements.get(k, []), stock_now.get(k, {}), nature_rules,
                                     inv_mode=inv_mode, inv_same_day=same_day)
            ledgers[k] = rows
            extra[k] = {'drift': round(sum(abs(v) for v in rep['drift'].values()), 3),
                        'stock_now': round(sum(stock_now.get(k, {}).values()), 3)}
            stats['rows'] = stats.get('rows', 0) + len(rows)
            stats['articles'] = stats.get('articles', 0) + 1
            if extra[k]['drift'] > EPS:
                stats['drift_articles'] = stats.get('drift_articles', 0) + 1
            if rep.get('inv_mode') == 'delta' and (inv_mode or '').lower() == 'auto':
                stats['inv_delta_articles'] = stats.get('inv_delta_articles', 0) + 1
            stats['negatives'] = stats.get('negatives', 0) + rep['negatives']
            for n, c in rep['unknown_natures'].items():
                un = stats.setdefault('unknown_natures', {})
                un[n] = un.get(n, 0) + c
        _save(part, ledgers, sig, extra, dry_run=dry_run, stats=stats)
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
            targets = [register_code(cod_art)]
            sigs = fetch_signatures(cursor, targets)
            if targets[0] not in sigs:
                targets = []
        else:
            sigs = fetch_signatures(cursor)
            targets = sorted(sigs)
            if mode == 'incremental':
                known = {art_key(c): s for c, s in StockEvolutionState.objects.values_list('cod_art', 'signature')}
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
        known_raw = set(StockEvolutionState.objects.values_list('cod_art', flat=True))
        known_raw |= set(StockEvolution.objects.values_list('cod_art', flat=True).distinct())
        gone = sorted({c for c in known_raw if art_key(c) not in sigs})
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
    k = register_code(cod_art)
    if not k:
        return False
    now = time.time()
    if now - _FRESH.get(k, 0) < min_interval:
        return False
    _FRESH[k] = now
    try:
        with connections[SQL_ALIAS].cursor() as cursor:
            sigs = fetch_signatures(cursor, [k])
            sig = sigs.get(k)
            if sig is None:
                return False
            known = StockEvolutionState.objects.filter(cod_art__in=raw_variants([k])) \
                .values_list('signature', flat=True).first()
            if known == sig:
                return False
            st = rebuild_articles(cursor, [k], load_nature_rules(), signatures=sigs)
            if st.get('errors'):
                return False
            logger.info('stock_evolution recalculé pour %s', display_code(k))
            return True
    except Exception:
        logger.exception('ensure_fresh(%s) a échoué', cod_art)
        return False


# ---------------------------------------------------------------------------
# 4 bis) Copie « diagnostic » dans stock_evolution_workflow (avec num_bon)
# ---------------------------------------------------------------------------
_MIRRORED = {}
_MIRROR_FAILED = [False]


def mirror_to_workflow(session_id, cod_art, series):
    """
    Écrit la série lue dans stock_evolution_workflow en UNE requête (bulk_create), uniquement si elle a changé
    depuis la dernière copie de (session, article). Colonnes : num_bon, val_art, nat_stock, seq, stock_before…
    Ne doit JAMAIS faire échouer l'écran Statistiques.
    """
    if not session_id or series is None or series.empty() or _MIRROR_FAILED[0]:
        return 0
    sig = (len(series.events), series.final_total, series.events[-1]['seq'], series.events[0]['seq'])
    ck = (session_id, art_key(cod_art))
    if _MIRRORED.get(ck) == sig:
        return 0
    try:
        from django.db import transaction
        from core.models import StockEvolutionWorkflow
        objs = [StockEvolutionWorkflow(
            session_id=session_id, cod_art=_trunc(cod_art, LEN_ART), date_b=e['date'],
            stock_value=e['stock_after'], stock_before=e['stock_before'],
            movement_type=_trunc(e['movement_type'], LEN_MTYPE) or None, movement_qty=e['qty'],
            nature_bon=_trunc(e['nature'], LEN_NATURE) or None, class_cout=_trunc(e['class_cout'], LEN_CLASS) or None,
            num_bon=_trunc(e['num'], LEN_NUM) or None, val_art=_trunc(e['val_art'], LEN_VAL) or '1',
            nat_stock=_trunc(e['nat_stock'], LEN_VAL) or '1', seq=e['seq']) for e in series.events]
        with transaction.atomic(using='default'):
            StockEvolutionWorkflow.objects.filter(session_id=session_id,
                                                  cod_art__in=raw_variants([cod_art])).delete()
            StockEvolutionWorkflow.objects.bulk_create(objs, batch_size=1000)
        _MIRRORED[ck] = sig
        if len(_MIRRORED) > 5000:
            _MIRRORED.clear()
        return len(objs)
    except Exception as exc:
        # typiquement : migration 0046 non appliquée -> on n'insiste pas
        _MIRROR_FAILED[0] = True
        logger.warning('copie vers stock_evolution_workflow désactivée (%s). Avez-vous lancé « manage.py migrate » ?', exc)
        return 0


def purge_workflow(older_than_hours=48):
    """Supprime les anciennes copies de diagnostic."""
    try:
        from django.utils import timezone
        from core.models import StockEvolutionWorkflow
        cut = timezone.now() - timedelta(hours=older_than_hours)
        return StockEvolutionWorkflow.objects.filter(created_at__lt=cut).delete()[0]
    except Exception:       # pragma: no cover
        return 0


# ---------------------------------------------------------------------------
# 5) Audit : vérifie la cohérence de la méthode sur vos données (n'écrit rien)
# ---------------------------------------------------------------------------
def audit(limit=None, csv_path=None, progress=None):
    import csv
    from django.db import connections
    rules = load_nature_rules()
    res = {'rules': rules, 'articles': 0, 'with_inv': 0, 'ok_abs': 0, 'ok_delta': 0,
           'unknown_natures': {}, 'negatives': 0, 'worst': [], 'natures': {}, 'collisions': {}}
    lines = []
    with connections[SQL_ALIAS].cursor() as cursor:
        try:
            res['collisions'] = find_code_collisions(cursor)
        except Exception as exc:       # pragma: no cover
            logger.warning('diagnostic des doublons de code impossible: %s', exc)
        cursor.execute("SELECT DISTINCT COD_ART FROM STOCK")
        arts = sorted({register_code(r[0], prefer=True) for r in cursor.fetchall()} - {''})
        if limit:
            arts = arts[:limit]
        for i in range(0, len(arts), CHUNK):
            part = arts[i:i + CHUNK]
            now = fetch_stock_now(cursor, part)
            mvs = fetch_movements(cursor, part, now)
            for k in part:
                m = mvs.get(k, [])
                res['articles'] += 1
                for x in m:
                    n = res['natures'].setdefault(x['nature'] or '(vide)', {'n': 0, 'qty': 0.0})
                    n['n'] += 1
                    n['qty'] += x['qty']
                has_inv = _has_inv(m)
                _, rep_a = build_ledger(m, now.get(k, {}), rules, 'absolute')
                _, rep_d = build_ledger(m, now.get(k, {}), rules, 'delta')
                da = sum(abs(v) for v in rep_a['drift'].values())
                dd = sum(abs(v) for v in rep_d['drift'].values())
                res['negatives'] += rep_a['negatives']
                for kk, v in rep_a['unknown_natures'].items():
                    res['unknown_natures'][kk] = res['unknown_natures'].get(kk, 0) + v
                if has_inv:
                    res['with_inv'] += 1
                    res['ok_abs'] += 1 if da <= EPS else 0
                    res['ok_delta'] += 1 if dd <= EPS else 0
                lines.append((display_code(k), len(m), has_inv, round(da, 3), round(dd, 3)))
            if progress:
                progress(min(i + CHUNK, len(arts)), len(arts))
    lines.sort(key=lambda r: -min(r[3], r[4]))
    res['worst'] = lines[:15]
    if csv_path:
        with open(csv_path, 'w', newline='', encoding='utf-8-sig') as fh:
            w = csv.writer(fh, delimiter=';')
            w.writerow(['cod_art', 'nb_mouvements', 'a_inventaire', 'ecart_si_INV_absolu', 'ecart_si_INV_delta'])
            w.writerows(lines)
    return res
