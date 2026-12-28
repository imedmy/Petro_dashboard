# apps/articles/stats_general.py
# =============================================================================
#  Moteur "Statistiques & Historiques" (vue GLOBALE, sans filtre Code Article)
#
#  Pourquoi c'est rapide (vs. l'ancienne version) :
#   1. Pagination faite par SQL Server (OFFSET/FETCH) -> on ne rapatrie plus
#      toutes les lignes pour les découper ensuite en Python.
#   2. Le total de lignes vient de COUNT(*) OVER() dans la même requête
#      (plus de 2 requêtes COUNT supplémentaires).
#   3. Aucune jointure sur les petites tables de référence (centre, clascout,
#      NatureStock...) : chargées une fois, mises en cache, résolues en Python.
#   4. Les infos coûteuses (centre d'un bon d'achat via fiche_ebc, PUMP via
#      STOCK) sont chargées "tardivement" uniquement pour les lignes de la
#      page affichée (<= 200 lignes) et non pour toute la table.
#   5. KPI + graphique = UNE requête agrégée (GROUP BY mois) mise en cache
#      5 minutes, partagée par tous les onglets.
#   6. Recherche : préfixe (sargable) sur N° bon / code article / N° BC,
#      "contient" uniquement sur le libellé.
#   7. Dates :  date_b >= :min AND date_b < :max+1  (sargable, inclut la
#      journée de fin entière).
#
#  La base SQL Server est en lecture seule (utilisateur "Consulte") : aucune
#  création d'index n'est tentée ici (voir optimisation_indexes.sql pour le DBA).
# =============================================================================
import logging
import hashlib
import time
from datetime import date, datetime, timedelta
from decimal import Decimal

from django.core.cache import cache
from django.db import connections

logger = logging.getLogger(__name__)

DB_ALIAS = 'sql_server'
TTL_REF = 600          # tables de référence : 10 min
TTL_AGG = 300          # agrégats / KPI : 5 min
MAX_PAGE = 200
MAX_EXPORT_ROWS = 50000
MAX_MONTHS = 120

MONTHS_FR = ['Jan', 'Fév', 'Mar', 'Avr', 'Mai', 'Jun',
             'Juil', 'Aoû', 'Sep', 'Oct', 'Nov', 'Déc']

# Onglets "mouvements" -> table source (vues/tables ERP)
MOVE_TABS = {
    'achat':        {'table': 'Etat_b1', 'type': 'Achat',        'sens': 'Entrée'},
    'consommation': {'table': 'Etat_b2', 'type': 'Consommation', 'sens': 'Sortie'},
    'retours':      {'table': 'Etat_b3', 'type': 'Retour',       'sens': 'Entrée'},
    'prestations':  {'table': 'Etat_b4', 'type': 'Prestation',   'sens': 'Sortie'},
}
ALL_TABS = list(MOVE_TABS.keys()) + ['mouvements', 'commandees', 'resume']

# Colonnes triables (liste blanche : clé JSON -> colonne de la sous-requête)
SORT_MOVE = {
    'date_b': 'date_b', 'numero_bon': 'numero_bon', 'cod_art': 'cod_art',
    'lib_art': 'lib_art', 'qte_mvt': 'qte_mvt', 'nat_stock': 'nat_stock',
    'class_cout': 'class_cout', 'centr_cout': 'centr_cout',
    'doc_ref': 'doc_ref', 'type': 'type',
}
SORT_CMD = {
    'numero_com': 'NUMERO_COM', 'date_com': 'DAT_COM', 'lib_fourn': 'LIB_FOURN',
    'cod_art': 'COD_ART', 'lib_art': 'LIB_ART', 'qte_cmd': 'QTE',
    'qte_recue': 'QTE_RECUE', 'qte_restante': 'QTE_RESTANTE',
    'montant_ht': 'MONTANT_HT', 'derniere_reception': 'DERNIERE_RECEPTION',
    'statut': 'STATUT_ORD',
}


# =============================================================================
#  Filtres
# =============================================================================
def _parse_date(value, default):
    if isinstance(value, date):
        return value
    try:
        return datetime.strptime((value or '').strip()[:10], '%Y-%m-%d').date()
    except Exception:
        return default


def like_escape(text):
    """Échappe les caractères spéciaux de LIKE (SQL Server)."""
    return text.replace('[', '[[]').replace('%', '[%]').replace('_', '[_]')


