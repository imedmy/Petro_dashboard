# -*- coding: utf-8 -*-
# apps/articles/declasse_stats.py   [ASSAIN-V2]
"""
/articles/statistiques/ : filtre « Classe de coût » = 0290 … 0299 (articles déclassés).

Ces classes ne sont PAS la classe portée par les lignes de mouvements (un article déclassé garde ses
anciens mouvements dans son ancienne classe). Pour retrouver les mouvements d'un article déclassé :

   * on prend les articles qui appartiennent AUJOURD'HUI à cette classe (ARTICLE.CLASS_COUT) ;
   * on retient leurs mouvements (par code article) UNIQUEMENT s'ils sont postérieurs à la date de la
     campagne où l'article a été déclassé (assain_campagne.date_effet, 31/12/<année> par défaut) ;
     les mouvements antérieurs concernent la vie de l'article avant son déclassement.
"""
import logging
import re

from django.core.cache import cache
from django.db import connections

logger = logging.getLogger(__name__)

DB_ALIAS = 'sql_server'
_CODE_RE = re.compile(r"^[A-Za-z0-9._\-]{1,20}$")
_CHUNK = 400


def is_declasse_class(code):
    return bool(re.match(r'^029\d$', str(code or '').strip()))


def articles_of_class(classe):
    """Codes articles dont la classe de coût ACTUELLE est `classe` (cache 5 min)."""
    key = 'sg:declasse:arts:%s' % classe
    hit = cache.get(key)
    if hit is not None:
        return hit
    with connections[DB_ALIAS].cursor() as c:
        c.execute("SELECT COD_ART FROM ARTICLE WHERE CLASS_COUT = %s", [classe])
        codes = sorted({str(r[0]).strip() for r in c.fetchall() if r[0] is not None})
    cache.set(key, codes, 300)
    return codes


def _groups(classe):
    """{date_ou_None: [codes]} : codes de la classe regroupés par date de campagne."""
    from apps.assainissement.declasse_tools import campaign_cutoffs
    cut, fallback = campaign_cutoffs()
    groups = {}
    for code in articles_of_class(classe):
        if not _CODE_RE.match(code):
            continue
        groups.setdefault(cut.get(code.upper()) or fallback, []).append(code)
    return groups


def _in_list(alias, codes):
    parts = []
    for i in range(0, len(codes), _CHUNK):
        lit = ",".join("'%s'" % c.replace("'", "''") for c in codes[i:i + _CHUNK])
        parts.append("%s.cod_art IN (%s)" % (alias, lit))
    return "(" + " OR ".join(parts) + ")"


def class_condition(alias, classe):
    """
    Condition SQL (Etat_b1..b4) pour le filtre « classe de coût » 029x.
    Retourne (sql, params) ou None si la classe n'est pas une classe de déclassement.
    """
    classe = str(classe or '').strip()
    if not is_declasse_class(classe):
        return None
    try:
        groups = _groups(classe)
    except Exception as e:                      # ERP / cache indisponible -> filtre classique
        logger.warning("stats déclassés: %s", e)
        return None
    if not groups:
        return "%s.class_cout = %%s" % alias, [classe]

    excl, excl_p, incl, incl_p = [], [], [], []
    for d, codes in sorted(groups.items(), key=lambda kv: (kv[0] is None, kv[0])):
        lst = _in_list(alias, codes)
        if d is None:                               # aucune campagne connue : aucune borne de date
            incl.append(lst)
            continue
        excl.append("NOT (%s AND %s.date_b <= %%s)" % (lst, alias))
        excl_p.append(d)
        incl.append("(%s AND %s.date_b > %%s)" % (lst, alias))
        incl_p.append(d)
    # (lignes portant déjà la classe 029x, sauf celles d'un article antérieures à sa campagne)
    #   OU (mouvements des articles actuellement en classe 029x postérieurs à leur campagne)
    sql = "((%s.class_cout = %%s%s) OR %s)" % (alias, "".join(" AND " + e for e in excl), " OR ".join(incl))
    return sql, [classe] + excl_p + incl_p


def info(classe):
    """Résumé affiché dans la page (bandeau d'information)."""
    classe = str(classe or '').strip()
    if not is_declasse_class(classe):
        return None
    try:
        groups = _groups(classe)
    except Exception as e:
        return {'classe': classe, 'error': str(e)[:200]}
    return {
        'classe': classe,
        'nb_articles': sum(len(v) for v in groups.values()),
        'dates': [{'date': d.isoformat() if d else None, 'n': len(v)}
                  for d, v in sorted(groups.items(), key=lambda kv: (kv[0] is None, kv[0]))],
    }
