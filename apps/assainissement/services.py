# -*- coding: utf-8 -*-
# apps/assainissement/services.py   [ASSAIN]
"""
Logique métier des campagnes d'assainissement :

  * import des fichiers Excel de résultats (declasse_*.xlsx)  ->  import_workbook()
  * préparation de la liste d'une campagne depuis l'ERP (SQL Server, lecture seule)  ->  prepare_liste()
  * statistiques d'une campagne / de toutes les campagnes
  * historique d'assainissement d'un article (onglet « Détails (Déclassé) » de /articles/)
"""
import datetime as _dt
import json
import logging
import os
import re
import unicodedata
from decimal import Decimal, InvalidOperation

from django.db import connections, transaction
from django.db.models import Count, Max, Sum

from .models import (
    Campagne, Colis, ImportLog, Ligne,
    DEC_A_EXAMINER, DEC_CONSERVE, DEC_DECLASSE,
    ORIGINE_ETRANGERE, ORIGINE_INCONNUE, ORIGINE_LOCALE,
    ST_BROUILLON, ST_LISTE,
)

from .declasse_tools import (   # [ASSAIN-V2]
    CODE_NATURE, key_codes, make_key, norm_classe, norm_classe_prefix, norm_nature, campaign_cutoffs,
)

logger = logging.getLogger(__name__)

VAL_ART_PCT = {'1': Decimal('100'), '2': Decimal('75'), '3': Decimal('25'), '4': Decimal('0')}


# =============================================================================
# Outils de normalisation
# =============================================================================
def _ascii(value):
    s = unicodedata.normalize('NFKD', str(value if value is not None else ''))
    return ''.join(ch for ch in s if not unicodedata.combining(ch))


def _key(value):
    """Clé de comparaison d'un en-tête : sans accents, minuscules, '%' -> 'pct', sans ponctuation."""
    s = _ascii(value).lower().replace('%', 'pct')
    return re.sub(r'[^a-z0-9]+', '', s)


def clean(value, maxlen=None):
    if value is None:
        return ''
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    s = re.sub(r'\s+', ' ', str(value)).strip()
    return s[:maxlen] if maxlen else s


def clean_code(value, maxlen=40):
    return clean(value).replace(' ', '').upper()[:maxlen]


def norm_type(value):
    s = clean(value, 40)
    return s[:1].upper() + s[1:].lower() if s else ''


_LOTS = {
    'piecesderechange': 'Pièces de rechange', 'raccorderie': 'Raccorderies', 'tube': 'Tubes', 'fut': 'Fûts',
    'flacon': 'Flacons', 'engin': 'Engins', 'materielforage': 'Matériel forage', 'forage': 'Forage',
    'divers': 'Divers', 'diversinformatique': 'Divers informatique',
}


def norm_lot(value):
    """Uniformise les libellés de lots (« Pièces de rechanges » / « PIECES DE RECHANGE » -> « Pièces de rechange »)."""
    s = clean(value, 80)
    if not s:
        return ''
    k = _key(s)
    for cand in (k, k[:-1] if k.endswith('s') else k):
        if cand in _LOTS:
            return _LOTS[cand]
    return s[:1].upper() + s[1:].lower()


def norm_nature_stock(value):
    """[ASSAIN-V2] EXPL -> EXPLOITATION, SECU -> SECURITE, DECL -> DECLASSE …"""
    return norm_nature(value)


def norm_origine(value):
    s = _ascii(clean(value)).upper()
    if s.startswith('LOC'):
        return ORIGINE_LOCALE
    if s.startswith('ETR') or s.startswith('FOR') or s.startswith('IMP'):
        return ORIGINE_ETRANGERE
    return ''


def to_decimal(value, default=Decimal('0'), places=None):
    if value is None or value == '':
        return default
    if isinstance(value, bool):
        return default
    if isinstance(value, (int, float, Decimal)):
        try:
            d = Decimal(str(value))
        except InvalidOperation:
            return default
    else:
        s = clean(value).replace('\u00a0', '').replace(' ', '').replace(',', '.')
        s = s.replace('%', '')
        try:
            d = Decimal(s)
        except InvalidOperation:
            return default
    if places is not None:
        d = d.quantize(Decimal(1).scaleb(-places))
    return d


def to_pct(value):
    """' 100%' -> 100 ; 1 -> 100 ; 0.75 -> 75 ; '75%' -> 75 ; None -> None"""
    if value is None or clean(value) == '':
        return None
    raw = clean(value)
    d = to_decimal(value, default=None)
    if d is None:
        return None
    if '%' not in raw and d <= 1:
        d = d * 100
    return d.quantize(Decimal('0.01'))