class Filters:
    def __init__(self, params):
        today = date.today()
        self.date_min = _parse_date(params.get('date_min'), date(today.year, 1, 1))
        self.date_max = _parse_date(params.get('date_max'), today)
        if self.date_min > self.date_max:
            self.date_min, self.date_max = self.date_max, self.date_min
        self.date_max_excl = self.date_max + timedelta(days=1)

        def g(k):
            return (params.get(k) or '').strip()

        self.nat_stock = g('nat_stock')
        self.val_art = g('val_art')
        self.classe_cout = g('classe_cout')
        self.centre_cout = g('centre_cout')
        self.fournisseur = g('fournisseur')
        self.etat = g('etat') or 'all'
        self.inclure_annulees = g('inclure_annulees') in ('1', 'true', 'on')
        self.search = g('search')[:80]

    def cache_key(self, prefix):
        raw = '|'.join(str(x) for x in (
            self.date_min, self.date_max, self.nat_stock, self.val_art,
            self.classe_cout, self.centre_cout, self.fournisseur, self.etat,
            self.inclure_annulees, self.search))
        return "sg:%s:%s" % (prefix, hashlib.md5(raw.encode('utf-8')).hexdigest())


# =============================================================================
#  Utilitaires
# =============================================================================
def clean(v):
    if isinstance(v, Decimal):
        return float(v)
    if isinstance(v, datetime):
        return v.date().isoformat()
    if isinstance(v, date):
        return v.isoformat()
    if isinstance(v, bytes):
        return v.decode('utf-8', 'ignore')
    if isinstance(v, str):
        return v.strip()
    return v


def fnum(v):
    try:
        return float(v) if v not in (None, '') else 0.0
    except Exception:
        return 0.0


def _rows_as_dicts(cursor):
    cols = [c[0] for c in cursor.description]
    return [dict(zip(cols, [clean(x) for x in r])) for r in cursor.fetchall()]


_COL_CACHE = {}


def has_column(table, col):
    """Sonde (1 fois par processus) l'existence d'une colonne dans une table/vue."""
    key = (table.lower(), col.lower())
    if key in _COL_CACHE:
        return _COL_CACHE[key]
    ok = False
    try:
        with connections[DB_ALIAS].cursor() as c2:
            c2.execute("SELECT TOP 0 %s FROM %s" % (col, table))
            ok = True
    except Exception:
        ok = False
    _COL_CACHE[key] = ok
    return ok


def month_range(d1, d2):
    cur = d1.replace(day=1)
    out = []
    while cur <= d2 and len(out) < MAX_MONTHS:
        out.append((cur.year, cur.month))
        cur = cur.replace(year=cur.year + 1, month=1) if cur.month == 12 else cur.replace(month=cur.month + 1)
    return out


def month_label(y, m):
    return "%s %s" % (MONTHS_FR[m - 1], str(y)[-2:])


def _chunks(seq, n=500):
    for i in range(0, len(seq), n):
        yield seq[i:i + n]


# =============================================================================
#  Tables de référence (cache)
# =============================================================================
def _cached(key, ttl, loader):
    data = cache.get(key)
    if data is None:
        data = loader()
        if data:
            cache.set(key, data, ttl)
    return data


def get_centres_map():
    def load():
        try:
            with connections[DB_ALIAS].cursor() as c:
                c.execute("SELECT centr_cout, lib_centre FROM centre")
                return {str(r[0]).strip(): (r[1] or '').strip() for r in c.fetchall() if r[0] is not None}
        except Exception as e:
            logger.warning("stats: centres indisponibles: %s", e)
            return {}
    return _cached('sg:ref:centres', TTL_REF, load)


def get_classes_map():
    def load():
        try:
            with connections[DB_ALIAS].cursor() as c:
                c.execute("SELECT class_cout, lib_cl_c FROM clascout")
                return {str(r[0]).strip(): (r[1] or '').strip() for r in c.fetchall() if r[0] is not None}
        except Exception as e:
            logger.warning("stats: classes de coût indisponibles: %s", e)
            return {}
    return _cached('sg:ref:classes', TTL_REF, load)


def get_natures_map():
    def load():
        try:
            from core.models import NatureStock
            return {str(n.code_nature).strip(): n.libelle_nature
                    for n in NatureStock.objects.only('code_nature', 'libelle_nature')}
        except Exception as e:
            logger.warning("stats: nature stock indisponible: %s", e)
            return {}
    return _cached('sg:ref:natures', TTL_REF, load)


