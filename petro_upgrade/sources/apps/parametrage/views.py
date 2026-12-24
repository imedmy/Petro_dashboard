# apps/parametrage/views.py
# =============================================================================
#  Paramétrage — référentiels ERP (SQL Server, LECTURE SEULE)
#   - Centres de coût, Classes de coût, Fournisseurs
#   - Unités de mesure, Devises, Centres de responsabilité
#  Pour chaque référentiel : liste paginée côté SQL Server + recherche,
#  fiche détail (toutes les colonnes + statistiques d'utilisation), export Excel.
# =============================================================================
import io
import logging
from datetime import date, timedelta

from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.db import connections
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET

logger = logging.getLogger(__name__)
DB = 'sql_server'

REFS = {
    'centres': {
        'title': 'Centres de coût', 'icon': 'bi-diagram-3', 'color': '#0d6efd',
        'table': 'centre', 'code': 'centr_cout', 'label': 'lib_centre', 'usage': 'centre',
        'desc': "Où les articles sont consommés (sorties, consommation, prestations).",
    },
    'classes': {
        'title': 'Classes de coût', 'icon': 'bi-collection', 'color': '#6f42c1',
        'table': 'clascout', 'code': 'class_cout', 'label': 'lib_cl_c', 'usage': 'classe',
        'desc': "Classification comptable des mouvements de stock.",
    },
    'fournisseurs': {
        'title': 'Fournisseurs', 'icon': 'bi-truck', 'color': '#198754',
        'table': 'fourniss', 'code': 'CODE_FOURN', 'label': 'LIB_FOURN', 'usage': 'fournisseur',
        'desc': "Fournisseurs avec leur historique de commandes.",
    },
    'unites': {
        'title': 'Unités de mesure', 'icon': 'bi-rulers', 'color': '#fd7e14',
        'table': 'T_UNITES', 'code': 'UNITE_MES', 'label': 'LIB_UM', 'usage': None,
        'desc': "Unités utilisées pour les articles et les commandes.",
    },
    'devises': {
        'title': 'Devises', 'icon': 'bi-currency-exchange', 'color': '#dc3545',
        'table': 'DEVISE', 'code': 'COD_DEVISE', 'label': 'LIB_DEVISE', 'usage': None,
        'desc': "Devises des bons de commande.",
    },
    'centres-resp': {
        'title': 'Centres de responsabilité', 'icon': 'bi-person-badge', 'color': '#20c997',
        'table': 'CENTRESP', 'code': 'CENTR_RESP', 'label': 'LIB_CENT_R', 'usage': None,
        'desc': "Centres de responsabilité des commandes.",
    },
}


def _ref(ref):
    if ref not in REFS:
        raise Http404("Référentiel inconnu")
    return REFS[ref]


def _clean(v):
    from decimal import Decimal
    from datetime import datetime
    if isinstance(v, Decimal):
        return float(v)
    if isinstance(v, datetime):
        return v.date().isoformat() if (v.hour, v.minute, v.second) == (0, 0, 0) else v.isoformat(sep=' ')
    if isinstance(v, date):
        return v.isoformat()
    if isinstance(v, bytes):
        return v.decode('utf-8', 'ignore')
    if isinstance(v, str):
        return v.strip()
    return v


def _like(text):
    return text.replace('[', '[[]').replace('%', '[%]').replace('_', '[_]')


def _dicts(cursor):
    cols = [c[0] for c in cursor.description]
    return [dict(zip(cols, [_clean(x) for x in r])) for r in cursor.fetchall()]


# -----------------------------------------------------------------------------
#  Pages
# -----------------------------------------------------------------------------
@login_required
def index(request):
    cards = []
    for key, r in REFS.items():
        ck = 'param:count:%s' % key
        cnt = cache.get(ck)
        if cnt is None:
            try:
                with connections[DB].cursor() as c:
                    c.execute("SELECT COUNT(*) FROM %s" % r['table'])
                    cnt = int(c.fetchone()[0])
                cache.set(ck, cnt, 300)
            except Exception as e:
                logger.warning("parametrage count %s: %s", key, e)
                cnt = None
        cards.append({'key': key, 'count': cnt, **r})
    return render(request, 'parametrage/index.html', {'cards': cards})


@login_required
def liste(request, ref):
    r = _ref(ref)
    return render(request, 'parametrage/liste.html', {'ref': ref, 'meta': r, 'refs': REFS})


