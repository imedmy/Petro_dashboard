# -*- coding: utf-8 -*-
"""
core/bc_analytics.py
Généré par upgrade_bons_commande.py

Fonctions :
  - api_bc_stock       : stock restant par COD_ART pour un bon de commande
  - api_bc_stats_prix  : statistiques « P réel » (prix réel / commandé / historique / PUMP)
  - bc_stats_prix_view : page HTML des statistiques
"""
import logging
from datetime import date, timedelta
from urllib.parse import quote

from django.contrib.auth.decorators import login_required
from django.db import connections
from django.http import JsonResponse
from django.shortcuts import render
from django.urls import reverse

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
#  PARAMÈTRES À ADAPTER SI NÉCESSAIRE
# ---------------------------------------------------------------------------
# Dans get_stock_info_view() le PUMP est lu avec « PUMP/1000 » : on garde la même convention.
PUMP_DIVISOR = 1000.0
# Seuils d'analyse
PRIX_CHER_PCT = 15.0       # > +15 % vs historique  -> « Cher »
PRIX_ELEVE_PCT = 5.0       # > +5 %                 -> « Au-dessus »
PRIX_BAS_PCT = -5.0        # < -5 %                 -> « Avantageux »
COUV_CRITIQUE_MOIS = 1.0   # couverture < 1 mois    -> « Critique »
COUV_FAIBLE_MOIS = 3.0     # couverture < 3 mois    -> « Faible »
COUV_SUR_MOIS = 24.0       # couverture > 24 mois   -> « Sur-stock »
CONSO_MOIS = 12            # fenêtre de calcul de la consommation moyenne


# ---------------------------------------------------------------------------
#  Utilitaires
# ---------------------------------------------------------------------------
def _f(value, default=None):
    try:
        if value is None or value == "":
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def _iso(d):
    if d is None:
        return None
    try:
        return d.isoformat()[:10]
    except AttributeError:
        return str(d)[:10]


def _pct(a, b):
    if a is None or b in (None, 0):
        return None
    return (a - b) / b * 100.0


def _clean(value):
    return (value or "").strip() if isinstance(value, str) else (str(value).strip() if value is not None else "")


def _dicts(cursor):
    cols = [c[0].lower() for c in cursor.description]
    return [dict(zip(cols, row)) for row in cursor.fetchall()]


def _run_in(cursor, sql_tpl, cods, before=(), after=(), chunk=400):
    """Exécute une requête contenant {in_clause} par paquets (limite de paramètres SQL Server)."""
    rows = []
    cods = list(cods)
    for i in range(0, len(cods), chunk):
        part = cods[i:i + chunk]
        sql = sql_tpl.format(in_clause=",".join(["%s"] * len(part)))
        cursor.execute(sql, list(before) + part + list(after))
        rows.extend(_dicts(cursor))
    return rows


def _fiche_url(cod_art):
    try:
        return reverse("articles:article_caracteristiques_with_cod") + "?cod_art=" + quote(str(cod_art))
    except Exception:
        return "#"


def _is_local_currency(lib_devise):
    lib = (lib_devise or "").strip().upper()
    if not lib:
        return True  # comme le template existant : DINARS par défaut
    return lib.startswith("DINAR") or lib in ("TND", "TND")


# ---------------------------------------------------------------------------
#  Niveaux / verdicts
# ---------------------------------------------------------------------------
def _niveau_stock(stock, couverture, conso):
    if stock is None or stock <= 0:
        return {"code": "epuise", "label": "Épuisé", "color": "danger"}
    if conso is None or conso <= 0 or couverture is None:
        return {"code": "sans_conso", "label": "Sans consommation", "color": "secondary"}
    if couverture < COUV_CRITIQUE_MOIS:
        return {"code": "critique", "label": "Critique", "color": "danger"}
    if couverture < COUV_FAIBLE_MOIS:
        return {"code": "faible", "label": "Faible", "color": "warning"}
    if couverture > COUV_SUR_MOIS:
        return {"code": "sur", "label": "Sur-stock", "color": "info"}
    return {"code": "normal", "label": "Normal", "color": "success"}