def get_fournisseurs_list():
    def load():
        try:
            with connections[DB_ALIAS].cursor() as c:
                c.execute("SELECT CODE_FOURN, LIB_FOURN FROM fourniss ORDER BY LIB_FOURN")
                return [[str(r[0]).strip(), (r[1] or '').strip()] for r in c.fetchall() if r[0] is not None]
        except Exception as e:
            logger.warning("stats: fournisseurs indisponibles: %s", e)
            return []
    return _cached('sg:ref:fournisseurs', TTL_REF, load)


def get_lookups():
    """Données des listes déroulantes du formulaire (mises en cache)."""
    natures = [{'code': k, 'label': v} for k, v in sorted(get_natures_map().items())]
    classes = [{'code': k, 'label': v} for k, v in sorted(get_classes_map().items())]
    centres = [{'code': k, 'label': v} for k, v in sorted(get_centres_map().items())]
    fournisseurs = [{'code': c, 'label': l} for c, l in get_fournisseurs_list()]
    valeurs = []
    try:
        from core.models import ValeurArticle
        valeurs = [{'code': str(v.code_valeur), 'label': v.libelle_valeur}
                   for v in ValeurArticle.objects.all().order_by('code_valeur')]
    except Exception:
        pass
    if not valeurs:
        valeurs = [{'code': '1', 'label': '100%'}, {'code': '2', 'label': '75%'},
                   {'code': '3', 'label': '25%'}, {'code': '4', 'label': '0%'}]
    return {'natures': natures, 'valeurs': valeurs, 'classes': classes,
            'centres': centres, 'fournisseurs': fournisseurs}


# =============================================================================
#  Requêtes "mouvements" (achat / consommation / retours / prestations)
# =============================================================================
def _move_where(tab, f, alias='e'):
    cfg = MOVE_TABS[tab]
    table = cfg['table']
    conds = ["%s.date_b >= %%s" % alias, "%s.date_b < %%s" % alias]
    params = [f.date_min, f.date_max_excl]
    if f.nat_stock:
        conds.append("%s.nat_stock = %%s" % alias)
        params.append(f.nat_stock)
    if f.val_art and has_column(table, 'val_art'):
        conds.append("%s.val_art = %%s" % alias)
        params.append(f.val_art)
    if f.classe_cout:
        # [ASSAIN-V2] classes 0290…0299 : mouvements (par code article) postérieurs à la date de la campagne
        try:
            from .declasse_stats import class_condition as _decl_cond
            _dc = _decl_cond(alias, f.classe_cout)
        except Exception as _e:        # ne jamais casser la page
            logger.warning("stats déclassés: %s", _e)
            _dc = None
        if _dc:
            conds.append(_dc[0])
            params.extend(_dc[1])
        else:
            conds.append("%s.class_cout = %%s" % alias)
            params.append(f.classe_cout)
    if f.centre_cout:
        if has_column(table, 'centr_cout'):
            conds.append("%s.centr_cout = %%s" % alias)
        else:   # ex. Etat_b1 : le centre est porté par fiche_ebc
            conds.append("EXISTS (SELECT 1 FROM fiche_ebc fx WHERE fx.num = %s.numero_bon AND fx.centr_cout = %%s)" % alias)
        params.append(f.centre_cout)
    if f.search:
        s = like_escape(f.search)
        parts = ["%s.numero_bon LIKE %%s" % alias, "%s.cod_art LIKE %%s" % alias, "%s.lib_art LIKE %%s" % alias]
        params += [s + '%', s + '%', '%' + s + '%']
        if tab == 'achat' and has_column(table, 'doc_ref'):
            parts.append("%s.doc_ref LIKE %%s" % alias)
            params.append(s + '%')
        conds.append("(" + " OR ".join(parts) + ")")
    return " AND ".join(conds), params