def to_date(value):
    if value is None or value == '':
        return None
    if isinstance(value, _dt.datetime):
        return value.date()
    if isinstance(value, _dt.date):
        return value
    s = clean(value)
    for fmt in ('%d/%m/%Y', '%Y-%m-%d', '%d-%m-%Y', '%d/%m/%y'):
        try:
            return _dt.datetime.strptime(s[:10], fmt).date()
        except ValueError:
            continue
    return None


# =============================================================================
# Import Excel
# =============================================================================
LINE_ALIASES = {
    'cod_art': {'article', 'codart', 'codarticle'},
    'lib_art': {'libelle', 'libart', 'designation'},
    'classe_cout': {'cls', 'ccout', 'classcout', 'classecout', 'classe'},
    'service': {'service', 'sg'},
    'emplacement': {'empl', 'emplacement'},
    'pct_valeur': {'pctvaleur', 'pctval'},
    'unite': {'unite', 'un', 'um'},
    'qte': {'qte', 'qtesurstk', 'quantite'},
    'pump': {'pump', 'pu'},
    'date_dernier_mvt': {'datederniermvt', 'dernmv', 'derniermv', 'datedernmvt'},
    'avis': {'avistechnique', 'avis'},
    'origine': {'origine'},
    'emballage': {'emballage'},
    'type_colis': {'typecolis'},
    'regroupement': {'nregroup', 'nregroupement', 'regroupement', 'regroup'},
    'lot': {'lot'},
    'verif': {'verif'},
    'obs': {'obs', 'observation'},
    'annee': {'annee'},
    'nature_stock': {'natstk', 'natart', 'naturestock', 'natstock'},
}


def _find_header(ws, accept, max_scan=15):
    """Première ligne (dans les max_scan premières) contenant un des mots-clés `accept` -> (n°, [clés])."""
    for idx, row in enumerate(ws.iter_rows(min_row=1, max_row=max_scan, values_only=True), start=1):
        keys = [_key(c) for c in row]
        if accept & set(keys):
            return idx, keys
    return None, None


def _map_line_columns(keys):
    """Retourne {champ: index}. Gère les colonnes ambiguës (« nature » ×2, « valeur »)."""
    cols = {}
    for field, aliases in LINE_ALIASES.items():
        for i, k in enumerate(keys):
            if k in aliases and field not in cols:
                cols[field] = i
    emb = cols.get('emballage', len(keys))
    pump = cols.get('pump', len(keys))
    # « nature » : avant la colonne Emballage = nature du stock ; après = nature du regroupement
    natures = [i for i, k in enumerate(keys) if k == 'nature']
    for i in natures:
        if i < emb and 'nature_stock' not in cols:
            cols['nature_stock'] = i
        elif i > emb and 'nature_regroupement' not in cols:
            cols['nature_regroupement'] = i
    # « valeur » : avant PUMP = pourcentage (déclassé 2016) ; après PUMP = valeur totale
    for i, k in enumerate(keys):
        if k == 'valeur':
            if i < pump and 'pct_valeur' not in cols:
                cols['pct_valeur'] = i
            elif i > pump and 'valeur' not in cols:
                cols['valeur'] = i
    return cols


def _guess_origine_text(text):
    t = _ascii(text).lower()
    if 'etrang' in t:
        return ORIGINE_ETRANGERE
    if 'local' in t:
        return ORIGINE_LOCALE
    return ''


def _origine_from_code(code):
    c = (code or '').strip().upper()
    if c.endswith('E') and len(c) >= 4:
        return ORIGINE_ETRANGERE
    if c.endswith('L') and len(c) >= 4:
        return ORIGINE_LOCALE
    return ORIGINE_INCONNUE


class _ColisCache:
    """Création / mise à jour des emballages & regroupements d'une campagne."""

    def __init__(self, campagne):
        self.campagne = campagne
        self.by_code = {c.code: c for c in Colis.objects.filter(campagne=campagne)}
        self.dirty = set()
        self.created = 0

    def ensure(self, code, type_colis='', lieu='', lot='', origine='', parent=None):
        code = clean_code(code)
        if not code:
            return None
        obj = self.by_code.get(code)
        if obj is None:
            obj = Colis(campagne=self.campagne, code=code, origine=origine or _origine_from_code(code))
            obj.save()
            self.by_code[code] = obj
            self.created += 1
        changed = False
        for field, value in (('type_colis', norm_type(type_colis)), ('lieu', clean(lieu, 80)),
                             ('lot', clean(lot, 80))):
            if value and getattr(obj, field) != value:
                setattr(obj, field, value)
                changed = True
        if origine and obj.origine == ORIGINE_INCONNUE:
            obj.origine = origine
            changed = True
        if parent is not None and parent.pk != obj.pk and obj.parent_id != parent.pk:
            # éviter les cycles : le parent ne doit pas descendre de l'objet
            p, ok = parent, True
            for _ in range(10):
                if p is None:
                    break
                if p.pk == obj.pk:
                    ok = False
                    break
                p = p.parent
            if ok:
                obj.parent = parent
                changed = True
        if changed:
            obj.save()
        return obj


