# -*- coding: utf-8 -*-
# apps/assainissement/views.py   [ASSAIN]
import datetime as _dt
import io
import json
import logging
from decimal import Decimal, InvalidOperation

from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.db.models import Count, Q, Sum
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST

from . import declasse_tools, services
from .models import (
    Campagne, Colis, DECISION_CHOICES, Ligne, ORIGINE_CHOICES, STATUT_CHOICES,
    DEC_CONSERVE, DEC_DECLASSE, ST_CLOTUREE,
)

logger = logging.getLogger(__name__)

SORT_FIELDS = {
    'cod_art': 'cod_art', 'lib_art': 'lib_art', 'origine': 'origine', 'classe_cout': 'classe_cout',
    'emplacement': 'emplacement', 'qte': 'qte', 'valeur': 'valeur', 'decision': 'decision',
    'date_dernier_mvt': 'date_dernier_mvt', 'emballage': 'emballage_code', 'regroupement': 'regroupement_code',
    'lot': 'lot', 'service': 'service', 'nature_stock': 'nature_stock', 'pct_valeur': 'pct_valeur',
}
EDITABLE_TEXT = {
    'lot': 80, 'observation': 255, 'emballage_code': 40, 'type_colis': 40, 'regroupement_code': 40,
    'nature_regroupement': 40, 'avis_technique': 5, 'service': 40, 'verif': 20,
}


def _body(request):
    ctype = request.content_type or ''
    if ctype.startswith('application/json'):
        try:
            return json.loads(request.body.decode('utf-8') or '{}')
        except ValueError:
            return {}
    data = {k: v for k, v in request.POST.items()}
    for k in request.POST:
        if k.endswith('[]'):
            data[k[:-2]] = request.POST.getlist(k)
    return data


def _campagne_or_404(annee):
    return get_object_or_404(Campagne, annee=annee)


def _filtered(campagne, p):
    qs = Ligne.objects.filter(campagne=campagne)
    q = (p.get('q') or '').strip()
    if q:
        for word in q.split():
            qs = qs.filter(Q(cod_art__icontains=word) | Q(lib_art__icontains=word) |
                           Q(emplacement__icontains=word) | Q(emballage_code__icontains=word) |
                           Q(regroupement_code__icontains=word) | Q(observation__icontains=word))
    for f in ('origine', 'decision', 'lot', 'service'):
        v = (p.get(f) or '').strip()
        if v:
            qs = qs.filter(**{f: v})
    cls = (p.get('classe') or '').strip()
    if cls:
        qs = qs.filter(classe_cout__startswith=declasse_tools.norm_classe_prefix(cls) or cls)   # [ASSAIN-V2] 231 -> 0231
    nat = (p.get('nature') or '').strip()
    if nat:
        qs = qs.filter(nature_stock=nat)
    pct = str(p.get('pct') if p.get('pct') is not None else '').strip()
    if pct != '':
        try:
            qs = qs.filter(pct_valeur=Decimal(pct))
        except InvalidOperation:
            pass
    emb = (p.get('emballage') or '').strip()
    if emb:
        qs = qs.filter(Q(emballage_code__iexact=emb) | Q(regroupement_code__iexact=emb))
    if (p.get('sans_emballage') or '') in ('1', 'true', 'on'):
        qs = qs.filter(emballage_code='')
    return qs


def _ligne_json(l):
    return {
        'id': l.id, 'cod_art': l.cod_art, 'lib_art': l.lib_art, 'origine': l.origine,
        'origine_label': l.get_origine_display(), 'classe_cout': l.classe_cout, 'service': l.service,
        'emplacement': l.emplacement, 'nature_stock': l.nature_stock,
        'nat_stock_code': l.nat_stock_code, 'val_art_code': l.val_art_code,
        'pct_valeur': float(l.pct_valeur) if l.pct_valeur is not None else None, 'unite': l.unite,
        'qte': float(l.qte), 'pump': float(l.pump), 'valeur': float(l.valeur),
        'date_dernier_mvt': l.date_dernier_mvt.isoformat() if l.date_dernier_mvt else None,
        'avis_technique': l.avis_technique, 'decision': l.decision, 'decision_label': l.get_decision_display(),
        'emballage': l.emballage_code, 'type_colis': l.type_colis, 'regroupement': l.regroupement_code,
        'nature_regroupement': l.nature_regroupement, 'lot': l.lot, 'verif': l.verif,
        'observation': l.observation, 'source': l.source_fichier,
    }