def _move_select(tab, alias='e'):
    """Liste de colonnes homogène pour tous les types (compatible UNION ALL)."""
    cfg = MOVE_TABS[tab]
    t = cfg['table']
    is_b1 = (tab == 'achat')
    centre = ("CAST(%s.centr_cout AS VARCHAR(30))" % alias) if has_column(t, 'centr_cout') else "CAST(NULL AS VARCHAR(30))"
    valart = ("CAST(%s.val_art AS VARCHAR(10))" % alias) if has_column(t, 'val_art') else "CAST(NULL AS VARCHAR(10))"
    valeur = ("CAST(%s.valeur_tot AS FLOAT)" % alias) if is_b1 else "CAST(NULL AS FLOAT)"
    docref = ("CAST(%s.doc_ref AS VARCHAR(60))" % alias) if (is_b1 and has_column(t, 'doc_ref')) else "CAST(NULL AS VARCHAR(60))"
    dateref = ("CAST(%s.date_ref AS DATETIME)" % alias) if (is_b1 and has_column(t, 'date_ref')) else "CAST(NULL AS DATETIME)"
    return (
        "'{type}' AS type, '{sens}' AS sens, "
        "{a}.date_b AS date_b, CAST({a}.numero_bon AS VARCHAR(60)) AS numero_bon, "
        "CAST({a}.cod_art AS VARCHAR(60)) AS cod_art, CAST({a}.lib_art AS VARCHAR(255)) AS lib_art, "
        "CAST({a}.qte_mvt AS FLOAT) AS qte_mvt, CAST({a}.lib_um AS VARCHAR(30)) AS lib_um, "
        "CAST({a}.nat_stock AS VARCHAR(30)) AS nat_stock, CAST({a}.class_cout AS VARCHAR(30)) AS class_cout, "
        "{centre} AS centr_cout, {valart} AS val_art, {valeur} AS valeur_tot, {docref} AS doc_ref, {dateref} AS date_ref"
    ).format(type=cfg['type'], sens=cfg['sens'], a=alias, centre=centre, valart=valart,
             valeur=valeur, docref=docref, dateref=dateref)


def _order_clause(sort, direction, allowed, default, tie):
    col = allowed.get(sort or '')
    d = 'ASC' if (direction or '').lower() == 'asc' else 'DESC'
    if not col:
        return "ORDER BY m.%s DESC, m.%s DESC" % (default, tie)
    return "ORDER BY m.%s %s, m.%s DESC" % (col, d, tie)


def _inner_movements(tab, f):
    tabs = list(MOVE_TABS) if tab == 'mouvements' else [tab]
    branches, params = [], []
    for t in tabs:
        where, p = _move_where(t, f)
        branches.append("SELECT %s FROM %s e WHERE %s" % (_move_select(t), MOVE_TABS[t]['table'], where))
        params += p
    return " UNION ALL ".join(branches), params


def _fetch_movements(tab, f, sort, direction, offset, limit):
    """Retourne (rows, total). Pagination et total gérés par SQL Server."""
    inner, params = _inner_movements(tab, f)
    order = _order_clause(sort, direction, SORT_MOVE, 'date_b', 'numero_bon')
    sql = ("SELECT m.*, COUNT(*) OVER() AS _total FROM (%s) m %s "
           "OFFSET %%s ROWS FETCH NEXT %%s ROWS ONLY") % (inner, order)
    with connections[DB_ALIAS].cursor() as c:
        c.execute(sql, list(params) + [int(offset), int(limit)])
        rows = _rows_as_dicts(c)
    total = rows[0]['_total'] if rows else 0
    if not rows and offset > 0:
        with connections[DB_ALIAS].cursor() as c:
            c.execute("SELECT COUNT(*) FROM (%s) m" % inner, params)
            total = c.fetchone()[0]
    for r in rows:
        r.pop('_total', None)
    return rows, int(total or 0)