def _verdict_prix(pct_hist):
    if pct_hist is None:
        return {"code": "na", "label": "Sans historique", "color": "secondary"}
    if pct_hist > PRIX_CHER_PCT:
        return {"code": "cher", "label": "Cher", "color": "danger"}
    if pct_hist > PRIX_ELEVE_PCT:
        return {"code": "eleve", "label": "Au-dessus", "color": "warning"}
    if pct_hist < PRIX_BAS_PCT:
        return {"code": "avantageux", "label": "Avantageux", "color": "success"}
    return {"code": "conforme", "label": "Conforme", "color": "primary"}


def _verdict_global(qte_rec, prix, niveau):
    reasons = []
    if not qte_rec:
        return {"code": "attente", "label": "En attente", "color": "secondary",
                "reason": "Aucune réception enregistrée (Etat_b1)."}
    cher = prix["code"] == "cher"
    sur = niveau["code"] == "sur"
    if cher:
        reasons.append("prix réel nettement supérieur à l'historique")
    elif prix["code"] == "eleve":
        reasons.append("prix réel supérieur à l'historique")
    if sur:
        reasons.append("stock excédentaire (couverture > %d mois)" % COUV_SUR_MOIS)
    if niveau["code"] in ("critique", "epuise"):
        reasons.append("stock critique : réapprovisionnement à prévoir")
    if cher and sur:
        return {"code": "non_rentable", "label": "Non rentable", "color": "danger", "reason": "; ".join(reasons)}
    if cher or sur or prix["code"] == "eleve":
        return {"code": "surveiller", "label": "À surveiller", "color": "warning", "reason": "; ".join(reasons)}
    if reasons:
        return {"code": "surveiller", "label": "À surveiller", "color": "warning", "reason": "; ".join(reasons)}
    if prix["code"] == "avantageux":
        reasons.append("prix inférieur à l'historique")
    return {"code": "rentable", "label": "Rentable", "color": "success",
            "reason": "; ".join(reasons) or "prix et stock cohérents"}


# ---------------------------------------------------------------------------
#  Accès données
# ---------------------------------------------------------------------------
def _codes_of_bc(cursor, num_com):
    cursor.execute(
        """
        SELECT DISTINCT COD_ART FROM LIGNECOM WHERE NUMERO_COM = %s AND COD_ART IS NOT NULL
        UNION
        SELECT DISTINCT cod_art FROM Etat_b1 WHERE doc_ref = %s AND cod_art IS NOT NULL
        """,
        [num_com, num_com],
    )
    return [c for c in (_clean(r[0]) for r in cursor.fetchall()) if c]