def parse_year_from_name(name):
    m = re.search(r'(19|20)\d{2}', name or '')
    return int(m.group(0)) if m else None


def import_workbook(source, filename=None, annee=None, origine=None, default_decision=DEC_DECLASSE,
                    replace=True, user=None, log=None):
    """
    Importe un classeur Excel de résultats d'assainissement.

    source           chemin ou objet fichier (xlsx)
    annee            année de la campagne (sinon : nom du fichier, sinon colonne « annee »)
    origine          'LOCALE' / 'ETRANGERE' pour forcer l'origine (sinon : colonne, feuille ou nom du fichier)
    replace          True : supprime d'abord les lignes déjà importées depuis le même fichier (ré-import sûr)
    Retourne un dict récapitulatif.
    """
    import openpyxl

    filename = os.path.basename(filename or (source if isinstance(source, str) else getattr(source, 'name', 'import.xlsx')))
    say = log or (lambda m: None)
    wb = openpyxl.load_workbook(source, data_only=True)
    file_origine = origine or _guess_origine_text(filename)
    annee = annee or parse_year_from_name(filename)

    # --- 1) repérer les feuilles ------------------------------------------------
    line_sheets, regroup_sheets = [], []
    for ws in wb.worksheets:
        if ws.max_row < 2:
            continue
        h_idx, keys = _find_header(ws, {'article', 'codart', 'codarticle'})
        if h_idx:
            line_sheets.append((ws, h_idx, keys))
            continue
        if 'regroup' in _key(ws.title):
            h_idx, keys = _find_header(ws, {'emballage'})
            if h_idx:
                regroup_sheets.append((ws, h_idx, keys))
    if not line_sheets:
        raise ValueError("Aucune feuille d'articles reconnue dans %s (colonne « Article » / « COD_ART » attendue)." % filename)

    # --- 2) lire les lignes -----------------------------------------------------
    parsed = []          # (dict champs)
    for ws, h_idx, keys in line_sheets:
        cols = _map_line_columns(keys)
        sheet_origine = origine or _guess_origine_text(ws.title) or file_origine
        n_sheet = 0
        for r_no, row in enumerate(ws.iter_rows(min_row=h_idx + 1, values_only=True), start=h_idx + 1):
            def cell(field):
                i = cols.get(field)
                return row[i] if i is not None and i < len(row) else None
            cod = clean(cell('cod_art'), 50)
            if not cod:
                continue
            row_annee = None
            if cell('annee') not in (None, ''):
                try:
                    row_annee = int(float(cell('annee')))
                except (TypeError, ValueError):
                    row_annee = None
            qte = to_decimal(cell('qte'), places=3)
            pump = to_decimal(cell('pump'), places=5)
            valeur = to_decimal(cell('valeur'), default=None, places=4)
            if valeur is None:
                valeur = (qte * pump).quantize(Decimal('0.0001'))
            avis = clean(cell('avis'), 5).upper()
            if avis.startswith('D'):
                decision = DEC_DECLASSE
            elif avis.startswith('C'):
                decision = DEC_CONSERVE
            else:
                decision = default_decision
            emb = clean_code(cell('emballage'))
            reg = clean_code(cell('regroupement'))
            ligne_origine = (norm_origine(cell('origine')) or sheet_origine
                             or _origine_from_code(emb) or ORIGINE_INCONNUE)
            obs = clean(cell('obs'), 255)
            parsed.append(dict(
                annee=row_annee, cod_art=cod, lib_art=clean(cell('lib_art'), 255), origine=ligne_origine,
                classe_cout=norm_classe(cell('classe_cout')), service=clean(cell('service'), 40),
                emplacement=clean(cell('emplacement'), 30), nature_stock=norm_nature_stock(cell('nature_stock')),
                pct_valeur=to_pct(cell('pct_valeur')), unite=clean(cell('unite'), 10), qte=qte, pump=pump,
                valeur=valeur, date_dernier_mvt=to_date(cell('date_dernier_mvt')), avis_technique=avis,
                decision=decision, emballage_code=emb, type_colis=norm_type(cell('type_colis')),
                regroupement_code=reg, nature_regroupement=norm_type(cell('nature_regroupement')),
                lot=norm_lot(cell('lot')), verif=clean(cell('verif'), 20), observation=obs,
                source_fichier=filename[:150], ligne_source=r_no))
            n_sheet += 1
        say("   feuille « %s » : %d lignes d'articles" % (ws.title, n_sheet))

    if not annee:
        years = {p['annee'] for p in parsed if p['annee']}
        if len(years) == 1:
            annee = years.pop()
    if not annee:
        raise ValueError("Année de la campagne introuvable : précisez-la (--annee / champ Année).")
    annee = int(annee)

    with transaction.atomic():
        campagne, created = Campagne.objects.get_or_create(
            annee=annee, defaults={'libelle': "Campagne d'assainissement %s" % annee,
                                   'statut': 'CLOTUREE', 'created_by': user if getattr(user, 'pk', None) else None})
        if replace:
            deleted = Ligne.objects.filter(campagne=campagne, source_fichier=filename[:150]).delete()[0]
            if deleted:
                say("   %d lignes précédentes de ce fichier supprimées (ré-import)" % deleted)

        objs = []
        for p in parsed:
            p = dict(p)
            p.pop('annee', None)
            p.update(key_codes(p['nature_stock'], p['pct_valeur']))      # [ASSAIN-V2] clé ERP
            objs.append(Ligne(campagne=campagne, **p))
        Ligne.objects.bulk_create(objs, batch_size=500)

        # --- 3) emballages / regroupements -------------------------------------
        cache = _ColisCache(campagne)
        seen = set()
        for p in parsed:
            key = (p['emballage_code'], p['type_colis'], p['regroupement_code'], p['nature_regroupement'], p['origine'])
            if key in seen:
                continue
            seen.add(key)
            reg = None
            if p['regroupement_code']:
                reg = cache.ensure(p['regroupement_code'], p['nature_regroupement'], origine=p['origine'], lot=p['lot'])
            if p['emballage_code']:
                cache.ensure(p['emballage_code'], p['type_colis'], origine=p['origine'], lot=p['lot'],
                             parent=reg if p['regroupement_code'] != p['emballage_code'] else None)
        for ws, h_idx, keys in regroup_sheets:
            n = _read_regroup_sheet(ws, h_idx, keys, cache, origine or _guess_origine_text(ws.title) or file_origine)
            say("   feuille « %s » : %d emballages / regroupements" % (ws.title, n))

        # --- 4) rattacher les lignes à leur emballage --------------------------
        for code, colis in cache.by_code.items():
            Ligne.objects.filter(campagne=campagne, source_fichier=filename[:150],
                                 emballage_code=code).update(colis=colis)
        for code, colis in cache.by_code.items():
            Ligne.objects.filter(campagne=campagne, source_fichier=filename[:150], emballage_code='',
                                 regroupement_code=code).update(colis=colis)

        ImportLog.objects.create(campagne=campagne, fichier=filename[:200], nb_lignes=len(objs), nb_colis=cache.created,
                                 statut='OK', created_by=user if getattr(user, 'pk', None) else None,
                                 message="feuilles: %s" % ', '.join(ws.title for ws, _, _ in line_sheets))

    return {'annee': annee, 'campagne_creee': created, 'fichier': filename, 'lignes': len(objs),
            'colis_crees': cache.created, 'feuilles_articles': [ws.title for ws, _, _ in line_sheets],
            'feuilles_regroupement': [ws.title for ws, _, _ in regroup_sheets]}