def _enrich_movements(rows):
    """Chargement tardif (lignes de la page uniquement) : centre, PUMP, libellés."""
    if not rows:
        return rows
    centres, classes, natures = get_centres_map(), get_classes_map(), get_natures_map()

    # centre manquant (achats) -> fiche_ebc, uniquement pour les bons de la page
    need = sorted({r['numero_bon'] for r in rows if not r.get('centr_cout') and r.get('numero_bon')})
    centre_by_bon = {}
    if need:
        try:
            with connections[DB_ALIAS].cursor() as c:
                for chunk in _chunks(need):
                    ph = ','.join(['%s'] * len(chunk))
                    c.execute("SELECT num, MAX(centr_cout) FROM fiche_ebc WHERE num IN (%s) GROUP BY num" % ph, chunk)
                    for num, cc in c.fetchall():
                        if cc:
                            centre_by_bon[str(num).strip()] = str(cc).strip()
        except Exception as e:
            logger.warning("stats: centre via fiche_ebc indisponible: %s", e)

    # PUMP pour les lignes sans valeur (consommation / retours / prestations)
    arts = sorted({r['cod_art'] for r in rows if r.get('valeur_tot') is None and r.get('cod_art')})
    pump = {}
    if arts:
        try:
            with connections[DB_ALIAS].cursor() as c:
                for chunk in _chunks(arts):
                    ph = ','.join(['%s'] * len(chunk))
                    c.execute("SELECT COD_ART, VAL_ART, PUMP FROM STOCK WHERE COD_ART IN (%s)" % ph, chunk)
                    for cod, va, pm in c.fetchall():
                        cod = str(cod).strip()
                        pu = fnum(pm) / 1000.0
                        pump[(cod, str(va).strip() if va is not None else '')] = pu
                        pump.setdefault((cod, '*'), pu)
        except Exception as e:
            logger.warning("stats: PUMP indisponible: %s", e)

    for r in rows:
        if not r.get('centr_cout'):
            r['centr_cout'] = centre_by_bon.get(str(r.get('numero_bon') or '').strip())
        cc = str(r.get('centr_cout') or '').strip()
        r['lib_centre'] = centres.get(cc, '') if cc else ''
        r['lib_cl_c'] = classes.get(str(r.get('class_cout') or '').strip(), '')
        kn = str(r.get('nat_stock') or '').strip()
        r['libelle_nature'] = natures.get(kn, kn)
        q = fnum(r.get('qte_mvt'))
        if r.get('valeur_tot') is not None:           # achat : valeur réelle
            v = fnum(r['valeur_tot'])
            r['pu'] = round(v / q, 3) if q else 0.0
            r['valeur'] = round(v, 3)
            r['valeur_estimee'] = False
        else:                                           # autres : PUMP actuel
            cod = str(r.get('cod_art') or '').strip()
            pu = pump.get((cod, str(r.get('val_art') or '').strip()), pump.get((cod, '*'), 0.0))
            r['pu'] = round(pu, 3)
            r['valeur'] = round(pu * q, 3)
            r['valeur_estimee'] = True
        r.pop('valeur_tot', None)
    return rows


# =============================================================================
#  Agrégats (KPI + graphiques) : UNE requête pour tous les onglets
# =============================================================================
_STOCK_DERIVED = "(SELECT COD_ART, VAL_ART, MAX(PUMP) AS PUMP FROM STOCK GROUP BY COD_ART, VAL_ART)"


def get_aggregates(f):
    key = f.cache_key('agg')
    hit = cache.get(key)
    if hit is not None:
        hit['_cached'] = True
        return hit
    branches, params = [], []
    for tab, cfg in MOVE_TABS.items():
        where, p = _move_where(tab, f)
        t = cfg['table']
        if tab == 'achat':
            val = "SUM(CAST(e.valeur_tot AS FLOAT))"
            frm = "%s e" % t
        else:
            val = "SUM(CAST(e.qte_mvt AS FLOAT) * COALESCE(s.PUMP, 0) / 1000.0)"
            if has_column(t, 'val_art'):
                frm = "%s e LEFT JOIN %s s ON s.COD_ART = e.cod_art AND s.VAL_ART = e.val_art" % (t, _STOCK_DERIVED)
            else:
                frm = "%s e LEFT JOIN %s s ON s.COD_ART = e.cod_art" % (t, _STOCK_DERIVED)
        branches.append(
            "SELECT '%s' AS tab, YEAR(e.date_b) AS yr, MONTH(e.date_b) AS mth, COUNT(*) AS n, "
            "SUM(CAST(e.qte_mvt AS FLOAT)) AS q, %s AS v FROM %s WHERE %s "
            "GROUP BY YEAR(e.date_b), MONTH(e.date_b)" % (tab, val, frm, where))
        params += p
    out = {t: {} for t in MOVE_TABS}
    with connections[DB_ALIAS].cursor() as c:
        c.execute(" UNION ALL ".join(branches), params)
        for tab, yr, mth, n, q, v in c.fetchall():
            out[tab][(int(yr), int(mth))] = (int(n or 0), fnum(q), fnum(v))
    months = month_range(f.date_min, f.date_max)
    res = {'months': [month_label(y, m) for y, m in months], 'tabs': {}}
    zero = (0, 0.0, 0.0)
    for tab in MOVE_TABS:
        n = [out[tab].get(k, zero)[0] for k in months]
        q = [round(out[tab].get(k, zero)[1], 3) for k in months]
        v = [round(out[tab].get(k, zero)[2], 3) for k in months]
        res['tabs'][tab] = {'count': sum(n), 'qty': round(sum(q), 3), 'value': round(sum(v), 3),
                            'n': n, 'q': q, 'v': v}
    cache.set(key, res, TTL_AGG)
    res['_cached'] = False
    return res