# =============================================================================
# Pages
# =============================================================================
@login_required
def index(request):
    year = _dt.date.today().year
    return render(request, 'assainissement/index.html', {
        'annee_courante': year,
        'annees_proposees': list(range(year + 1, year - 12, -1)),
        'statuts': STATUT_CHOICES,
    })


@login_required
def campagne_detail(request, annee):
    campagne = Campagne.objects.filter(annee=annee).first()
    if campagne is None:
        messages.warning(request, "La campagne %s n'existe pas encore : créez-la d'abord." % annee)
        return redirect('assainissement:index')
    lots = list(Ligne.objects.filter(campagne=campagne).exclude(lot='').values_list('lot', flat=True)
                .distinct().order_by('lot'))
    services_ = list(Ligne.objects.filter(campagne=campagne).exclude(service='').values_list('service', flat=True)
                     .distinct().order_by('service'))
    natures = list(Ligne.objects.filter(campagne=campagne).exclude(nature_stock='').values_list('nature_stock', flat=True)
                   .distinct().order_by('nature_stock'))
    return render(request, 'assainissement/campagne.html', {
        'natures': natures,
        'campagne': campagne, 'lots': lots, 'services': services_,
        'statuts': STATUT_CHOICES, 'decisions': DECISION_CHOICES, 'origines': ORIGINE_CHOICES,
    })


# =============================================================================
# API : campagnes
# =============================================================================
@login_required
@require_GET
def api_campagne_list(request):
    return JsonResponse({'campagnes': services.campagnes_resume()})


@login_required
@require_POST
def api_campagne_create(request):
    d = _body(request)
    try:
        annee = int(d.get('annee'))
        if not 1990 <= annee <= 2100:
            raise ValueError
    except (TypeError, ValueError):
        return JsonResponse({'ok': False, 'error': 'Année invalide.'}, status=400)
    if Campagne.objects.filter(annee=annee).exists():
        return JsonResponse({'ok': False, 'error': 'La campagne %s existe déjà.' % annee}, status=409)
    c = Campagne.objects.create(
        annee=annee, libelle=(d.get('libelle') or "Campagne d'assainissement %s" % annee)[:200],
        observation=d.get('observation') or '', created_by=request.user)
    return JsonResponse({'ok': True, 'annee': c.annee})


@login_required
@require_POST
def api_campagne_update(request):
    d = _body(request)
    c = _campagne_or_404(d.get('annee'))
    if 'libelle' in d:
        c.libelle = (d.get('libelle') or '')[:200]
    if 'observation' in d:
        c.observation = d.get('observation') or ''
    if 'date_effet' in d:                                   # [ASSAIN-V2]
        raw = str(d.get('date_effet') or '').strip()
        if raw:
            try:
                c.date_effet = _dt.datetime.strptime(raw[:10], '%Y-%m-%d').date()
            except ValueError:
                return JsonResponse({'ok': False, 'error': 'Date invalide (AAAA-MM-JJ).'}, status=400)
        else:
            c.date_effet = None
    statut = d.get('statut')
    if statut:
        if statut not in dict(STATUT_CHOICES):
            return JsonResponse({'ok': False, 'error': 'Statut invalide.'}, status=400)
        c.statut = statut
        c.date_cloture = _dt.date.today() if statut == ST_CLOTUREE else None
    c.save()
    declasse_tools.invalidate_cutoffs()
    return JsonResponse({'ok': True, 'statut': c.statut})


@login_required
@require_POST
def api_campagne_delete(request):
    d = _body(request)
    c = _campagne_or_404(d.get('annee'))
    if str(d.get('confirm')) != str(c.annee):
        return JsonResponse({'ok': False, 'error': "Confirmation incorrecte (saisissez l'année)."}, status=400)
    n = c.lignes.count()
    c.delete()
    return JsonResponse({'ok': True, 'lignes_supprimees': n})


@login_required
@require_GET
def api_stats(request, annee):
    return JsonResponse(services.campagne_stats(_campagne_or_404(annee)))


