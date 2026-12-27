# -*- coding: utf-8 -*-
# apps/articles/stats_smart.py   [UPGRADE-STOCK v3]
"""
Statistiques d'un article : traitement INTELLIGENT des requêtes SQL lentes
==========================================================================

Ce module enveloppe la vue existante ``views.statistiques_ajax_view`` SANS la
réécrire. Il apporte :

  1. Cache serveur (TTL) + « stale-while-revalidate » : une réponse déjà calculée
     est servie instantanément, puis rafraîchie en arrière-plan si elle est vieille.
  2. « Single-flight » : si 5 requêtes identiques arrivent (changement rapide de
     ligne / d'onglet), UNE seule requête SQL est exécutée.
  3. Exécution dans un pool de threads BORNÉ (par défaut 3) : plus d'empilement de
     requêtes lourdes sur SQL Server. Si le calcul dépasse ``SOFT_WAIT`` secondes,
     la réponse est ``202 pending`` et le navigateur interroge ``stats-job`` (avec
     message de progression) au lieu de rester bloqué.
  4. Pré-chauffage : ``?warm=1`` lance le calcul en tâche de fond (dès qu'une ligne
     est sélectionnée) sans bloquer, pour que l'onglet Statistiques soit déjà prêt.
  5. Timeout SQL (``PETRO_STATS_SQL_TIMEOUT``) + journal des requêtes lentes
     (logs/slow_sql.log) avec le SQL et la durée. Un résultat partiel (requête
     expirée) n'est JAMAIS mis en cache.
  6. Stock reconstitué + graphique « Stock » lus dans la table ``stock_evolution``
     (grand-livre) au lieu d'être recalculés à chaque requête. L'article ouvert est
     recalculé à la volée si de nouveaux mouvements sont apparus.
  7. v3 : - graphique du stock = suivi JOURNALIER (solde de fin de journée + min/max du jour)
            au lieu du solde de fin de mois ;
          - chaque ligne de l'écran est rapprochée de SA ligne du grand-livre par N° de bon
            (tolérant) puis (date + quantité) ; chaque ligne du grand-livre n'est attribuée
            qu'une fois ; ``stock_reconstitue_approx`` = True si seul le solde de fin de journée
            a pu être utilisé ;
          - la série lue est copiée (1 seule requête) dans stock_evolution_workflow AVEC num_bon
            (``PETRO_STOCK_WORKFLOW_MIRROR = False`` pour désactiver).
"""
import hashlib
import json
import logging
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutTimeout
from logging.handlers import RotatingFileHandler

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.db import close_old_connections, connections
from django.http import JsonResponse, QueryDict

from core import stock_ledger as sl
from . import views as V

logger = logging.getLogger('petro.stats')
slow_logger = logging.getLogger('petro.slow_sql')


def _cfg(name, default):
    return getattr(settings, name, default)


TTL = _cfg('PETRO_STATS_TTL', 180)                  # secondes : réponse « fraîche »
STALE = _cfg('PETRO_STATS_STALE', 900)              # secondes : réponse « périmée mais utilisable »
SOFT_WAIT = _cfg('PETRO_STATS_SOFT_WAIT', 4.0)      # attente max avant de passer en mode « 202 pending »
WORKERS = _cfg('PETRO_STATS_WORKERS', 3)
SQL_TIMEOUT = _cfg('PETRO_STATS_SQL_TIMEOUT', 90)   # secondes (0 = illimité)
SLOW_SQL = _cfg('PETRO_STATS_SLOW_LOG', 2.0)        # secondes
MIRROR = _cfg('PETRO_STOCK_WORKFLOW_MIRROR', True)  # copie diagnostic dans stock_evolution_workflow
CACHE_VERSION = 'v3'                                # change => les anciennes réponses en cache (solde mensuel) sont ignorées

# journal des requêtes lentes ------------------------------------------------
try:
    _log_dir = os.path.join(str(settings.BASE_DIR), 'logs')
    os.makedirs(_log_dir, exist_ok=True)
    if not slow_logger.handlers:
        _h = RotatingFileHandler(os.path.join(_log_dir, 'slow_sql.log'), maxBytes=2_000_000,
                                 backupCount=3, encoding='utf-8')
        _h.setFormatter(logging.Formatter('%(asctime)s %(message)s'))
        slow_logger.addHandler(_h)
        slow_logger.setLevel(logging.INFO)
        slow_logger.propagate = False
except Exception:       # pragma: no cover
    pass

_ctx = threading.local()
_pool = ThreadPoolExecutor(max_workers=WORKERS, thread_name_prefix='petro-stats')
_jobs = {}
_jobs_lock = threading.Lock()