def _read_regroup_sheet(ws, h_idx, keys, cache, sheet_origine):
    """
    Deux dispositions rencontrées :
      A) N° | Regroupement | Nature regroup. | lieu | Emballage | nature Emballage | <lots…>
      B) N° | emballage | nature | lieu | Regroup. | nature | lieu | <lots…> | Obs
    Colonne « lot » = en-tête de la colonne marquée « X ».
    """
    i_emb = next((i for i, k in enumerate(keys) if k == 'emballage'), None)
    i_reg = next((i for i, k in enumerate(keys) if k.startswith('regroup')), None)
    if i_emb is None:
        return 0
    layout_a = i_reg is not None and i_reg < i_emb
    header_raw = [c for c in next(ws.iter_rows(min_row=h_idx, max_row=h_idx, values_only=True))]
    if layout_a:
        first_lot = i_emb + 2
        emb_nat, emb_lieu = i_emb + 1, None
        reg_nat, reg_lieu = i_reg + 1, i_reg + 2
    else:
        emb_nat, emb_lieu = i_emb + 1, i_emb + 2
        if i_reg is None:
            reg_nat = reg_lieu = None
            first_lot = i_emb + 3
        else:
            reg_nat, reg_lieu = i_reg + 1, i_reg + 2
            first_lot = i_reg + 3
    lot_cols = [i for i in range(first_lot, len(keys)) if keys[i] and keys[i] not in ('obs', 'observation')]

    def val(row, i):
        return row[i] if (i is not None and i < len(row)) else None

    n = 0
    last = {'code': '', 'nat': '', 'lieu': ''}
    for row in ws.iter_rows(min_row=h_idx + 1, values_only=True):
        emb_code = clean_code(val(row, i_emb))
        if not emb_code:
            continue
        reg_code = clean_code(val(row, i_reg)) if i_reg is not None else ''
        reg_nature = clean(val(row, reg_nat)) if reg_nat is not None else ''
        reg_lieu_v = clean(val(row, reg_lieu)) if reg_lieu is not None else ''
        if reg_code:
            last = {'code': reg_code, 'nat': reg_nature, 'lieu': reg_lieu_v}
        elif i_reg is not None:                      # ligne de continuation -> même regroupement
            reg_code = last['code']
            reg_nature = last['nat']
            reg_lieu_v = reg_lieu_v or last['lieu']
        lot = ''
        for i in lot_cols:
            if clean(val(row, i)).upper() == 'X':
                lot = norm_lot(header_raw[i])
                break
        reg = None
        if reg_code:
            reg = cache.ensure(reg_code, reg_nature, reg_lieu_v, lot, sheet_origine)
        emb_type = clean(val(row, emb_nat))
        emb_lieu_v = clean(val(row, emb_lieu)) if emb_lieu is not None else ''
        if reg_code == emb_code:
            cache.ensure(emb_code, reg_nature or emb_type, reg_lieu_v or emb_lieu_v, lot, sheet_origine)
        else:
            cache.ensure(emb_code, emb_type, emb_lieu_v, lot, sheet_origine, parent=reg)
        n += 1
    return n