def _stock_map(cursor, cods):
    """Stock restant (somme STOCK.QTE_SURSTK) + PUMP pondéré + détail par nature/valeur."""
    result = {c: {"stock": 0.0, "pump": None, "details": [], "unite": ""} for c in cods}
    if not cods:
        return result

    rows = _run_in(
        cursor,
        """
        SELECT COD_ART AS cod,
               SUM(CAST(ISNULL(QTE_SURSTK, 0) AS FLOAT)) AS qte,
               SUM(CAST(ISNULL(QTE_SURSTK, 0) AS FLOAT) * CAST(ISNULL(PUMP, 0) AS FLOAT)) AS val_pump,
               AVG(CAST(ISNULL(PUMP, 0) AS FLOAT)) AS pump_avg
        FROM STOCK
        WHERE COD_ART IN ({in_clause})
        GROUP BY COD_ART
        """,
        cods,
    )
    for r in rows:
        cod = _clean(r["cod"])
        qte = _f(r["qte"], 0.0)
        pump_raw = (_f(r["val_pump"], 0.0) / qte) if qte and qte > 0 else _f(r["pump_avg"], 0.0)
        result.setdefault(cod, {"stock": 0.0, "pump": None, "details": [], "unite": ""})
        result[cod]["stock"] = qte
        result[cod]["pump"] = (pump_raw / PUMP_DIVISOR) if pump_raw is not None else None

    # Détail par nature de stock / valeur article (facultatif : ignoré si colonnes absentes)
    try:
        rows = _run_in(
            cursor,
            """
            SELECT COD_ART AS cod, NAT_STOCK AS nat, VAL_ART AS val,
                   SUM(CAST(ISNULL(QTE_SURSTK, 0) AS FLOAT)) AS qte
            FROM STOCK
            WHERE COD_ART IN ({in_clause})
            GROUP BY COD_ART, NAT_STOCK, VAL_ART
            """,
            cods,
        )
        for r in rows:
            cod = _clean(r["cod"])
            if cod in result:
                result[cod]["details"].append(
                    {"nat_stock": _clean(r["nat"]), "val_art": _clean(r["val"]), "qte": _f(r["qte"], 0.0)}
                )
    except Exception as exc:  # pragma: no cover
        logger.warning("bc_analytics: détail STOCK indisponible: %s", exc)

    # Unité + libellé article
    try:
        rows = _run_in(
            cursor,
            """
            SELECT a.COD_ART AS cod, CAST(a.LIB_ART AS VARCHAR(MAX)) AS lib, u.LIB_UM AS lib_um
            FROM ARTICLE a
            LEFT JOIN T_UNITES u ON a.UNITE_MES = u.UNITE_MES
            WHERE a.COD_ART IN ({in_clause})
            """,
            cods,
        )
        for r in rows:
            cod = _clean(r["cod"])
            if cod in result:
                result[cod]["unite"] = _clean(r.get("lib_um"))
                result[cod]["lib_art"] = _clean(r.get("lib"))
    except Exception as exc:  # pragma: no cover
        logger.warning("bc_analytics: unités indisponibles: %s", exc)
    return result


def _conso_map(cursor, cods):
    """Consommation moyenne mensuelle (Etat_b2) sur les CONSO_MOIS derniers mois."""
    out = {}
    if not cods:
        return out
    since = date.today() - timedelta(days=int(CONSO_MOIS * 30.4375))
    try:
        rows = _run_in(
            cursor,
            """
            SELECT cod_art AS cod, SUM(CAST(ISNULL(qte_mvt, 0) AS FLOAT)) AS qte
            FROM Etat_b2
            WHERE cod_art IN ({in_clause}) AND date_b >= %s
            GROUP BY cod_art
            """,
            cods,
            after=[since],
        )
        for r in rows:
            out[_clean(r["cod"])] = (_f(r["qte"], 0.0) or 0.0) / float(CONSO_MOIS)
    except Exception as exc:  # pragma: no cover
        logger.warning("bc_analytics: consommation indisponible: %s", exc)
    return out


def _stock_view(cod, stock_info, conso):
    s = stock_info.get(cod, {})
    stock = s.get("stock", 0.0)
    pump = s.get("pump")
    couverture = (stock / conso) if (conso and conso > 0) else None
    niveau = _niveau_stock(stock, couverture, conso)
    return {
        "stock": stock,
        "pump": pump,
        "valeur_stock": (stock * pump) if (pump is not None and stock) else None,
        "conso_mensuelle": conso,
        "couverture_mois": couverture,
        "niveau": niveau,
        "unite": s.get("unite", ""),
        "details": s.get("details", []),
    }


def _taux_maps(num_com):
    """Taux de change saisis localement dans l'onglet État B1 (EtatB1View.taux_change)."""
    per_art, global_taux = {}, None
    try:
        from django.db.models import Avg
        from .models import EtatB1View

        base = EtatB1View.objects.filter(doc_ref=num_com, taux_change__isnull=False, taux_change__gt=0)
        for row in base.values("cod_art").annotate(t=Avg("taux_change")):
            per_art[_clean(row["cod_art"])] = _f(row["t"])
        global_taux = _f(base.aggregate(t=Avg("taux_change"))["t"])
    except Exception as exc:  # pragma: no cover
        logger.warning("bc_analytics: taux de change indisponibles: %s", exc)
    return per_art, global_taux