# ---------------------------------------------------------------------------
# Remplacements « rapides » des fonctions lourdes de views.py
# ---------------------------------------------------------------------------
def _fast_reconstituer(cursor, cod_art, date_min, date_max, session_id=None):
    """Remplace views.reconstituer_stock_evolution : lecture de stock_evolution (MySQL)."""
    _ctx.used = set()
    _ctx.daily = None
    if not cod_art:
        _ctx.series = None
        return {'stock_evolution': {}, 'stock_actuel': 0.0}
    keep = getattr(_ctx, 'errors', 0)
    sl.ensure_fresh(cod_art)                 # recalcul à la volée si nouveaux mouvements
    _ctx.errors = keep                       # un échec ici ne doit pas empêcher la mise en cache
    series = sl.load_series(cod_art, getattr(_ctx, 'nat_stock', ''), getattr(_ctx, 'val_art', ''))
    _ctx.series = series
    if MIRROR and session_id:
        sl.mirror_to_workflow(session_id, cod_art, series)
    evo = {}
    for e in series.events_by_date:
        evo[e['date'].isoformat()] = round(e['total_after'], 2)     # solde fin de journée
    return {'stock_evolution': evo, 'stock_actuel': series.final_total if not series.empty() else 0.0}


def _fast_after_movement(stock_evolution, date_b, qte_mvt, sign, stock_actuel):
    series = getattr(_ctx, 'series', None)
    if series is None or series.empty():
        return None
    used = getattr(_ctx, 'used', None)
    if used is None:
        used = _ctx.used = set()
    # affiné ensuite par _postprocess (N° de bon + date + quantité) ; ici : (date, quantité, sens)
    return round(series.after_by_date_qty(date_b, qte_mvt, sign, used), 2)


def _fast_chart(stock_evolution, date_min, date_max, stock_actuel=0.0):
    """Suivi JOURNALIER : une valeur par jour (solde de fin de journée)."""
    series = getattr(_ctx, 'series', None)
    if series is None or series.empty():
        _ctx.daily = None
        return [], []
    daily = series.daily_series(date_min, date_max)
    _ctx.daily = daily
    return daily['dates'], daily['values']


def install_patches():
    V.reconstituer_stock_evolution = _fast_reconstituer
    V.get_stock_after_movement = _fast_after_movement
    V.build_stock_chart_data = _fast_chart


install_patches()
_ORIG = getattr(V.statistiques_ajax_view, '__wrapped__', V.statistiques_ajax_view)


# ---------------------------------------------------------------------------
# Instrumentation SQL
# ---------------------------------------------------------------------------
def _sql_wrapper(execute, sql, params, many, context):
    t0 = time.time()
    try:
        return execute(sql, params, many, context)
    except Exception as exc:
        _ctx.errors = getattr(_ctx, 'errors', 0) + 1
        slow_logger.warning('ERREUR %.1fs %s | %s | params=%s', time.time() - t0, exc, ' '.join(str(sql).split())[:600],
                            str(params)[:200])
        raise
    finally:
        dt = time.time() - t0
        if dt >= SLOW_SQL:
            slow_logger.info('LENT %.1fs | %s | params=%s', dt, ' '.join(str(sql).split())[:600], str(params)[:200])


def _apply_sql_timeout(alias='sql_server'):
    if not SQL_TIMEOUT:
        return
    try:
        conn = connections[alias]
        conn.ensure_connection()
        conn.connection.timeout = int(SQL_TIMEOUT)      # pyodbc : s'applique aux curseurs créés ensuite
    except Exception:       # pragma: no cover
        logger.debug('timeout SQL non applicable', exc_info=True)


# ---------------------------------------------------------------------------
# Calcul (dans un thread du pool)
# ---------------------------------------------------------------------------
class _FakeSession:
    def __init__(self, key):
        self.session_key = key or 'smart-stats'

    def create(self):
        pass


class _FakeRequest:
    method = 'GET'
    META = {}
    COOKIES = {}

    def __init__(self, get, session_key, user):
        self.GET = get
        self.session = _FakeSession(session_key)
        self.user = user


def _key_of(get):
    items = sorted((k, tuple(get.getlist(k))) for k in get.keys() if k not in ('draw', '_', 'warm', 'nocache'))
    items.append(('__v', (CACHE_VERSION,)))
    return hashlib.md5(json.dumps(items, ensure_ascii=False).encode('utf-8')).hexdigest()


def _postprocess(data, get, series, cod_art):
    rows = data.get('data') or []
    approx = 0
    if series is not None and not series.empty():
        used = set()
        # les lignes arrivent du plus récent au plus ancien : on attribue du plus ancien au plus récent
        for r in reversed(rows):
            v, quality = series.match(r.get('numero_bon'), r.get('date_b'), r.get('qte_mvt'),
                                      r.get('val_art'), r.get('nat_stock'), used=used)
            if v is not None:
                r['stock_reconstitue'] = round(v, 2)
                r['stock_reconstitue_approx'] = (quality == 'jour')
                approx += 1 if quality == 'jour' else 0
    meta = {'source': 'stock_evolution', 'rows': 0, 'drift': 0.0, 'computed_at': None,
            'approx_rows': approx, 'granularity': 'day'}
    try:
        from core.models import StockEvolutionState
        st = StockEvolutionState.objects.filter(cod_art__in=sl.raw_variants([cod_art])).first()
        if st:
            meta.update(rows=st.nb_rows, drift=float(st.drift), computed_at=st.computed_at.isoformat())
    except Exception:       # pragma: no cover
        pass
    data['stock_meta'] = meta
    daily = getattr(_ctx, 'daily', None)
    if daily:
        data['stock_daily'] = {'min': daily['min'], 'max': daily['max'], 'moves': daily['moves'],
                               'step': daily['step']}
    return data