# =============================================================================
# Préparation de la liste depuis l'ERP (SQL Server – lecture seule)
# =============================================================================
DEFAULT_CRITERES = {
    'annees_sans_mvt': 5,       # aucun mouvement depuis N années
    'qte_min': 0,               # QTE_SURSTK > qte_min
    'classes': '',              # préfixes de classe coût séparés par des virgules (vide = toutes)
    'nat_stock': '',            # code nature de stock (1 = Exploitation …) ; vide = toutes
    'exclure_029': True,        # ne pas reprendre les articles déjà en classe 029 (déclassés)
    'origine': ORIGINE_INCONNUE,
    'limit': 5000,
}


def _crit(c):
    out = dict(DEFAULT_CRITERES)
    out.update({k: v for k, v in (c or {}).items() if k in DEFAULT_CRITERES and v is not None})
    try:
        out['annees_sans_mvt'] = max(0, int(float(out['annees_sans_mvt'])))
    except (TypeError, ValueError):
        out['annees_sans_mvt'] = 5
    try:
        out['qte_min'] = float(out['qte_min'] or 0)
    except (TypeError, ValueError):
        out['qte_min'] = 0.0
    try:
        out['limit'] = min(20000, max(1, int(out['limit'])))
    except (TypeError, ValueError):
        out['limit'] = 5000
    out['exclure_029'] = str(out['exclure_029']).lower() not in ('0', 'false', 'non', 'no', '')
    if out['origine'] not in (ORIGINE_LOCALE, ORIGINE_ETRANGERE, ORIGINE_INCONNUE):
        out['origine'] = ORIGINE_INCONNUE
    return out