# ---------------------------------------------------------------------------
#  Calcul principal des statistiques
# ---------------------------------------------------------------------------
def _compute_stats(num_com):
    with connections["sql_server"].cursor() as cursor:
        cursor.execute(
            """
            SELECT c.NUMERO_COM, c.DAT_COM, c.CODE_FOURN, f.LIB_FOURN, c.COD_DEVISE,
                   d.LIB_DEVISE, c.TTC, c.FOB, c.FRET
            FROM COMMANDE c
            LEFT JOIN fourniss f ON c.CODE_FOURN = f.CODE_FOURN
            LEFT JOIN DEVISE d ON c.COD_DEVISE = d.COD_DEVISE
            WHERE c.NUMERO_COM = %s
            """,
            [num_com],
        )
        head_rows = _dicts(cursor)
        if not head_rows:
            raise LookupError("Bon de commande introuvable: %s" % num_com)
        head = head_rows[0]
        local_cur = _is_local_currency(head.get("lib_devise"))

        # --- lignes de commande regroupées par COD_ART -----------------------
        cursor.execute(
            """
            SELECT ITEM, COD_ART, LIB_ART, UNITE_MES, QTE, PRIX_UNIT, ISNULL(remise, 0) AS remise
            FROM LIGNECOM
            WHERE NUMERO_COM = %s AND COD_ART IS NOT NULL
            ORDER BY RANG
            """,
            [num_com],
        )
        lignes = {}
        for r in _dicts(cursor):
            cod = _clean(r["cod_art"])
            if not cod:
                continue
            qte = _f(r["qte"], 0.0) or 0.0
            prix = _f(r["prix_unit"], 0.0) or 0.0
            rem = _f(r["remise"], 0.0) or 0.0
            g = lignes.setdefault(cod, {"items": [], "lib": _clean(r["lib_art"]), "um": _clean(r["unite_mes"]),
                                        "qte": 0.0, "ht": 0.0, "remise": 0.0})
            g["items"].append(_clean(r["item"]))
            g["qte"] += qte
            g["ht"] += qte * prix
            g["remise"] += rem

        cods = list(lignes.keys())
        # articles reçus mais absents des lignes (cas rare)
        extra = [c for c in _codes_of_bc(cursor, num_com) if c not in lignes]
        all_cods = cods + extra

        # --- réceptions B1 de ce bon ----------------------------------------
        receptions = {}
        for r in _run_in(
            cursor,
            """
            SELECT cod_art AS cod, COUNT(*) AS nb,
                   SUM(CAST(ISNULL(qte_mvt, 0) AS FLOAT)) AS qte,
                   SUM(CAST(ISNULL(valeur_tot, 0) AS FLOAT)) AS val,
                   MIN(date_b) AS d1, MAX(date_b) AS d2
            FROM Etat_b1
            WHERE doc_ref = %s AND cod_art IN ({in_clause})
            GROUP BY cod_art
            """,
            all_cods,
            before=[num_com],
        ):
            receptions[_clean(r["cod"])] = r

        # --- historique d'achat (tous les bons) -------------------------------
        history = {}
        for r in _run_in(
            cursor,
            """
            SELECT cod_art AS cod, doc_ref AS doc, MAX(date_b) AS d,
                   SUM(CAST(qte_mvt AS FLOAT)) AS q, SUM(CAST(valeur_tot AS FLOAT)) AS v
            FROM Etat_b1
            WHERE cod_art IN ({in_clause}) AND qte_mvt > 0 AND valeur_tot IS NOT NULL
            GROUP BY cod_art, doc_ref
            """,
            all_cods,
        ):
            q, v = _f(r["q"], 0.0), _f(r["v"], 0.0)
            if not q or q <= 0:
                continue
            history.setdefault(_clean(r["cod"]), []).append(
                {"doc": _clean(r["doc"]), "date": _iso(r["d"]), "qte": q, "valeur": v, "pu": v / q}
            )
        for lst in history.values():
            lst.sort(key=lambda h: h["date"] or "")

        stock_info = _stock_map(cursor, all_cods)
        conso = _conso_map(cursor, all_cods)

    taux_art, taux_global = _taux_maps(num_com)

    rows = []
    tot = {"valeur_cmd": 0.0, "valeur_rec": 0.0, "surcout": 0.0, "valeur_stock": 0.0,
           "nb_complets": 0, "nb_alertes": 0, "nb_sans_taux": 0, "nb_recus": 0}

    for cod in all_cods:
        L = lignes.get(cod, {"items": [], "lib": "", "um": "", "qte": 0.0, "ht": 0.0, "remise": 0.0})
        rec = receptions.get(cod)
        qte_cmd = L["qte"]
        qte_rec = _f(rec["qte"], 0.0) if rec else 0.0
        val_rec = _f(rec["val"], 0.0) if rec else 0.0

        pu_cmd_net = ((L["ht"] - L["remise"]) / qte_cmd) if qte_cmd else None
        if local_cur:
            taux = 1.0
        else:
            taux = taux_art.get(cod) or taux_global
        pu_cmd_dzd = (pu_cmd_net * taux) if (pu_cmd_net is not None and taux) else None
        if not local_cur and not taux:
            tot["nb_sans_taux"] += 1

        pu_reel = (val_rec / qte_rec) if qte_rec and qte_rec > 0 else None

        # historique hors bon courant
        hist_all = history.get(cod, [])
        others = [h for h in hist_all if h["doc"] != num_com]
        ref_date = _iso(rec["d1"]) if rec else None
        before_ref = [h for h in others if ref_date is None or (h["date"] or "") <= ref_date]
        prev = before_ref[-1] if before_ref else (others[-1] if others else None)
        sum_q = sum(h["qte"] for h in others)
        hist_avg = (sum(h["valeur"] for h in others) / sum_q) if sum_q else None
        hist_min = min((h["pu"] for h in others), default=None)
        hist_max = max((h["pu"] for h in others), default=None)

        sv = _stock_view(cod, stock_info, conso.get(cod))
        ecart_cmd = _pct(pu_reel, pu_cmd_dzd)
        ecart_hist = _pct(pu_reel, hist_avg)
        ecart_last = _pct(pu_reel, prev["pu"] if prev else None)
        ecart_pump = _pct(pu_reel, sv["pump"])
        surcout = ((pu_reel - hist_avg) * qte_rec) if (pu_reel is not None and hist_avg is not None) else None

        prix_v = _verdict_prix(ecart_hist)
        verdict = _verdict_global(qte_rec, prix_v, sv["niveau"])

        valeur_cmd = (qte_cmd * pu_cmd_dzd) if pu_cmd_dzd is not None else None
        if valeur_cmd is not None:
            tot["valeur_cmd"] += valeur_cmd
        tot["valeur_rec"] += val_rec
        if surcout is not None:
            tot["surcout"] += surcout
        if sv["valeur_stock"] is not None:
            tot["valeur_stock"] += sv["valeur_stock"]
        if qte_rec:
            tot["nb_recus"] += 1
        if qte_cmd and qte_rec >= qte_cmd:
            tot["nb_complets"] += 1
        if verdict["code"] in ("non_rentable", "surveiller"):
            tot["nb_alertes"] += 1

        rows.append({
            "cod_art": cod,
            "fiche_url": _fiche_url(cod),
            "items": L["items"],
            "lib_art": L["lib"] or stock_info.get(cod, {}).get("lib_art", ""),
            "unite_cmd": L["um"],
            "unite_stock": sv["unite"],
            "qte_cmd": qte_cmd,
            "qte_rec": qte_rec,
            "taux_reception": (qte_rec / qte_cmd * 100.0) if qte_cmd else None,
            "nb_bons_b1": int(rec["nb"]) if rec else 0,
            "date_reception_1": _iso(rec["d1"]) if rec else None,
            "date_reception_2": _iso(rec["d2"]) if rec else None,
            "pu_cmd_devise": pu_cmd_net,
            "taux_change": taux,
            "pu_cmd_dzd": pu_cmd_dzd,
            "pu_reel": pu_reel,
            "ecart_cmd_pct": ecart_cmd,
            "coef_approche": (pu_reel / pu_cmd_dzd) if (pu_reel is not None and pu_cmd_dzd) else None,
            "hist": {"n": len(others), "avg": hist_avg, "min": hist_min, "max": hist_max,
                     "last": prev["pu"] if prev else None,
                     "last_doc": prev["doc"] if prev else None,
                     "last_date": prev["date"] if prev else None},
            "ecart_hist_pct": ecart_hist,
            "ecart_last_pct": ecart_last,
            "pump": sv["pump"],
            "ecart_pump_pct": ecart_pump,
            "stock": sv["stock"],
            "valeur_stock": sv["valeur_stock"],
            "conso_mensuelle": sv["conso_mensuelle"],
            "couverture_mois": sv["couverture_mois"],
            "niveau_stock": sv["niveau"],
            "stock_details": sv["details"],
            "valeur_cmd_dzd": valeur_cmd,
            "valeur_rec": val_rec,
            "surcout": surcout,
            "verdict_prix": prix_v,
            "verdict": verdict,
            "history": [dict(h, current=(h["doc"] == num_com)) for h in hist_all],
        })

    nb = len(rows)
    return {
        "bon": {
            "num_com": head.get("numero_com"),
            "date": _iso(head.get("dat_com")),
            "code_fourn": _clean(head.get("code_fourn")),
            "fournisseur": _clean(head.get("lib_fourn")),
            "devise": _clean(head.get("lib_devise")) or "DINARS",
            "devise_locale": local_cur,
            "ttc": _f(head.get("ttc")),
            "taux_global": taux_global,
        },
        "kpis": {
            "nb_articles": nb,
            "nb_recus": tot["nb_recus"],
            "nb_complets": tot["nb_complets"],
            "valeur_cmd_dzd": tot["valeur_cmd"],
            "valeur_rec_dzd": tot["valeur_rec"],
            "impact_prix_vs_hist": tot["surcout"],
            "valeur_stock_restant": tot["valeur_stock"],
            "nb_alertes": tot["nb_alertes"],
            "nb_sans_taux": tot["nb_sans_taux"],
            "taux_reception_articles": (tot["nb_complets"] / nb * 100.0) if nb else None,
        },
        "seuils": {
            "prix_cher": PRIX_CHER_PCT, "prix_eleve": PRIX_ELEVE_PCT, "prix_bas": PRIX_BAS_PCT,
            "couv_critique": COUV_CRITIQUE_MOIS, "couv_faible": COUV_FAIBLE_MOIS, "couv_sur": COUV_SUR_MOIS,
            "conso_mois": CONSO_MOIS,
        },
        "rows": rows,
    }


