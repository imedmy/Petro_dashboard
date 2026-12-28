# -*- coding: utf-8 -*-
# apps/assainissement/declasse_tools.py   [ASSAIN-V2]
"""
Outils communs « assainissement » :

  * CLÉ D'UN ARTICLE  =  code article + nature du stock + pourcentage de valeur (VAL_ART)
        -> make_key(), key_codes(), nature_code(), val_code()
  * normalisation de la classe de coût : toujours 4 chiffres comme dans l'ERP  ('231' -> '0231')
  * date d'effet des campagnes (pour retrouver les mouvements des articles 029x postérieurs à la campagne)
        -> campaign_cutoffs()
"""
import datetime as _dt
import re
import unicodedata

# --- nature du stock : libellé (table nature_stock) <-> code ERP (STOCK.NAT_STOCK) --------------
NATURE_CODE = {
    'EXPLOITATION': '1', 'SECURITE': '3', 'RESERVATION - E': '4', 'RESERVATION - F': '5', 'DECLASSE': '7',
}
CODE_NATURE = {v: k for k, v in NATURE_CODE.items()}

# --- pourcentage de valeur : % <-> code ERP (STOCK.VAL_ART) --------------------------------------
PCT_TO_VAL = {100: '1', 75: '2', 25: '3', 0: '4'}
VAL_TO_PCT = {'1': 100, '2': 75, '3': 25, '4': 0}

DECLASSE_CLASS_RE = re.compile(r'^029\d$')
CUTOFF_CACHE_KEY = 'assain:cutoffs:v2'


def _ascii(value):
    s = unicodedata.normalize('NFKD', str(value if value is not None else ''))
    return ''.join(ch for ch in s if not unicodedata.combining(ch))


def _txt(value):
    if value is None:
        return ''
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return re.sub(r'\s+', ' ', str(value)).strip()


def is_declasse_class(code):
    """Classe de coût 0290 … 0299 (articles déclassés)."""
    return bool(DECLASSE_CLASS_RE.match(_txt(code)))


def norm_classe(value):
    """Classe de coût sur 4 chiffres, comme dans l'ERP : 231 -> '0231' ; '0293' -> '0293'."""
    s = _txt(value)
    if not s:
        return ''
    if re.fullmatch(r'\d+(\.0+)?', s):
        s = s.split('.')[0]
        if len(s) < 4:
            s = s.zfill(4)
    return s[:10]


def norm_classe_prefix(value):
    """Préfixe de recherche : '231' -> '0231', '25' -> '025', '029' -> '029', '0293' -> '0293'."""
    s = re.sub(r'[^0-9]', '', _txt(value))
    if not s:
        return ''
    if len(s) < 4 and not s.startswith('0'):
        s = '0' + s
    return s[:4]


def norm_nature(value):
    """Libellé normalisé de la nature du stock (EXPL -> EXPLOITATION, DECL -> DECLASSE …)."""
    s = _ascii(_txt(value)).upper()
    if not s:
        return ''
    if s in NATURE_CODE:
        return s
    if s.startswith('EXP'):
        return 'EXPLOITATION'
    if s.startswith('SEC'):
        return 'SECURITE'
    if s.startswith('DECL'):
        return 'DECLASSE'
    m = re.match(r'^RES\w*[\s\-]*([EF])$', s)
    if m:
        return 'RESERVATION - ' + m.group(1)
    return s[:40]


def nature_code(label):
    """Code ERP de la nature de stock ('' si ambigu, ex. « AUTRE » = 2, 6 ou 8)."""
    return NATURE_CODE.get(norm_nature(label), '')


def val_code(pct):
    """Code ERP VAL_ART d'un pourcentage ('' si inconnu)."""
    if pct is None or _txt(pct) == '':
        return ''
    try:
        return PCT_TO_VAL.get(int(round(float(pct))), '')
    except (TypeError, ValueError):
        return ''


def key_codes(nature_label, pct):
    return {'nat_stock_code': nature_code(nature_label), 'val_art_code': val_code(pct)}


def make_key(cod_art, nat_code, val_art_code):
    """Clé d'un article : (CODE ARTICLE, NAT_STOCK, VAL_ART)."""
    return (_txt(cod_art).upper(), _txt(nat_code), _txt(val_art_code))


def key_string(cod_art, nat_code, val_art_code):
    return '|'.join(make_key(cod_art, nat_code, val_art_code))


# --- date d'effet des campagnes ----------------------------------------------------------------
def default_effet(annee):
    return _dt.date(int(annee), 12, 31)


def campaign_cutoffs():
    """
    Retourne (cutoffs, fallback) :
        cutoffs  = {cod_art: date}  date de la PREMIÈRE campagne où l'article a été déclassé
        fallback = date la plus ancienne des campagnes (pour un article 029x absent des campagnes)
    Les mouvements d'un article 029x ne sont retenus que s'ils sont postérieurs à cette date.
    """
    from django.core.cache import cache
    hit = cache.get(CUTOFF_CACHE_KEY)
    if hit is not None:
        return hit
    from .models import Campagne, Ligne, DEC_DECLASSE
    dates = {c.annee: (c.date_effet or default_effet(c.annee)) for c in Campagne.objects.all()}
    cut = {}
    years = set()
    for cod, annee in Ligne.objects.filter(decision=DEC_DECLASSE).values_list('cod_art', 'campagne__annee').distinct():
        years.add(annee)
        d = dates.get(annee)
        cod = _txt(cod).upper()
        if d and (cod not in cut or d < cut[cod]):
            cut[cod] = d
    cand = [dates[y] for y in years if y in dates] or list(dates.values())
    res = (cut, min(cand) if cand else None)
    cache.set(CUTOFF_CACHE_KEY, res, 120)
    return res


def invalidate_cutoffs():
    try:
        from django.core.cache import cache
        cache.delete(CUTOFF_CACHE_KEY)
    except Exception:       # pragma: no cover
        pass