def _fetch_candidates(c):
    cutoff = _dt.date.today().replace(year=_dt.date.today().year - c['annees_sans_mvt']) \
        if c['annees_sans_mvt'] else _dt.date.today()
    where = ["s.QTE_SURSTK > %s", "(a.DERNIER_MV IS NULL OR a.DERNIER_MV <= %s)"]
    params = [c['qte_min'], cutoff]
    if c['exclure_029']:
        where.append("(a.CLASS_COUT IS NULL OR a.CLASS_COUT NOT LIKE %s)")
        params.append('029%')
    prefixes = [p.strip() for p in re.split(r'[,\s;]+', str(c['classes'] or '')) if p.strip()]
    if prefixes:
        where.append('(' + ' OR '.join(['a.CLASS_COUT LIKE %s'] * len(prefixes)) + ')')
        params.extend(norm_classe_prefix(re.sub(r'[%_\[\]]', '', p)) + '%' for p in prefixes)   # [ASSAIN-V2] 231 -> 0231
    if str(c['nat_stock']).strip():
        where.append("s.NAT_STOCK = %s")
        params.append(str(c['nat_stock']).strip())
    sql = """
        SELECT TOP (%d)
            a.COD_ART, a.LIB_ART, a.CLASS_COUT, a.EMPL, a.DERNIER_MV, u.LIB_UM,
            s.PUMP, s.QTE_SURSTK, s.VAL_ART, s.NAT_STOCK
        FROM ARTICLE a
        INNER JOIN STOCK s ON a.COD_ART = s.COD_ART
        LEFT JOIN T_UNITES u ON a.UNITE_MES = u.UNITE_MES
        WHERE %s
        ORDER BY a.DERNIER_MV ASC, a.COD_ART
    """ % (c['limit'], ' AND '.join(where))
    with connections['sql_server'].cursor() as cur:
        cur.execute(sql, params)
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, r)) for r in cur.fetchall()]


def _nature_labels():
    try:
        from core.models import NatureStock
        return {str(n.code_nature): n.libelle_nature for n in NatureStock.objects.all()}
    except Exception:           # pragma: no cover
        return {}


def prepare_liste(campagne, criteres, dry_run=True, user=None, fetcher=None):
    """
    Prépare la liste des articles candidats à l'assainissement.
    dry_run=True : aperçu (rien n'est écrit) ; False : crée les lignes « À examiner ».
    `fetcher` permet de substituer la lecture ERP (tests).
    """
    c = _crit(criteres)
    rows = (fetcher or _fetch_candidates)(c)
    labels = _nature_labels()

    # [ASSAIN-V2] identité d'un article = (code article, NAT_STOCK, VAL_ART)
    deja = {make_key(*k) for k in Ligne.objects.filter(decision=DEC_DECLASSE).exclude(campagne=campagne)
            .values_list('cod_art', 'nat_stock_code', 'val_art_code').distinct()}
    existing = {make_key(*k) for k in Ligne.objects.filter(campagne=campagne)
                .values_list('cod_art', 'nat_stock_code', 'val_art_code')}

    items, total_val, n_deja, n_exist = [], Decimal('0'), 0, 0
    by_class = {}
    for r in rows:
        qte = to_decimal(r.get('QTE_SURSTK'), places=3)
        pump = (to_decimal(r.get('PUMP')) / Decimal(1000)).quantize(Decimal('0.00001'))
        valeur = (qte * pump).quantize(Decimal('0.0001'))
        nat = norm_nature_stock(labels.get(str(r.get('NAT_STOCK')), r.get('NAT_STOCK')))
        cod = clean(r.get('COD_ART'), 50)
        empl = clean(r.get('EMPL'), 30)
        natc, valc = clean(r.get('NAT_STOCK'), 5), clean(r.get('VAL_ART'), 2)     # [ASSAIN-V2]
        item = dict(
            cod_art=cod, lib_art=clean(r.get('LIB_ART'), 255), classe_cout=clean(r.get('CLASS_COUT'), 10),
            emplacement=empl, nature_stock=nat, nat_stock_code=natc, val_art_code=valc, pct_valeur=VAL_ART_PCT.get(str(r.get('VAL_ART')).strip()),
            unite=clean(r.get('LIB_UM'), 10), qte=qte, pump=pump, valeur=valeur,
            date_dernier_mvt=to_date(r.get('DERNIER_MV')))
        is_exist = make_key(cod, natc, valc) in existing
        is_deja = make_key(cod, natc, valc) in deja
        n_exist += is_exist
        n_deja += is_deja
        total_val += valeur
        k = (item['classe_cout'] or '—')[:3]
        by_class[k] = by_class.get(k, 0) + 1
        item['_exist'] = is_exist
        item['_deja'] = is_deja
        items.append(item)

    result = {
        'criteres': c, 'total': len(items), 'valeur_totale': float(total_val),
        'deja_declasses': n_deja, 'deja_dans_campagne': n_exist,
        'par_classe': sorted(by_class.items(), key=lambda kv: -kv[1])[:12],
        'limite_atteinte': len(items) >= c['limit'],
        'apercu': [{
            'cod_art': i['cod_art'], 'lib_art': i['lib_art'], 'classe_cout': i['classe_cout'],
            'emplacement': i['emplacement'], 'nature_stock': i['nature_stock'],
            'pct_valeur': float(i['pct_valeur']) if i['pct_valeur'] is not None else None, 'qte': float(i['qte']), 'valeur': float(i['valeur']),
            'date_dernier_mvt': i['date_dernier_mvt'].isoformat() if i['date_dernier_mvt'] else None,
            'deja_declasse': i['_deja'], 'deja_dans_campagne': i['_exist']} for i in items[:25]],
    }
    if dry_run:
        result['cree'] = 0
        return result

    src = 'ERP-%s' % _dt.date.today().strftime('%Y%m%d')
    new = []
    for i in items:
        if i['_exist']:
            continue
        data = {k: v for k, v in i.items() if not k.startswith('_')}
        new.append(Ligne(campagne=campagne, origine=c['origine'], decision=DEC_A_EXAMINER,
                         source_fichier=src, **data))
    with transaction.atomic():
        Ligne.objects.bulk_create(new, batch_size=500)
        campagne.criteres = json.dumps(c, ensure_ascii=False)
        if campagne.statut == ST_BROUILLON:
            campagne.statut = ST_LISTE
        if not campagne.date_debut:
            campagne.date_debut = _dt.date.today()
        campagne.save()
        ImportLog.objects.create(campagne=campagne, fichier=src, nb_lignes=len(new), statut='OK',
                                 message='Préparation ERP : %s' % json.dumps(c, ensure_ascii=False),
                                 created_by=user if getattr(user, 'pk', None) else None)
    result['cree'] = len(new)
    return result