# -----------------------------------------------------------------------------
#  Statistiques d'utilisation (chargées uniquement pour les lignes de la page)
# -----------------------------------------------------------------------------
def _usage_for_page(r, codes):
    """Retourne {code: {...}} pour les codes affichés."""
    out = {}
    if not codes or not r['usage']:
        return out
    ph = ','.join(['%s'] * len(codes))
    try:
        with connections[DB].cursor() as c:
            if r['usage'] in ('centre', 'classe'):
                col = 'centr_cout' if r['usage'] == 'centre' else 'class_cout'
                since = date.today() - timedelta(days=365)
                c.execute("SELECT %s, COUNT(*), MAX(date_b) FROM Etat_b2 WHERE %s IN (%s) AND date_b >= %%s GROUP BY %s"
                          % (col, col, ph, col), list(codes) + [since])
                for code, n, last in c.fetchall():
                    out[str(code).strip()] = {'nb': int(n or 0), 'last': _clean(last)}
            elif r['usage'] == 'fournisseur':
                c.execute("SELECT CODE_FOURN, COUNT(*), MAX(DAT_COM), SUM(ISNULL(TRY_CAST(TTC AS FLOAT), 0)) "
                          "FROM COMMANDE WHERE CODE_FOURN IN (%s) GROUP BY CODE_FOURN" % ph, list(codes))
                for code, n, last, ttc in c.fetchall():
                    out[str(code).strip()] = {'nb': int(n or 0), 'last': _clean(last), 'ttc': round(float(ttc or 0), 3)}
    except Exception as e:
        logger.warning("parametrage usage %s: %s", r['table'], e)
    return out


def _fetch_list(r, q, sort, direction, offset, limit):
    code, label, table = r['code'], r['label'], r['table']
    where, params = "", []
    if q:
        s = _like(q)
        where = " WHERE (CAST(%s AS VARCHAR(60)) LIKE %%s OR CAST(%s AS VARCHAR(255)) LIKE %%s)" % (code, label)
        params = [s + '%', '%' + s + '%']
    col = {'code': code, 'label': label}.get(sort or 'code', code)
    d = 'DESC' if (direction or '').lower() == 'desc' else 'ASC'
    sql = ("SELECT CAST(%s AS VARCHAR(60)) AS code, CAST(%s AS VARCHAR(255)) AS label, COUNT(*) OVER() AS _total "
           "FROM %s%s ORDER BY CAST(%s AS VARCHAR(255)) %s OFFSET %%s ROWS FETCH NEXT %%s ROWS ONLY"
           % (code, label, table, where, col, d))
    with connections[DB].cursor() as c:
        c.execute(sql, params + [int(offset), int(limit)])
        rows = _dicts(c)
    total = rows[0]['_total'] if rows else 0
    if not rows and offset > 0:
        with connections[DB].cursor() as c:
            c.execute("SELECT COUNT(*) FROM %s%s" % (table, where), params)
            total = c.fetchone()[0]
    for row in rows:
        row.pop('_total', None)
    return rows, int(total or 0)


