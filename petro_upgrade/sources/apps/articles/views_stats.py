# apps/articles/views_stats.py
# Vues de la page "Statistiques & Historiques" (vue globale, sans Code Article)
import io
import logging
import traceback
from datetime import date

from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET

from . import stats_general as sg

logger = logging.getLogger(__name__)

TAB_TITLES = {
    'achat': 'Achats', 'consommation': 'Consommation', 'retours': 'Retours',
    'prestations': 'Prestations', 'mouvements': 'Mouvements',
    'commandees': 'Articles commandés', 'resume': 'Résumé',
}


@login_required
def statistiques_page(request):
    """Page principale (le chargement des données se fait en AJAX)."""
    today = date.today()
    return render(request, 'articles/statistiques.html', {
        'date_min': request.GET.get('date_min') or date(today.year, 1, 1).isoformat(),
        'date_max': request.GET.get('date_max') or today.isoformat(),
        'active_tab': request.GET.get('tab') if request.GET.get('tab') in sg.ALL_TABS else 'achat',
    })


@login_required
@require_GET
def api_stats_general(request):
    tab = request.GET.get('tab', 'achat')
    if tab not in sg.ALL_TABS:
        return JsonResponse({'error': 'Onglet invalide'}, status=400)
    try:
        f = sg.Filters(request.GET)
        data = sg.get_tab_data(
            tab, f,
            page=request.GET.get('page', 1),
            length=request.GET.get('length', 25),
            sort=request.GET.get('sort'),
            direction=request.GET.get('dir', 'desc'),
        )
        return JsonResponse(data)
    except Exception as e:
        logger.error("api_stats_general: %s\n%s", e, traceback.format_exc())
        return JsonResponse({'error': 'Erreur lors du chargement des statistiques.',
                             'detail': str(e)[:300]}, status=500)


@login_required
@require_GET
def api_stats_general_lookups(request):
    try:
        return JsonResponse(sg.get_lookups())
    except Exception as e:
        logger.error("api_stats_general_lookups: %s", e)
        return JsonResponse({'error': str(e)[:300]}, status=500)


EXPORT_COLUMNS = {
    'commandees': [
        ('N° BC', 'numero_com'), ('Date BC', 'date_com'), ('Code fournisseur', 'code_fourn'),
        ('Fournisseur', 'lib_fourn'), ('Code article', 'cod_art'), ('Libellé', 'lib_art'),
        ('Unité', 'unite'), ('Qté commandée', 'qte_cmd'), ('Qté reçue', 'qte_recue'),
        ('Reste à recevoir', 'qte_restante'), ('% reçu', 'pct_recu'), ('P.U moyen', 'pu_moyen'),
        ('Montant HT', 'montant_ht'), ('Dernière réception', 'derniere_reception'),
        ('Statut', 'statut'),
    ],
    'mouvements': [
        ('Type', 'type'), ('Sens', 'sens'), ('Date', 'date_b'), ('N° Bon', 'numero_bon'),
        ('Code article', 'cod_art'), ('Libellé', 'lib_art'), ('Quantité', 'qte_mvt'),
        ('Unité', 'lib_um'), ('Nature stock', 'libelle_nature'), ('Classe de coût', 'class_cout'),
        ('Libellé classe', 'lib_cl_c'), ('Centre de coût', 'centr_cout'), ('Libellé centre', 'lib_centre'),
        ('N° BC', 'doc_ref'), ('P.U', 'pu'), ('Valeur', 'valeur'),
    ],
}


@login_required
@require_GET
def api_stats_general_export(request):
    """Export Excel de l'onglet courant avec TOUS les filtres (max 50 000 lignes)."""
    tab = request.GET.get('tab', 'achat')
    if tab not in sg.ALL_TABS or tab == 'resume':
        return JsonResponse({'error': 'Onglet non exportable'}, status=400)
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment

        f = sg.Filters(request.GET)
        rows = sg.iter_export_rows(tab, f, sort=request.GET.get('sort'), direction=request.GET.get('dir', 'desc'))
        cols = EXPORT_COLUMNS['commandees' if tab == 'commandees' else 'mouvements']

        wb = Workbook()
        ws = wb.active
        ws.title = TAB_TITLES.get(tab, tab)[:31]
        ws.append(["Statistiques & Historiques — %s" % TAB_TITLES.get(tab, tab)])
        ws.append(["Période : %s au %s — %d ligne(s)" % (f.date_min.strftime('%d/%m/%Y'),
                                                          f.date_max.strftime('%d/%m/%Y'), len(rows))])
        ws['A1'].font = Font(bold=True, size=13)
        ws.append([])
        ws.append([c[0] for c in cols])
        head_fill = PatternFill('solid', fgColor='1F4E78')
        for cell in ws[4]:
            cell.font = Font(bold=True, color='FFFFFF')
            cell.fill = head_fill
            cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
        for r in rows:
            ws.append([r.get(k) for _, k in cols])
        for i, (title, _) in enumerate(cols, start=1):
            letter = ws.cell(row=4, column=i).column_letter
            ws.column_dimensions[letter].width = max(12, min(45, len(title) + 6))
        ws.freeze_panes = 'A5'
        ws.auto_filter.ref = "A4:%s%d" % (ws.cell(row=4, column=len(cols)).column_letter, max(5, len(rows) + 4))

        buf = io.BytesIO()
        wb.save(buf)
        buf.seek(0)
        resp = HttpResponse(buf.getvalue(),
                            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        resp['Content-Disposition'] = 'attachment; filename="Statistiques_%s_%s.xlsx"' % (tab, date.today().isoformat())
        return resp
    except Exception as e:
        logger.error("api_stats_general_export: %s\n%s", e, traceback.format_exc())
        return JsonResponse({'error': 'Erreur export', 'detail': str(e)[:300]}, status=500)