# =============================================================================
# Statistiques
# =============================================================================
def _f(v):
    return float(v) if v is not None else 0.0


def campagne_stats(campagne):
    qs = Ligne.objects.filter(campagne=campagne)
    tot = qs.aggregate(n=Count('id'), v=Sum('valeur'))

    def group(field):
        return [{'cle': r[field] or '—', 'n': r['n'], 'valeur': _f(r['v'])}
                for r in qs.values(field).annotate(n=Count('id'), v=Sum('valeur')).order_by('-n')]

    by_cls = {}
    for r in qs.values('classe_cout').annotate(n=Count('id'), v=Sum('valeur')):
        k = (r['classe_cout'] or '—')[:3]
        d = by_cls.setdefault(k, {'cle': k, 'n': 0, 'valeur': 0.0})
        d['n'] += r['n']
        d['valeur'] += _f(r['v'])
    return {
        'annee': campagne.annee, 'statut': campagne.statut, 'total': tot['n'], 'valeur': _f(tot['v']),
        'par_decision': group('decision'), 'par_origine': group('origine'), 'par_service': group('service')[:12],
        'par_classe': sorted(by_cls.values(), key=lambda d: -d['n'])[:12],
        'par_lot': group('lot')[:12],
        'nb_colis': Colis.objects.filter(campagne=campagne).count(),
        'nb_emballages': qs.exclude(emballage_code='').values('emballage_code').distinct().count(),
    }


def campagnes_resume():
    out = []
    for c in Campagne.objects.all():
        qs = Ligne.objects.filter(campagne=c)
        d = qs.filter(decision=DEC_DECLASSE)
        agg_d = d.aggregate(n=Count('id'), v=Sum('valeur'))
        out.append({
            'annee': c.annee, 'libelle': c.libelle, 'statut': c.statut, 'statut_label': c.get_statut_display(),
            'date_debut': c.date_debut.isoformat() if c.date_debut else None,
            'date_cloture': c.date_cloture.isoformat() if c.date_cloture else None,
            'nb_lignes': qs.count(),
            'nb_a_examiner': qs.filter(decision=DEC_A_EXAMINER).count(),
            'nb_declasses': agg_d['n'], 'valeur_declassee': _f(agg_d['v']),
            'nb_locale': d.filter(origine=ORIGINE_LOCALE).count(),
            'nb_etrangere': d.filter(origine=ORIGINE_ETRANGERE).count(),
            'nb_conserves': qs.filter(decision=DEC_CONSERVE).count(),
        })
    return out


# =============================================================================
# Intégration /articles/   [ASSAIN-V2]  (clé = code article + nature du stock + % valeur)
# =============================================================================
def declasse_codes():
    """{cod_art: dernière année de déclassement} (conservé pour compatibilité)."""
    return {r['cod_art']: r['m'] for r in Ligne.objects.filter(decision=DEC_DECLASSE)
            .values('cod_art').annotate(m=Max('campagne__annee'))}