def _chart_for(tab, agg):
    labels = agg['months']
    names = [tab] if tab in MOVE_TABS else list(MOVE_TABS)
    return {'labels': labels, 'series': [
        {'name': MOVE_TABS[t]['type'], 'q': agg['tabs'][t]['q'], 'v': agg['tabs'][t]['v']} for t in names]}


# =============================================================================
#  Onglet "Articles commandés"
# =============================================================================
def _cmd_ctes(f):
    """CTE : commandes filtrées -> lignes agrégées par (BC, article) -> réceptions."""
    cmd_conds = ["c.DAT_COM >= %s", "c.DAT_COM < %s"]
    p = [f.date_min, f.date_max_excl]
    if not f.inclure_annulees:
        cmd_conds.append("ISNULL(CAST(c.FLAG_ANNUL AS VARCHAR(5)), '0') <> '1'")
    if f.fournisseur:
        cmd_conds.append("c.CODE_FOURN = %s")
        p.append(f.fournisseur)
    sql = """
    WITH cmd AS (
        SELECT c.NUMERO_COM, c.DAT_COM, c.CODE_FOURN, c.FLAG_ANNUL
        FROM COMMANDE c WHERE {cmd_where}
    ),
    lines AS (
        SELECT L.NUMERO_COM, L.COD_ART,
               MAX(CAST(L.LIB_ART AS VARCHAR(255))) AS LIB_ART,
               MAX(CAST(L.UNITE_MES AS VARCHAR(30))) AS UNITE_MES,
               SUM(ISNULL(TRY_CAST(L.QTE AS FLOAT), 0)) AS QTE,
               SUM(ISNULL(TRY_CAST(L.QTE AS FLOAT), 0) * ISNULL(TRY_CAST(L.PRIX_UNIT AS FLOAT), 0)) AS MONTANT_HT
        FROM LIGNECOM L
        WHERE L.type_item = 'M' AND L.COD_ART IS NOT NULL
          AND L.NUMERO_COM IN (SELECT NUMERO_COM FROM cmd)
        GROUP BY L.NUMERO_COM, L.COD_ART
    ),
    rec AS (
        SELECT b.doc_ref, b.cod_art, SUM(CAST(b.qte_mvt AS FLOAT)) AS QTE_RECUE, MAX(b.date_b) AS DERNIERE_RECEPTION
        FROM Etat_b1 b
        WHERE b.doc_ref IN (SELECT NUMERO_COM FROM cmd)
        GROUP BY b.doc_ref, b.cod_art
    ),
    base AS (
        SELECT cmd.NUMERO_COM, cmd.DAT_COM, cmd.CODE_FOURN, cmd.FLAG_ANNUL,
               CAST(fo.LIB_FOURN AS VARCHAR(255)) AS LIB_FOURN,
               l.COD_ART, l.LIB_ART, l.UNITE_MES, l.QTE, l.MONTANT_HT,
               ISNULL(r.QTE_RECUE, 0) AS QTE_RECUE, r.DERNIERE_RECEPTION,
               l.QTE - ISNULL(r.QTE_RECUE, 0) AS QTE_RESTANTE,
               CASE WHEN ISNULL(r.QTE_RECUE, 0) <= 0 THEN 0
                    WHEN ISNULL(r.QTE_RECUE, 0) < l.QTE THEN 1 ELSE 2 END AS STATUT_ORD
        FROM cmd
        INNER JOIN lines l ON l.NUMERO_COM = cmd.NUMERO_COM
        LEFT JOIN fourniss fo ON fo.CODE_FOURN = cmd.CODE_FOURN
        LEFT JOIN rec r ON r.doc_ref = l.NUMERO_COM AND r.cod_art = l.COD_ART
    )""".replace('{cmd_where}', ' AND '.join(cmd_conds))
    return sql, p


def _cmd_where(f):
    conds, p = [], []
    if f.etat == 'non_recu':
        conds.append("STATUT_ORD = 0")
    elif f.etat == 'partiel':
        conds.append("STATUT_ORD = 1")
    elif f.etat == 'solde':
        conds.append("STATUT_ORD = 2")
    elif f.etat == 'a_recevoir':
        conds.append("STATUT_ORD IN (0, 1)")
    if f.search:
        s = like_escape(f.search)
        conds.append("(NUMERO_COM LIKE %s OR COD_ART LIKE %s OR LIB_ART LIKE %s OR LIB_FOURN LIKE %s)")
        p += [s + '%', s + '%', '%' + s + '%', '%' + s + '%']
    return ((" WHERE " + " AND ".join(conds)) if conds else ""), p