@login_required
@require_GET
def api_liste(request, ref):
    r = _ref(ref)
    try:
        length = max(1, min(int(request.GET.get('length', 25)), 200))
        page = max(1, int(request.GET.get('page', 1)))
        rows, total = _fetch_list(r, request.GET.get('q', '').strip()[:80], request.GET.get('sort'),
                                  request.GET.get('dir'), (page - 1) * length, length)
        usage = _usage_for_page(r, [x['code'] for x in rows])
        for x in rows:
            x['usage'] = usage.get(x['code'])
        return JsonResponse({'rows': rows, 'total': total, 'page': page, 'length': length,
                             'pages': max(1, -(-total // length)), 'usage_kind': r['usage']})
    except Exception as e:
        logger.error("parametrage api_liste %s: %s", ref, e)
        return JsonResponse({'error': "Erreur de lecture de la base ERP.", 'detail': str(e)[:300]}, status=500)


@login_required
@require_GET
def api_detail(request, ref, code):
    r = _ref(ref)
    try:
        with connections[DB].cursor() as c:
            c.execute("SELECT TOP 1 * FROM %s WHERE CAST(%s AS VARCHAR(60)) = %%s" % (r['table'], r['code']), [code])
            found = _dicts(c)
        if not found:
            return JsonResponse({'error': 'Introuvable'}, status=404)
        out = {'fields': found[0], 'sections': []}
        since = date.today() - timedelta(days=365)
        with connections[DB].cursor() as c:
            if r['usage'] in ('centre', 'classe'):
                col = 'centr_cout' if r['usage'] == 'centre' else 'class_cout'
                c.execute("SELECT TOP 10 cod_art, MAX(CAST(lib_art AS VARCHAR(255))) AS lib, SUM(CAST(qte_mvt AS FLOAT)) AS qte, COUNT(*) AS nb "
                          "FROM Etat_b2 WHERE %s = %%s AND date_b >= %%s GROUP BY cod_art ORDER BY SUM(CAST(qte_mvt AS FLOAT)) DESC" % col,
                          [code, since])
                out['sections'].append({'title': 'Top 10 articles consommés (12 derniers mois)',
                                        'cols': ['Code', 'Libellé', 'Quantité', 'Nb mvts'],
                                        'rows': [[_clean(a), _clean(b), round(float(q or 0), 2), int(n or 0)] for a, b, q, n in c.fetchall()]})
                c.execute("SELECT YEAR(date_b), MONTH(date_b), COUNT(*), SUM(CAST(qte_mvt AS FLOAT)) FROM Etat_b2 "
                          "WHERE %s = %%s AND date_b >= %%s GROUP BY YEAR(date_b), MONTH(date_b) ORDER BY 1, 2" % col, [code, since])
                out['sections'].append({'title': 'Consommation mensuelle (12 derniers mois)',
                                        'cols': ['Mois', 'Nb mvts', 'Quantité'],
                                        'rows': [['%02d/%d' % (m, y), int(n or 0), round(float(q or 0), 2)] for y, m, n, q in c.fetchall()]})
                out['stats_link'] = {'tab': 'consommation', 'param': 'centre_cout' if col == 'centr_cout' else 'classe_cout', 'value': code}
            elif r['usage'] == 'fournisseur':
                c.execute("SELECT TOP 10 NUMERO_COM, DAT_COM, ISNULL(TRY_CAST(TTC AS FLOAT), 0), FLAG_ANNUL FROM COMMANDE "
                          "WHERE CODE_FOURN = %s ORDER BY DAT_COM DESC", [code])
                out['sections'].append({'title': '10 dernières commandes',
                                        'cols': ['N° BC', 'Date', 'TTC', 'État'],
                                        'rows': [[_clean(a), _clean(b), round(float(t or 0), 3), 'Annulée' if str(f or '0') == '1' else 'Active']
                                                 for a, b, t, f in c.fetchall()]})
                c.execute("SELECT TOP 10 L.COD_ART, MAX(CAST(L.LIB_ART AS VARCHAR(255))), SUM(ISNULL(TRY_CAST(L.QTE AS FLOAT), 0)), COUNT(DISTINCT L.NUMERO_COM) "
                          "FROM LIGNECOM L INNER JOIN COMMANDE cm ON cm.NUMERO_COM = L.NUMERO_COM "
                          "WHERE cm.CODE_FOURN = %s AND L.type_item = 'M' AND L.COD_ART IS NOT NULL "
                          "GROUP BY L.COD_ART ORDER BY SUM(ISNULL(TRY_CAST(L.QTE AS FLOAT), 0)) DESC", [code])
                out['sections'].append({'title': 'Top 10 articles commandés',
                                        'cols': ['Code', 'Libellé', 'Qté commandée', 'Nb BC'],
                                        'rows': [[_clean(a), _clean(b), round(float(q or 0), 2), int(n or 0)] for a, b, q, n in c.fetchall()]})
                out['stats_link'] = {'tab': 'commandees', 'param': 'fournisseur', 'value': code}
        return JsonResponse(out)
    except Exception as e:
        logger.error("parametrage api_detail %s/%s: %s", ref, code, e)
        return JsonResponse({'error': 'Erreur de lecture', 'detail': str(e)[:300]}, status=500)


@login_required
@require_GET
def export_excel(request, ref):
    r = _ref(ref)
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill
        rows, _ = _fetch_list(r, request.GET.get('q', '').strip()[:80], 'code', 'asc', 0, 50000)
        usage = _usage_for_page(r, [x['code'] for x in rows][:2000]) if len(rows) <= 2000 else {}
        wb = Workbook()
        ws = wb.active
        ws.title = r['title'][:31]
        head = ['Code', 'Libellé']
        if r['usage'] in ('centre', 'classe'):
            head += ['Mouvements (12 mois)', 'Dernier mouvement']
        elif r['usage'] == 'fournisseur':
            head += ['Nb commandes', 'Dernière commande', 'Total TTC']
        ws.append(head)
        for cell in ws[1]:
            cell.font = Font(bold=True, color='FFFFFF')
            cell.fill = PatternFill('solid', fgColor='1F4E78')
        for x in rows:
            line = [x['code'], x['label']]
            u = usage.get(x['code']) or {}
            if r['usage'] in ('centre', 'classe'):
                line += [u.get('nb', 0), u.get('last')]
            elif r['usage'] == 'fournisseur':
                line += [u.get('nb', 0), u.get('last'), u.get('ttc', 0)]
            ws.append(line)
        ws.column_dimensions['A'].width = 16
        ws.column_dimensions['B'].width = 50
        ws.freeze_panes = 'A2'
        buf = io.BytesIO()
        wb.save(buf)
        resp = HttpResponse(buf.getvalue(),
                            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        resp['Content-Disposition'] = 'attachment; filename="%s_%s.xlsx"' % (ref, date.today().isoformat())
        return resp
    except Exception as e:
        logger.error("parametrage export %s: %s", ref, e)
        return JsonResponse({'error': 'Erreur export', 'detail': str(e)[:300]}, status=500)