def declasse_keys():
    """{'COD|NAT|VAL': dernière année de déclassement} – pour barrer les lignes de /articles/."""
    out = {}
    for cod, nat, val, y in (Ligne.objects.filter(decision=DEC_DECLASSE)
                             .values_list('cod_art', 'nat_stock_code', 'val_art_code', 'campagne__annee')):
        k = '|'.join(make_key(cod, nat, val))
        if y > out.get(k, 0):
            out[k] = y
    return out


def _chain(colis):
    """Emballage -> regroupement(s) -> lieu : liste de dicts du plus interne au plus externe."""
    out, seen = [], set()
    while colis is not None and colis.pk not in seen and len(out) < 6:
        seen.add(colis.pk)
        out.append({'code': colis.code, 'type': colis.type_colis, 'lieu': colis.lieu, 'lot': colis.lot})
        colis = colis.parent
    return out


def article_history(cod_art, nat=None, val=None):
    """
    Historique d'assainissement d'un article (toutes campagnes), du plus récent au plus ancien.
    `nat` / `val` (NAT_STOCK / VAL_ART de la ligne choisie) : les lignes de la MÊME clé sont marquées
    `meme_cle` ; les autres lignes du même code article restent disponibles (autre nature / valorisation).
    """
    nat, val = (nat or '').strip(), (val or '').strip()
    qs = (Ligne.objects.filter(cod_art=cod_art).select_related('campagne', 'colis', 'colis__parent',
                                                               'colis__parent__parent')
          .order_by('-campagne__annee', 'id'))
    camp_info = {}

    def info(c):
        if c.id not in camp_info:
            agg = Ligne.objects.filter(campagne=c).aggregate(n=Count('id'), v=Sum('valeur'))
            camp_info[c.id] = {
                'annee': c.annee, 'libelle': c.libelle, 'statut': c.statut, 'statut_label': c.get_statut_display(),
                'date_debut': c.date_debut.isoformat() if c.date_debut else None,
                'date_cloture': c.date_cloture.isoformat() if c.date_cloture else None,
                'date_effet': c.date_effet_effective.isoformat(), 'date_effet_defaut': c.date_effet is None,
                'nb_lignes': agg['n'], 'valeur_totale': _f(agg['v']),
            }
        return camp_info[c.id]

    rows, effets = [], []
    for l in qs:
        meme = ((not nat or l.nat_stock_code in ('', nat)) and (not val or l.val_art_code in ('', val)))
        r = {
            'annee': l.campagne.annee, 'campagne_statut': l.campagne.statut, 'campagne': info(l.campagne),
            'meme_cle': meme,
            'decision': l.decision, 'decision_label': l.get_decision_display(),
            'avis_technique': l.avis_technique, 'origine': l.origine, 'origine_label': l.get_origine_display(),
            'classe_cout': l.classe_cout, 'service': l.service, 'emplacement': l.emplacement,
            'nature_stock': l.nature_stock, 'nat_stock_code': l.nat_stock_code, 'val_art_code': l.val_art_code,
            'pct_valeur': _f(l.pct_valeur) if l.pct_valeur is not None else None,
            'unite': l.unite, 'qte': _f(l.qte), 'pump': _f(l.pump), 'valeur': _f(l.valeur),
            'date_dernier_mvt': l.date_dernier_mvt.isoformat() if l.date_dernier_mvt else None,
            'emballage': l.emballage_code, 'type_colis': l.type_colis, 'regroupement': l.regroupement_code,
            'nature_regroupement': l.nature_regroupement, 'lot': l.lot, 'verif': l.verif,
            'observation': l.observation, 'source': l.source_fichier, 'ligne_source': l.ligne_source,
            'localisation': _chain(l.colis) if l.colis_id else [],
        }
        rows.append(r)
        if meme and l.decision == DEC_DECLASSE:
            effets.append(l.campagne.date_effet_effective)
    declasse = [r for r in rows if r['decision'] == DEC_DECLASSE and r['meme_cle']]
    depuis = (min(effets) + _dt.timedelta(days=1)).isoformat() if effets else None
    return {
        'cod_art': cod_art, 'cle': {'nat': nat, 'val': val},
        'nb_campagnes': len({r['annee'] for r in rows if r['meme_cle']}),
        'declasse': bool(declasse),
        'premiere_annee': min((r['annee'] for r in declasse), default=None),
        'derniere_annee': max((r['annee'] for r in declasse), default=None),
        'mouvements_depuis': depuis,
        'historique': rows,
    }