def _fetch_commandees(f, sort, direction, offset, limit):
    cte, p1 = _cmd_ctes(f)
    where, p2 = _cmd_where(f)
    col = SORT_CMD.get(sort or '')
    d = 'ASC' if (direction or '').lower() == 'asc' else 'DESC'
    if col:
        order = "ORDER BY %s %s, NUMERO_COM DESC, COD_ART" % (col, d)
    else:
        order = "ORDER BY DAT_COM DESC, NUMERO_COM DESC, COD_ART"
    sql = (cte + " SELECT NUMERO_COM, DAT_COM, CODE_FOURN, LIB_FOURN, COD_ART, LIB_ART, UNITE_MES, QTE, QTE_RECUE, "
           "QTE_RESTANTE, MONTANT_HT, DERNIERE_RECEPTION, STATUT_ORD, FLAG_ANNUL, COUNT(*) OVER() AS _total "
           "FROM base%s %s OFFSET %%s ROWS FETCH NEXT %%s ROWS ONLY" % (where, order))
    with connections[DB_ALIAS].cursor() as c:
        c.execute(sql, p1 + p2 + [int(offset), int(limit)])
        rows = _rows_as_dicts(c)
    total = rows[0]['_total'] if rows else 0
    if not rows and offset > 0:
        with connections[DB_ALIAS].cursor() as c:
            c.execute(cte + " SELECT COUNT(*) FROM base%s" % where, p1 + p2)
            total = c.fetchone()[0]
    labels = {0: 'Non reçu', 1: 'Partiel', 2: 'Soldé'}
    out = []
    for r in rows:
        qte, rec = fnum(r['QTE']), fnum(r['QTE_RECUE'])
        out.append({
            'numero_com': r['NUMERO_COM'], 'date_com': r['DAT_COM'],
            'code_fourn': r['CODE_FOURN'], 'lib_fourn': r['LIB_FOURN'] or r['CODE_FOURN'] or '',
            'cod_art': r['COD_ART'], 'lib_art': r['LIB_ART'] or '', 'unite': r['UNITE_MES'] or '',
            'qte_cmd': round(qte, 3), 'qte_recue': round(rec, 3),
            'qte_restante': round(max(qte - rec, 0.0), 3),
            'pct_recu': round(min(rec / qte * 100.0, 100.0), 1) if qte else 0.0,
            'pu_moyen': round(fnum(r['MONTANT_HT']) / qte, 3) if qte else 0.0,
            'montant_ht': round(fnum(r['MONTANT_HT']), 3),
            'derniere_reception': r['DERNIERE_RECEPTION'],
            'statut': labels.get(int(r['STATUT_ORD'] or 0), ''),
            'statut_code': int(r['STATUT_ORD'] or 0),
            'annulee': str(r['FLAG_ANNUL'] or '0') == '1',
        })
    return out, int(total or 0)


def _agg_commandees(f):
    key = f.cache_key('cmd')
    hit = cache.get(key)
    if hit is not None:
        hit['_cached'] = True
        return hit
    cte, p1 = _cmd_ctes(f)
    where, p2 = _cmd_where(f)
    with connections[DB_ALIAS].cursor() as c:
        c.execute(cte + """ SELECT COUNT(*), COUNT(DISTINCT NUMERO_COM), COALESCE(SUM(QTE), 0), COALESCE(SUM(QTE_RECUE), 0),
                 COALESCE(SUM(MONTANT_HT), 0),
                 COALESCE(SUM(CASE WHEN STATUT_ORD = 0 THEN 1 ELSE 0 END), 0),
                 COALESCE(SUM(CASE WHEN STATUT_ORD = 1 THEN 1 ELSE 0 END), 0),
                 COALESCE(SUM(CASE WHEN STATUT_ORD = 2 THEN 1 ELSE 0 END), 0)
                 FROM base%s""" % where, p1 + p2)
        n, nb, q, r, m, s0, s1, s2 = c.fetchone()
        c.execute(cte + """ SELECT YEAR(DAT_COM), MONTH(DAT_COM), COALESCE(SUM(QTE), 0), COALESCE(SUM(QTE_RECUE), 0),
                 COALESCE(SUM(MONTANT_HT), 0) FROM base%s GROUP BY YEAR(DAT_COM), MONTH(DAT_COM)""" % where, p1 + p2)
        per = {(int(a), int(b)): (fnum(x), fnum(y), fnum(z)) for a, b, x, y, z in c.fetchall()}
    months = month_range(f.date_min, f.date_max)
    zero = (0.0, 0.0, 0.0)
    res = {
        'kpis': {'count': int(n or 0), 'commandes': int(nb or 0), 'qty': round(fnum(q), 3),
                 'recue': round(fnum(r), 3), 'reste': round(max(fnum(q) - fnum(r), 0.0), 3),
                 'montant': round(fnum(m), 3), 'non_recu': int(s0 or 0), 'partiel': int(s1 or 0),
                 'solde': int(s2 or 0)},
        'chart': {'labels': [month_label(y, mm) for y, mm in months], 'series': [
            {'name': 'Qté commandée', 'q': [round(per.get(k, zero)[0], 3) for k in months],
             'v': [round(per.get(k, zero)[2], 3) for k in months]},
            {'name': 'Qté reçue', 'q': [round(per.get(k, zero)[1], 3) for k in months],
             'v': [0 for _ in months]}]},
    }
    cache.set(key, res, TTL_AGG)
    res['_cached'] = False
    return res