def _compute(key, items, session_key, user):
    t0 = time.time()
    close_old_connections()
    _ctx.errors = 0
    _ctx.series = None
    _ctx.used = set()
    _ctx.daily = None
    try:
        get = QueryDict(mutable=True)
        for k, vals in items:
            get.setlist(k, list(vals))
        _ctx.nat_stock = (get.get('nat_stock') or '').strip()
        _ctx.val_art = (get.get('val_art') or '').strip()
        _apply_sql_timeout()
        with connections['sql_server'].execute_wrapper(_sql_wrapper):
            resp = _ORIG(_FakeRequest(get, session_key, user))
        data = json.loads(resp.content.decode('utf-8'))
        status = resp.status_code
        if status == 200 and not data.get('error'):
            if get.get('tab_type', 'article') == 'article' and get.get('cod_art'):
                data = _postprocess(data, get, _ctx.series, get.get('cod_art').strip())
            if _ctx.errors:
                data['warning'] = ("Une ou plusieurs requêtes SQL ont échoué ou dépassé le délai : "
                                   "résultat partiel (non mis en cache).")
            else:
                cache.set('stats:' + key, {'t': time.time(), 'data': data}, TTL + STALE)
        data['_elapsed'] = round(time.time() - t0, 2)
        return {'status': status, 'data': data}
    except Exception as exc:
        logger.exception('stats job %s', key)
        return {'status': 500, 'data': {'error': 'Erreur serveur: %s' % exc}}
    finally:
        try:
            connections.close_all()
        except Exception:       # pragma: no cover
            pass


def _start_job(key, get, request):
    """Single-flight : réutilise le job en cours pour la même clé."""
    with _jobs_lock:
        now = time.time()
        for k in [k for k, j in _jobs.items() if j['fut'].done() and now - j['t'] > 120]:
            _jobs.pop(k, None)
        job = _jobs.get(key)
        if job and not (job['fut'].done() and now - job['t'] > TTL):
            return job
        items = [(k, tuple(get.getlist(k))) for k in get.keys()]
        user = request.user
        fut = _pool.submit(_compute, key, items, request.session.session_key, user)
        job = {'fut': fut, 't': now}
        _jobs[key] = job
        return job


def _running_count():
    with _jobs_lock:
        return sum(1 for j in _jobs.values() if not j['fut'].done())


def _respond(result, draw, **meta):
    data = dict(result['data'])
    if draw is not None:
        try:
            data['draw'] = int(draw)
        except (TypeError, ValueError):
            pass
    data['_smart'] = meta
    return JsonResponse(data, status=result['status'])


@login_required
def statistiques_smart_view(request):
    get = request.GET
    key = _key_of(get)
    draw = get.get('draw')
    warm = get.get('warm') == '1'
    now = time.time()
    hit = None if get.get('nocache') == '1' else cache.get('stats:' + key)

    if hit and now - hit['t'] < TTL:
        if warm:
            return JsonResponse({'warm': 'hit'})
        return _respond({'status': 200, 'data': hit['data']}, draw, cached=True, age=int(now - hit['t']))

    if warm:
        if _running_count() >= max(1, WORKERS - 1):
            return JsonResponse({'warm': 'busy'})
        _start_job(key, get, request)
        return JsonResponse({'warm': 'started'})

    if hit and now - hit['t'] < STALE:                       # stale-while-revalidate
        _start_job(key, get, request)
        return _respond({'status': 200, 'data': hit['data']}, draw, cached=True, stale=True, age=int(now - hit['t']))

    job = _start_job(key, get, request)
    try:
        result = job['fut'].result(timeout=SOFT_WAIT)
    except FutTimeout:
        return JsonResponse({'pending': True, 'job': key, 'elapsed': round(time.time() - job['t'], 1),
                             'message': "Requête SQL longue en cours… le système continue le calcul."},
                            status=202)
    return _respond(result, draw, cached=False)


@login_required
def stats_job_view(request, job_id):
    """Interrogé par le navigateur tant que le calcul n'est pas terminé."""
    with _jobs_lock:
        job = _jobs.get(job_id)
    draw = request.GET.get('draw')
    if job is None:
        hit = cache.get('stats:' + job_id)
        if hit:
            return _respond({'status': 200, 'data': hit['data']}, draw, cached=True)
        return JsonResponse({'error': 'Calcul expiré ou introuvable, relancez la requête.', 'expired': True}, status=404)
    if not job['fut'].done():
        return JsonResponse({'pending': True, 'job': job_id, 'elapsed': round(time.time() - job['t'], 1),
                             'message': "Requête SQL longue en cours…"}, status=202)
    return _respond(job['fut'].result(), draw, cached=False)