# ---------------------------------------------------------------------------
#  Vues
# ---------------------------------------------------------------------------
@login_required
def api_bc_stock(request):
    """Stock restant pour chaque COD_ART lié à un bon de commande (utilisé par l'onglet État B1)."""
    num_com = (request.GET.get("num_com") or "").strip()
    if not num_com:
        return JsonResponse({"error": "N° BC manquant"}, status=400)
    try:
        with connections["sql_server"].cursor() as cursor:
            cods = _codes_of_bc(cursor, num_com)
            stock_info = _stock_map(cursor, cods)
            conso = _conso_map(cursor, cods)
        items = {}
        for cod in cods:
            sv = _stock_view(cod, stock_info, conso.get(cod))
            sv["fiche_url"] = _fiche_url(cod)
            items[cod] = sv
        return JsonResponse({"num_com": num_com, "items": items})
    except Exception:
        logger.exception("api_bc_stock error")
        return JsonResponse({"error": "Erreur interne du serveur"}, status=500)


@login_required
def api_bc_stats_prix(request):
    num_com = (request.GET.get("num_com") or "").strip()
    if not num_com:
        return JsonResponse({"error": "N° BC manquant"}, status=400)
    try:
        return JsonResponse(_compute_stats(num_com))
    except LookupError as exc:
        return JsonResponse({"error": str(exc)}, status=404)
    except Exception:
        logger.exception("api_bc_stats_prix error")
        return JsonResponse({"error": "Erreur interne du serveur"}, status=500)


@login_required
def bc_stats_prix_view(request):
    return render(request, "core/bc_stats_prix.html", {"num_com": (request.GET.get("num_com") or "").strip()})