# =============================================================================
#  API publique
# =============================================================================
def get_tab_data(tab, f, page=1, length=25, sort=None, direction='desc'):
    """Réponse complète d'un onglet : lignes (page) + KPI + graphique."""
    t0 = time.time()
    length = max(1, min(int(length or 25), MAX_PAGE))
    page = max(1, int(page or 1))
    offset = (page - 1) * length
    resp = {'tab': tab, 'page': page, 'length': length}

    if tab == 'resume':
        agg = get_aggregates(f)
        summary = [{'tab': t, 'type': MOVE_TABS[t]['type'], 'sens': MOVE_TABS[t]['sens'],
                    'count': agg['tabs'][t]['count'], 'qty': agg['tabs'][t]['qty'],
                    'value': agg['tabs'][t]['value']} for t in MOVE_TABS]
        e = sum(x['value'] for x in summary if x['sens'] == 'Entrée')
        s = sum(x['value'] for x in summary if x['sens'] == 'Sortie')
        resp.update({'rows': [], 'total': 0, 'summary': summary,
                     'kpis': {'count': sum(x['count'] for x in summary), 'entrees': round(e, 3),
                              'sorties': round(s, 3), 'solde': round(e - s, 3)},
                     'chart': _chart_for('resume', agg), 'cached': agg.get('_cached', False)})
    elif tab == 'commandees':
        rows, total = _fetch_commandees(f, sort, direction, offset, length)
        agg = _agg_commandees(f)
        resp.update({'rows': rows, 'total': total, 'kpis': agg['kpis'], 'chart': agg['chart'],
                     'cached': agg.get('_cached', False)})
    elif tab in MOVE_TABS or tab == 'mouvements':
        rows, total = _fetch_movements(tab, f, sort, direction, offset, length)
        rows = _enrich_movements(rows)
        agg = get_aggregates(f)
        if tab == 'mouvements':
            kp = {'count': sum(agg['tabs'][t]['count'] for t in MOVE_TABS)}
        else:
            a = agg['tabs'][tab]
            kp = {'count': a['count'], 'qty': a['qty'], 'value': a['value']}
        resp.update({'rows': rows, 'total': total, 'kpis': kp, 'chart': _chart_for(tab, agg),
                     'cached': agg.get('_cached', False)})
    else:
        raise ValueError("Onglet invalide")
    if f.classe_cout:        # [ASSAIN-V2]
        try:
            from .declasse_stats import info as _decl_info
            _di = _decl_info(f.classe_cout)
            if _di:
                resp['declasse'] = _di
        except Exception as _e:
            logger.warning("stats déclassés (info): %s", _e)
    resp['pages'] = max(1, -(-int(resp.get('total') or 0) // length))
    resp['elapsed_ms'] = int((time.time() - t0) * 1000)
    return resp


def iter_export_rows(tab, f, sort=None, direction='desc'):
    """Toutes les lignes filtrées (max MAX_EXPORT_ROWS) pour l'export Excel."""
    if tab == 'commandees':
        rows, _ = _fetch_commandees(f, sort, direction, 0, MAX_EXPORT_ROWS)
        return rows
    if tab in MOVE_TABS or tab == 'mouvements':
        rows, _ = _fetch_movements(tab, f, sort, direction, 0, MAX_EXPORT_ROWS)
        out = []
        for chunk in _chunks(rows, 500):
            out.extend(_enrich_movements(chunk))
        return out
    return []