# =============================================================================
# API : lignes (liste d'articles de la campagne)
# =============================================================================
@login_required
@require_GET
def api_lignes(request, annee):
    c = _campagne_or_404(annee)
    p = request.GET
    qs = _filtered(c, p)
    sort = SORT_FIELDS.get(p.get('sort') or '', 'id')
    if (p.get('dir') or 'asc') == 'desc':
        sort = '-' + sort
    try:
        page = max(1, int(p.get('page') or 1))
        size = min(200, max(5, int(p.get('size') or 50)))
    except ValueError:
        page, size = 1, 50
    agg = qs.aggregate(n=Count('id'), v=Sum('valeur'))
    rows = qs.order_by(sort, 'id')[(page - 1) * size: page * size]
    return JsonResponse({
        'total': agg['n'], 'valeur': float(agg['v'] or 0), 'page': page, 'size': size,
        'pages': max(1, -(-agg['n'] // size)), 'rows': [_ligne_json(l) for l in rows]})


@login_required
@require_POST
def api_liste_create(request):
    """Préparation de la liste depuis l'ERP : dry_run=1 -> aperçu ; dry_run=0 -> création des lignes."""
    d = _body(request)
    c = _campagne_or_404(d.get('annee'))
    dry = str(d.get('dry_run', '1')).lower() in ('1', 'true', 'on', 'yes')
    crit = {k: d.get(k) for k in services.DEFAULT_CRITERES if k in d}
    try:
        res = services.prepare_liste(c, crit, dry_run=dry, user=request.user)
    except Exception as e:          # connexion SQL Server indisponible, etc.
        logger.exception('assainissement: préparation de la liste')
        return JsonResponse({'ok': False, 'error': "Lecture de l'ERP impossible : %s" % e}, status=500)
    res['ok'] = True
    return JsonResponse(res)


def _selected(c, d):
    if d.get('select_all'):
        return _filtered(c, d.get('filters') or {})
    ids = d.get('ids') or []
    if isinstance(ids, str):
        ids = [i for i in ids.split(',') if i]
    ids = [int(i) for i in ids if str(i).isdigit()]
    return Ligne.objects.filter(campagne=c, id__in=ids)


@login_required
@require_POST
def api_ligne_update(request):
    """Mise à jour groupée : décision / avis technique / origine / lot / emballage / regroupement / obs."""
    d = _body(request)
    c = _campagne_or_404(d.get('annee'))
    qs = _selected(c, d)
    fields = {}
    dec = d.get('decision')
    if dec:
        if dec not in dict(DECISION_CHOICES):
            return JsonResponse({'ok': False, 'error': 'Décision invalide.'}, status=400)
        fields['decision'] = dec
        if dec == DEC_DECLASSE and not d.get('avis_technique'):
            fields['avis_technique'] = 'D'
        elif dec == DEC_CONSERVE and not d.get('avis_technique'):
            fields['avis_technique'] = 'C'
    if d.get('origine'):
        if d['origine'] not in dict(ORIGINE_CHOICES):
            return JsonResponse({'ok': False, 'error': 'Origine invalide.'}, status=400)
        fields['origine'] = d['origine']
    for f, ml in EDITABLE_TEXT.items():
        if f in d and d[f] is not None:
            fields[f] = str(d[f]).strip()[:ml]
    if not fields:
        return JsonResponse({'ok': False, 'error': 'Aucune modification demandée.'}, status=400)
    with transaction.atomic():
        ids = list(qs.values_list('id', flat=True))
        n = Ligne.objects.filter(id__in=ids).update(**fields)
        emb = fields.get('emballage_code')
        if emb:
            reg = fields.get('regroupement_code') or ''
            cache = services._ColisCache(c)
            parent = cache.ensure(reg, fields.get('nature_regroupement', ''), lot=fields.get('lot', '')) if reg else None
            colis = cache.ensure(emb.upper(), fields.get('type_colis', ''), lot=fields.get('lot', ''),
                                 parent=parent if reg and reg.upper() != emb.upper() else None)
            Ligne.objects.filter(id__in=ids).update(colis=colis, emballage_code=colis.code)
    return JsonResponse({'ok': True, 'modifiees': n})


@login_required
@require_POST
def api_ligne_delete(request):
    d = _body(request)
    c = _campagne_or_404(d.get('annee'))
    n = _selected(c, d).delete()[0]
    return JsonResponse({'ok': True, 'supprimees': n})


@login_required
@require_GET
def api_colis(request, annee):
    c = _campagne_or_404(annee)
    stats = {r['colis_id']: r for r in Ligne.objects.filter(campagne=c, colis__isnull=False)
             .values('colis_id').annotate(n=Count('id'), v=Sum('valeur'))}
    rows = []
    for k in Colis.objects.filter(campagne=c).select_related('parent').order_by('parent__code', 'code'):
        s = stats.get(k.id, {})
        rows.append({'code': k.code, 'type': k.type_colis, 'lieu': k.lieu, 'lot': k.lot,
                     'origine': k.get_origine_display(), 'parent': k.parent.code if k.parent_id else '',
                     'nb_lignes': s.get('n', 0), 'valeur': float(s.get('v') or 0)})
    return JsonResponse({'colis': rows})


# =============================================================================
# Import / Export Excel
# =============================================================================
@login_required
@require_POST
def api_import_excel(request):
    f = request.FILES.get('file')
    if not f:
        return JsonResponse({'ok': False, 'error': 'Aucun fichier reçu.'}, status=400)
    if not f.name.lower().endswith(('.xlsx', '.xlsm')):
        return JsonResponse({'ok': False, 'error': 'Format attendu : .xlsx'}, status=400)
    annee = request.POST.get('annee') or None
    origine = request.POST.get('origine') or None
    if origine and origine not in dict(ORIGINE_CHOICES):
        origine = None
    try:
        res = services.import_workbook(
            f, filename=f.name, annee=int(annee) if annee else None, origine=origine,
            default_decision=request.POST.get('decision') or DEC_DECLASSE,
            replace=request.POST.get('replace', '1') not in ('0', 'false'), user=request.user)
    except Exception as e:
        logger.exception('assainissement: import Excel')
        return JsonResponse({'ok': False, 'error': str(e)}, status=400)
    res['ok'] = True
    return JsonResponse(res)


@login_required
@require_GET
def export_liste(request, annee):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    c = _campagne_or_404(annee)
    qs = _filtered(c, request.GET).order_by('origine', 'id')
    wb = Workbook()
    ws = wb.active
    ws.title = 'Campagne %s' % c.annee
    heads = [('N°', None), ('Code article', 'cod_art'), ('Libellé', 'lib_art'), ('Origine', 'origine_label'),
             ('Classe coût', 'classe_cout'), ('Service', 'service'), ('Emplacement', 'emplacement'),
             ('Nature stock', 'nature_stock'), ('Code NAT_STOCK', 'nat_stock_code'), ('% Valeur', 'pct_valeur'),
             ('Code VAL_ART', 'val_art_code'), ('Unité', 'unite'),
             ('Quantité', 'qte'), ('PUMP', 'pump'), ('Valeur', 'valeur'), ('Dernier mvt', 'date_dernier_mvt'),
             ('Avis technique', 'avis_technique'), ('Décision', 'decision_label'), ('Emballage', 'emballage'),
             ('Type colis', 'type_colis'), ('N° regroupement', 'regroupement'),
             ('Nature regroupement', 'nature_regroupement'), ('Lot', 'lot'), ('Observation', 'observation')]
    ws.append([h for h, _ in heads])
    for cell in ws[1]:
        cell.font = Font(bold=True, color='FFFFFF')
        cell.fill = PatternFill('solid', fgColor='1F4E78')
        cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
    for n, l in enumerate(qs.iterator(chunk_size=1000), start=1):
        j = _ligne_json(l)
        ws.append([n] + [j.get(k) for _, k in heads[1:]])
    widths = [6, 14, 48, 11, 9, 14, 12, 14, 9, 9, 9, 7, 10, 11, 12, 12, 9, 12, 11, 11, 14, 14, 20, 30]
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = 'C2'
    ws.auto_filter.ref = ws.dimensions
    buf = io.BytesIO()
    wb.save(buf)
    resp = HttpResponse(buf.getvalue(),
                        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    resp['Content-Disposition'] = 'attachment; filename="assainissement_%s.xlsx"' % c.annee
    return resp


# =============================================================================
# Intégration à /articles/  (routes « article_* » : partagées avec le module Articles)
# =============================================================================
@login_required
@require_GET
def article_codes(request):
    return JsonResponse({'codes': services.declasse_codes(), 'keys': services.declasse_keys()})


@login_required
@require_GET
def article_declasse(request, cod_art):
    return JsonResponse(services.article_history(cod_art.strip(), request.GET.get('nat'), request.GET.get('val')))
