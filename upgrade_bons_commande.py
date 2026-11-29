#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
===============================================================================
 upgrade_bons_commande.py  -  Petro_dashboard  /core/bons-commande/
===============================================================================
 Ce script applique, en une seule commande, les évolutions suivantes :

  1. État B1  : nouvelle colonne « STOCK RESTANT » pour chaque COD_ART
                (stock réel, PUMP, couverture en mois, niveau coloré).
  2. COD_ART  : devient un lien cliquable vers la fiche de l'article
                (articles:article_caracteristiques_with_cod) dans
                  - l'onglet État B1
                  - l'onglet Comparaison Commande / Réception
                  - le tableau des lignes du bon de commande
  3. Statistiques « P réel » : nouvelle page /core/bons-commande/stats-prix/
                (prix unitaire réel reçu vs prix commandé, vs historique
                 d'achat, vs PUMP, coefficient d'approche, impact financier,
                 couverture de stock, verdict de rentabilité par article).
  4. Nouveaux endpoints JSON + routes + vues + gabarits.

 Utilisation (depuis la racine du projet, là où se trouve manage.py) :

     python upgrade_bons_commande.py              # applique les évolutions
     python upgrade_bons_commande.py --dry-run    # simule sans rien écrire
     python upgrade_bons_commande.py --restore    # annule (dernière sauvegarde)
     python upgrade_bons_commande.py --root C:\\Petro_dashboard

 Sécurité :
   * Une sauvegarde de chaque fichier modifié est créée dans
     _backup_bc_upgrade/<date-heure>/ avant toute modification.
   * Le script est idempotent : on peut le relancer sans dupliquer le code.
   * Si un fichier Python modifié ne compile plus, tout est restauré.
===============================================================================
"""
import argparse
import datetime
import json
import os
import py_compile
import re
import shutil
import subprocess
import sys

BACKUP_ROOT = "_backup_bc_upgrade"

# =============================================================================
#  1) core/bc_analytics.py  (nouvelles vues / APIs)
# =============================================================================
MODULE_PY = r'''# -*- coding: utf-8 -*-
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
    return lib.startswith("DINAR") or lib in ("DZD", "DA")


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
'''

# =============================================================================
#  2) templates/core/bc_stats_prix.html
# =============================================================================
TEMPLATE_STATS = r'''{% extends "base.html" %}
{% load i18n %}
{% block title %}Statistiques prix réels - Bon de commande{% endblock %}
{% block extra_css %}
<style>
.bcs-kpi { border-left: 4px solid var(--bs-primary); }
.bcs-kpi .value { font-size: 1.35rem; font-weight: 700; }
.bcs-kpi .label { font-size: .75rem; text-transform: uppercase; letter-spacing: .04em; color: #6c757d; }
#bcsTable thead th { white-space: nowrap; font-size: .78rem; }
#bcsTable td { font-size: .85rem; vertical-align: middle; }
#bcsTable tbody tr { cursor: pointer; }
#bcsTable tbody tr.selected { outline: 2px solid var(--bs-primary); outline-offset: -2px; background: #eef5ff; }
.bcs-chart-box { position: relative; height: 320px; }
</style>
{% endblock %}

{% block content %}
<div class="container-fluid p-4">
  <div class="d-flex flex-wrap justify-content-between align-items-center mb-3 gap-2">
    <h4 class="mb-0"><i class="bi bi-graph-up-arrow text-success"></i> Statistiques prix réels
      <small class="text-muted fs-6">— rentabilité des achats par bon de commande</small></h4>
    <a class="btn btn-outline-secondary btn-sm" href="{% url 'core:bons_commande' %}"><i class="bi bi-arrow-left"></i> Bons de commande</a>
  </div>

  <div class="card mb-3">
    <div class="card-body">
      <form id="bcsForm" class="row g-2 align-items-end">
        <div class="col-md-4">
          <label class="form-label mb-1" for="bcsNum">N° Bon de commande</label>
          <input type="text" class="form-control" id="bcsNum" list="bcsNumList" autocomplete="off"
                 placeholder="Saisir le N° du bon…" value="{{ num_com|default:'' }}">
          <datalist id="bcsNumList"></datalist>
        </div>
        <div class="col-auto">
          <button class="btn btn-primary" type="submit"><i class="bi bi-search"></i> Analyser</button>
        </div>
        <div class="col-auto ms-auto d-flex gap-2" id="bcsTools" style="display:none!important">
          <button type="button" class="btn btn-outline-success" id="bcsCsv"><i class="bi bi-filetype-csv"></i> Export CSV</button>
          <button type="button" class="btn btn-outline-secondary" onclick="window.print()"><i class="bi bi-printer"></i> Imprimer</button>
        </div>
      </form>
    </div>
  </div>

  <div id="bcsAlert"></div>
  <div id="bcsLoading" class="text-center py-5 d-none">
    <div class="spinner-border text-primary" role="status"></div>
    <div class="mt-2 text-muted">Calcul des statistiques…</div>
  </div>

  <div id="bcsContent" class="d-none">
    <div class="card mb-3">
      <div class="card-body py-2 d-flex flex-wrap gap-4 small" id="bcsHead"></div>
    </div>

    <div class="row g-3 mb-3" id="bcsKpis"></div>

    <div class="row g-3 mb-3">
      <div class="col-lg-7">
        <div class="card h-100"><div class="card-header fw-semibold">Comparaison des prix unitaires (DZD) par article</div>
          <div class="card-body"><div class="bcs-chart-box"><canvas id="bcsChartPrix"></canvas></div></div></div>
      </div>
      <div class="col-lg-5">
        <div class="card h-100"><div class="card-header fw-semibold d-flex justify-content-between">
            <span>Évolution du prix d'achat : <span id="bcsSelTitle" class="text-primary">—</span></span>
            <a id="bcsSelLink" href="#" target="_blank" class="small d-none"><i class="bi bi-box-arrow-up-right"></i> Fiche article</a></div>
          <div class="card-body">
            <div class="bcs-chart-box" style="height:240px"><canvas id="bcsChartHist"></canvas></div>
            <div id="bcsSelInfo" class="small text-muted mt-2">Cliquez sur une ligne du tableau pour voir l'historique.</div>
          </div></div>
      </div>
    </div>

    <div class="card mb-3">
      <div class="card-header d-flex flex-wrap gap-2 justify-content-between align-items-center">
        <span class="fw-semibold">Détail par article</span>
        <div class="d-flex gap-2">
          <input type="search" id="bcsFilter" class="form-control form-control-sm" placeholder="Filtrer (code, libellé)…" style="width:220px">
          <select id="bcsVerdictFilter" class="form-select form-select-sm" style="width:170px">
            <option value="">Tous les verdicts</option>
            <option value="rentable">Rentable</option>
            <option value="surveiller">À surveiller</option>
            <option value="non_rentable">Non rentable</option>
            <option value="attente">En attente</option>
          </select>
        </div>
      </div>
      <div class="table-responsive">
        <table class="table table-hover table-sm mb-0" id="bcsTable">
          <thead class="table-dark">
            <tr>
              <th>COD_ART</th><th>Libellé</th>
              <th class="text-end">Qté cmd</th><th class="text-end">Qté reçue</th><th class="text-end">% récep.</th>
              <th class="text-end">PU cmd (DZD)</th><th class="text-end">PU réel</th><th class="text-end">Écart / cmd</th>
              <th class="text-end">PU moy. hist.</th><th class="text-end">Écart / hist.</th>
              <th class="text-end">PUMP</th><th class="text-end">Stock restant</th><th class="text-end">Couv. (mois)</th>
              <th>Verdict</th>
            </tr>
          </thead>
          <tbody id="bcsBody"></tbody>
        </table>
      </div>
    </div>

    <div class="card mb-4">
      <div class="card-body small text-muted" id="bcsLegend"></div>
    </div>
  </div>
</div>
{% endblock %}

{% block extra_js %}
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>
<script>
(function () {
  const API = "{% url 'core:bc_api_stats_prix' %}";
  const LIST_API = "{% url 'core:bons_commande_ajax' %}";
  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
  const nf = (n, d = 2) => (n == null || isNaN(n)) ? '—' : Number(n).toLocaleString('fr-FR', {minimumFractionDigits: d, maximumFractionDigits: d});
  const pct = (n) => (n == null || isNaN(n)) ? '—' : ((n > 0 ? '+' : '') + nf(n, 1) + ' %');
  const pctCls = (n) => n == null ? 'text-muted' : (n > 5 ? 'text-danger fw-semibold' : (n < -5 ? 'text-success fw-semibold' : ''));
  const badge = (v) => '<span class="badge bg-' + v.color + (v.color === 'warning' || v.color === 'info' ? ' text-dark' : '') + '">' + esc(v.label) + '</span>';

  let state = null, chartPrix = null, chartHist = null, selected = null;

  function showAlert(msg, type) {
    $('bcsAlert').innerHTML = msg ? '<div class="alert alert-' + (type || 'danger') + '">' + msg + '</div>' : '';
  }

  async function load(num) {
    num = (num || '').trim();
    if (!num) { showAlert('Veuillez saisir un N° de bon de commande.', 'warning'); return; }
    showAlert('');
    $('bcsContent').classList.add('d-none');
    $('bcsLoading').classList.remove('d-none');
    try {
      const r = await fetch(API + '?num_com=' + encodeURIComponent(num));
      const data = await r.json();
      if (!r.ok || data.error) throw new Error(data.error || 'Erreur serveur');
      state = data; selected = null;
      history.replaceState(null, '', '?num_com=' + encodeURIComponent(num));
      render();
    } catch (e) {
      showAlert('<i class="bi bi-exclamation-triangle"></i> ' + esc(e.message));
    } finally {
      $('bcsLoading').classList.add('d-none');
    }
  }

  function kpi(label, value, color, sub) {
    return '<div class="col-6 col-md-4 col-xl-2"><div class="card bcs-kpi h-100" style="border-left-color:var(--bs-' + color + ')">' +
      '<div class="card-body py-2"><div class="label">' + label + '</div><div class="value">' + value + '</div>' +
      (sub ? '<div class="small text-muted">' + sub + '</div>' : '') + '</div></div></div>';
  }

  function render() {
    const b = state.bon, k = state.kpis;
    $('bcsContent').classList.remove('d-none');
    $('bcsTools').style.removeProperty('display');
    $('bcsTools').style.setProperty('display', 'flex', 'important');
    $('bcsHead').innerHTML =
      '<div><b>N° :</b> ' + esc(b.num_com) + '</div><div><b>Date :</b> ' + esc(b.date || '-') + '</div>' +
      '<div><b>Fournisseur :</b> ' + esc(b.fournisseur || '-') + ' (' + esc(b.code_fourn) + ')</div>' +
      '<div><b>Devise :</b> ' + esc(b.devise) + '</div><div><b>TTC :</b> ' + nf(b.ttc, 2) + '</div>';

    const impact = k.impact_prix_vs_hist;
    $('bcsKpis').innerHTML =
      kpi('Articles', k.nb_articles, 'primary', k.nb_recus + ' avec réception') +
      kpi('Valeur commandée (DZD)', nf(k.valeur_cmd_dzd, 0), 'secondary') +
      kpi('Valeur reçue réelle (DZD)', nf(k.valeur_rec_dzd, 0), 'info') +
      kpi('Impact prix vs historique', (impact > 0 ? '+' : '') + nf(impact, 0), impact > 0 ? 'danger' : 'success', impact > 0 ? 'surcoût (DZD)' : 'économie (DZD)') +
      kpi('Valeur stock restant', nf(k.valeur_stock_restant, 0), 'warning', 'au PUMP actuel') +
      kpi('Articles à surveiller', k.nb_alertes, k.nb_alertes ? 'danger' : 'success', nf(k.taux_reception_articles, 0) + ' % totalement reçus');

    let warn = '';
    if (!b.devise_locale && k.nb_sans_taux > 0) {
      warn = '<i class="bi bi-exclamation-triangle"></i> Devise étrangère (' + esc(b.devise) + ') : ' + k.nb_sans_taux +
        ' article(s) sans taux de change. Renseignez « Taux Change » dans l\'onglet État B1 pour obtenir les écarts vs commande.';
    }
    showAlert(warn, 'warning');

    renderTable();
    drawPrixChart();
    selectArticle(state.rows.length ? state.rows[0].cod_art : null);
    const s = state.seuils;
    $('bcsLegend').innerHTML =
      '<b>Méthode.</b> <b>PU réel</b> = Σ valeur_tot / Σ qte_mvt des B1 du bon (coût réel en DZD). ' +
      '<b>PU cmd (DZD)</b> = (Σ qte×prix − remise) / qte × taux de change. ' +
      '<b>Historique</b> = prix moyen pondéré de tous les autres bons d\'achat de l\'article. ' +
      '<b>Impact</b> = (PU réel − PU historique) × qte reçue. ' +
      '<b>Couverture</b> = stock restant / consommation mensuelle moyenne (Etat_b2, ' + s.conso_mois + ' derniers mois). ' +
      'Prix « Cher » si &gt; +' + s.prix_cher + ' % ; « Sur-stock » si couverture &gt; ' + s.couv_sur + ' mois ; ' +
      '« Non rentable » = prix cher <u>et</u> sur-stock.';
  }

  function filteredRows() {
    const q = $('bcsFilter').value.trim().toLowerCase();
    const v = $('bcsVerdictFilter').value;
    return state.rows.filter((r) =>
      (!q || (r.cod_art + ' ' + (r.lib_art || '')).toLowerCase().includes(q)) && (!v || r.verdict.code === v));
  }

  function renderTable() {
    const rows = filteredRows();
    $('bcsBody').innerHTML = rows.length ? rows.map((r) => {
      const tr = r.taux_reception;
      return '<tr data-cod="' + esc(r.cod_art) + '" class="' + (selected === r.cod_art ? 'selected' : '') + '">' +
        '<td><a href="' + esc(r.fiche_url) + '" target="_blank" class="fw-semibold text-decoration-none" title="Ouvrir la fiche de l\'article">' +
        '<i class="bi bi-box-arrow-up-right small"></i> ' + esc(r.cod_art) + '</a></td>' +
        '<td>' + esc(r.lib_art || '-') + '</td>' +
        '<td class="text-end">' + nf(r.qte_cmd, 2) + '</td>' +
        '<td class="text-end">' + nf(r.qte_rec, 2) + '</td>' +
        '<td class="text-end ' + (tr != null && tr >= 100 ? 'text-success' : (tr ? 'text-warning' : 'text-danger')) + '">' + (tr == null ? '—' : nf(tr, 0) + ' %') + '</td>' +
        '<td class="text-end">' + nf(r.pu_cmd_dzd, 3) + '</td>' +
        '<td class="text-end fw-semibold">' + nf(r.pu_reel, 3) + '</td>' +
        '<td class="text-end ' + pctCls(r.ecart_cmd_pct) + '">' + pct(r.ecart_cmd_pct) + '</td>' +
        '<td class="text-end" title="' + (r.hist.n || 0) + ' achat(s) antérieur(s)">' + nf(r.hist.avg, 3) + '</td>' +
        '<td class="text-end ' + pctCls(r.ecart_hist_pct) + '">' + pct(r.ecart_hist_pct) + '</td>' +
        '<td class="text-end">' + nf(r.pump, 3) + '</td>' +
        '<td class="text-end"><span class="badge bg-' + r.niveau_stock.color + (r.niveau_stock.color === 'warning' || r.niveau_stock.color === 'info' ? ' text-dark' : '') +
        '" title="' + esc(r.niveau_stock.label) + '">' + nf(r.stock, 2) + '</span> <small class="text-muted">' + esc(r.unite_stock || '') + '</small></td>' +
        '<td class="text-end">' + nf(r.couverture_mois, 1) + '</td>' +
        '<td title="' + esc(r.verdict.reason) + '">' + badge(r.verdict) + '</td></tr>';
    }).join('') : '<tr><td colspan="14" class="text-center text-muted py-3">Aucun article</td></tr>';
    document.querySelectorAll('#bcsBody tr[data-cod]').forEach((tr) => {
      tr.addEventListener('click', (ev) => { if (ev.target.closest('a')) return; selectArticle(tr.dataset.cod); });
    });
  }

  function drawPrixChart() {
    const rows = state.rows.filter((r) => r.pu_reel != null || r.pu_cmd_dzd != null).slice(0, 30);
    const ds = (label, key, color, getter) => ({label: label, data: rows.map(getter), backgroundColor: color});
    if (chartPrix) chartPrix.destroy();
    chartPrix = new Chart($('bcsChartPrix'), {
      type: 'bar',
      data: {
        labels: rows.map((r) => r.cod_art),
        datasets: [
          ds('PU commandé (DZD)', 'c', 'rgba(108,117,125,.75)', (r) => r.pu_cmd_dzd),
          ds('PU réel reçu', 'r', 'rgba(25,135,84,.85)', (r) => r.pu_reel),
          ds('PU moyen historique', 'h', 'rgba(13,110,253,.75)', (r) => r.hist.avg),
          ds('PUMP actuel', 'p', 'rgba(255,193,7,.85)', (r) => r.pump)
        ]
      },
      options: {responsive: true, maintainAspectRatio: false, interaction: {mode: 'index', intersect: false},
        onClick: (evt, els) => { if (els.length) selectArticle(rows[els[0].index].cod_art); },
        scales: {y: {beginAtZero: true}}}
    });
  }

  function selectArticle(cod) {
    selected = cod;
    document.querySelectorAll('#bcsBody tr[data-cod]').forEach((tr) => tr.classList.toggle('selected', tr.dataset.cod === cod));
    const r = state.rows.find((x) => x.cod_art === cod);
    if (chartHist) { chartHist.destroy(); chartHist = null; }
    if (!r) { $('bcsSelTitle').textContent = '—'; $('bcsSelLink').classList.add('d-none'); return; }
    $('bcsSelTitle').textContent = r.cod_art;
    $('bcsSelLink').href = r.fiche_url; $('bcsSelLink').classList.remove('d-none');
    const h = r.history;
    const labels = h.map((x) => (x.date || '') + ' · ' + x.doc);
    chartHist = new Chart($('bcsChartHist'), {
      type: 'line',
      data: {
        labels: labels,
        datasets: [
          {label: 'PU réel (DZD)', data: h.map((x) => x.pu), borderColor: 'rgba(13,110,253,1)', backgroundColor: 'rgba(13,110,253,.15)', tension: .2,
            pointRadius: h.map((x) => x.current ? 7 : 3), pointBackgroundColor: h.map((x) => x.current ? '#dc3545' : '#0d6efd')},
          {label: 'PUMP', data: h.map(() => r.pump), borderColor: 'rgba(255,193,7,1)', borderDash: [6, 4], pointRadius: 0},
          {label: 'Moyenne hist.', data: h.map(() => r.hist.avg), borderColor: 'rgba(25,135,84,1)', borderDash: [2, 3], pointRadius: 0}
        ]
      },
      options: {responsive: true, maintainAspectRatio: false, plugins: {legend: {labels: {boxWidth: 12}}},
        scales: {x: {ticks: {display: false}}}}
    });
    const det = (r.stock_details || []).map((d) => 'Nat. ' + esc(d.nat_stock || '-') + (d.val_art ? '/' + esc(d.val_art) : '') + ' : <b>' + nf(d.qte, 2) + '</b>').join(' &nbsp;|&nbsp; ');
    $('bcsSelInfo').innerHTML =
      '<div class="text-body">' + esc(r.lib_art || '') + '</div>' +
      '<div>Point rouge = ce bon. Achats antérieurs : <b>' + r.hist.n + '</b> · min ' + nf(r.hist.min, 3) + ' · max ' + nf(r.hist.max, 3) +
      (r.hist.last ? ' · dernier ' + nf(r.hist.last, 3) + ' (' + esc(r.hist.last_doc || '') + ')' : '') + '</div>' +
      '<div>Coef. d\'approche (réel / cmd) : <b>' + nf(r.coef_approche, 3) + '</b> · Impact : <b class="' + (r.surcout > 0 ? 'text-danger' : 'text-success') + '">' + nf(r.surcout, 0) + ' DZD</b></div>' +
      '<div>Conso. moy. / mois : <b>' + nf(r.conso_mensuelle, 2) + '</b> · Valeur stock : <b>' + nf(r.valeur_stock, 0) + '</b></div>' +
      (det ? '<div>' + det + '</div>' : '');
  }

  function exportCsv() {
    const head = ['COD_ART', 'Libelle', 'Qte_cmd', 'Qte_recue', 'Pct_reception', 'PU_cmd_DZD', 'PU_reel', 'Ecart_cmd_pct', 'PU_moy_hist', 'Ecart_hist_pct', 'PUMP', 'Stock_restant', 'Couverture_mois', 'Impact_DZD', 'Verdict'];
    const q = (v) => '"' + String(v == null ? '' : v).replace(/"/g, '""') + '"';
    const lines = [head.join(';')].concat(filteredRows().map((r) => [r.cod_art, r.lib_art, r.qte_cmd, r.qte_rec, r.taux_reception, r.pu_cmd_dzd, r.pu_reel,
      r.ecart_cmd_pct, r.hist.avg, r.ecart_hist_pct, r.pump, r.stock, r.couverture_mois, r.surcout, r.verdict.label].map(q).join(';')));
    const blob = new Blob(['\ufeff' + lines.join('\n')], {type: 'text/csv;charset=utf-8'});
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob); a.download = 'stats_prix_' + state.bon.num_com + '.csv'; a.click();
  }

  $('bcsForm').addEventListener('submit', (e) => { e.preventDefault(); load($('bcsNum').value); });
  $('bcsFilter').addEventListener('input', () => state && renderTable());
  $('bcsVerdictFilter').addEventListener('change', () => state && renderTable());
  $('bcsCsv').addEventListener('click', () => state && exportCsv());

  let t = null;
  $('bcsNum').addEventListener('input', function () {
    clearTimeout(t);
    const v = this.value.trim();
    if (v.length < 2) return;
    t = setTimeout(async () => {
      try {
        const r = await fetch(LIST_API + '?draw=1&start=0&length=12&search[value]=' + encodeURIComponent(v));
        const d = await r.json();
        $('bcsNumList').innerHTML = (d.data || []).map((x) => '<option value="' + esc(x.NUMERO_COM) + '">' + esc(x.LIB_FOURN || '') + '</option>').join('');
      } catch (e) { /* ignoré */ }
    }, 250);
  });

  const initial = $('bcsNum').value.trim();
  if (initial) load(initial);
})();
</script>
{% endblock %}
'''

# =============================================================================
#  3) Bloc injecté à la fin de templates/core/bons_commande.html
# =============================================================================
INJECT_BEGIN = "<!-- BC-UPGRADE:BEGIN -->"
INJECT_END = "<!-- BC-UPGRADE:END -->"
TEMPLATE_INJECT = INJECT_BEGIN + r'''
<style>
.bc-art-link { text-decoration: none; font-weight: 600; }
.bc-art-link:hover { text-decoration: underline; }
.bc-stock-cell .badge { font-size: .8rem; min-width: 64px; }
</style>
<script>
(function () {
  const STOCK_URL = "{% url 'core:bc_api_stock' %}";
  const STATS_URL = "{% url 'core:bc_stats_prix' %}";
  const FICHE_URL = "{% url 'articles:article_caracteristiques_with_cod' %}";
  const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
  const nf = (n, d) => (n == null || isNaN(n)) ? '-' : Number(n).toLocaleString('fr-FR', {minimumFractionDigits: d, maximumFractionDigits: d});

  // Lien vers la fiche de l'article (utilisé par les gabarits patchés)
  window.bcFicheUrl = function (cod) { return FICHE_URL + '?cod_art=' + encodeURIComponent(cod); };
  window.bcArtLink = function (cod, label) {
    const c = (cod == null ? '' : String(cod)).trim();
    const text = (label == null || label === '') ? c : label;
    if (!c || c === '-') return esc(text) || '-';
    return '<a class="bc-art-link" href="' + window.bcFicheUrl(c) + '" target="_blank" rel="noopener" ' +
           'title="Ouvrir la fiche de l\'article ' + esc(c) + '">' + esc(text) + ' <i class="bi bi-box-arrow-up-right small"></i></a>';
  };

  const cache = {};
  function currentNumCom() {
    const el = document.getElementById('bonRefEtatB1');
    return el ? el.textContent.trim() : '';
  }
  function updateStatsButton() {
    const btn = document.getElementById('bcStatsPrixBtn');
    const num = currentNumCom();
    if (btn && num) btn.href = STATS_URL + '?num_com=' + encodeURIComponent(num);
  }
  function paint(items) {
    document.querySelectorAll('#etatB1Body .bc-stock-cell').forEach(function (td) {
      const info = items[td.dataset.cod];
      if (!info) { td.innerHTML = '<span class="text-muted">-</span>'; return; }
      const n = info.niveau || {color: 'secondary', label: ''};
      const tip = 'Niveau : ' + n.label +
        (info.pump != null ? ' | PUMP : ' + nf(info.pump, 3) : '') +
        (info.couverture_mois != null ? ' | Couverture : ' + nf(info.couverture_mois, 1) + ' mois' : '') +
        (info.valeur_stock != null ? ' | Valeur : ' + nf(info.valeur_stock, 0) : '') +
        (info.details && info.details.length ? ' | ' + info.details.map(function (d) { return 'Nat.' + (d.nat_stock || '-') + (d.val_art ? '/' + d.val_art : '') + ': ' + nf(d.qte, 2); }).join(', ') : '');
      td.innerHTML = '<span class="badge bg-' + n.color + (n.color === 'warning' || n.color === 'info' ? ' text-dark' : '') + '" title="' + esc(tip) + '">' + nf(info.stock, 2) + '</span>' +
        (info.unite ? '<div class="small text-muted">' + esc(info.unite) + '</div>' : '');
    });
  }
  function fillStock() {
    const num = currentNumCom();
    updateStatsButton();
    if (!num) return;
    if (cache[num]) { paint(cache[num]); return; }
    fetch(STOCK_URL + '?num_com=' + encodeURIComponent(num))
      .then(function (r) { return r.json(); })
      .then(function (d) { cache[num] = d.items || {}; paint(cache[num]); })
      .catch(function () {
        document.querySelectorAll('#etatB1Body .bc-stock-cell').forEach(function (td) { td.innerHTML = '<span class="text-danger small">Erreur</span>'; });
      });
  }
  document.addEventListener('DOMContentLoaded', function () {
    const body = document.getElementById('etatB1Body');
    if (body) {
      new MutationObserver(function () { setTimeout(fillStock, 0); }).observe(body, {childList: true});
    }
    const tab = document.getElementById('etatB1-tab');
    if (tab) tab.addEventListener('shown.bs.tab', function () { setTimeout(fillStock, 150); });
    const sync = document.getElementById('syncEtatB1Btn');
    if (sync) sync.addEventListener('click', function () { const n = currentNumCom(); if (n) delete cache[n]; });
  });
})();
</script>
''' + INJECT_END + "\n"

URLS_BEGIN = "    # BC-UPGRADE:BEGIN"
URLS_END = "    # BC-UPGRADE:END"
URLS_BLOCK = (
    URLS_BEGIN + "\n"
    "    path('bons-commande/stats-prix/', bc_analytics.bc_stats_prix_view, name='bc_stats_prix'),\n"
    "    path('api/bc/stock/', bc_analytics.api_bc_stock, name='bc_api_stock'),\n"
    "    path('api/bc/stats-prix/', bc_analytics.api_bc_stats_prix, name='bc_api_stats_prix'),\n"
    + URLS_END + "\n"
)


# =============================================================================
#  Moteur de patch
# =============================================================================
class Report(object):
    def __init__(self):
        self.lines = []
        self.errors = 0

    def ok(self, msg):
        self.lines.append("  [OK]    " + msg)

    def skip(self, msg):
        self.lines.append("  [DEJA]  " + msg)

    def warn(self, msg):
        self.errors += 1
        self.lines.append("  [ATTN]  " + msg)


def read_text(path):
    with open(path, "rb") as fh:
        raw = fh.read()
    text = raw.decode("utf-8")
    crlf = "\r\n" in text
    return text.replace("\r\n", "\n"), crlf


def write_text(path, text, crlf):
    if crlf:
        text = text.replace("\n", "\r\n")
    with open(path, "wb") as fh:
        fh.write(text.encode("utf-8"))


def patch_urls(text, rep):
    if "BC-UPGRADE:BEGIN" in text:
        text = re.sub(re.escape(URLS_BEGIN) + r".*?" + re.escape(URLS_END) + r"\n", lambda m: URLS_BLOCK, text, flags=re.S)
        rep.skip("core/urls.py : routes déjà présentes (mises à jour)")
        return text
    # import
    if "bc_analytics" not in text.split("urlpatterns")[0]:
        new, n = re.subn(r"^(from \. import views[^\n]*)$", r"\1\nfrom . import bc_analytics  # BC-UPGRADE", text, count=1, flags=re.M)
        if n == 0:
            rep.warn("core/urls.py : ligne « from . import views » introuvable")
            return text
        text = new
    # routes : après la route etat-b1/sync, sinon juste après « urlpatterns = [ »
    m = re.search(r"^[ \t]*path\('etat-b1/sync/'[^\n]*\n", text, flags=re.M)
    if m:
        text = text[:m.end()] + URLS_BLOCK + text[m.end():]
    else:
        m = re.search(r"^urlpatterns\s*=\s*\[[^\n]*\n", text, flags=re.M)
        if not m:
            rep.warn("core/urls.py : urlpatterns introuvable")
            return text
        text = text[:m.end()] + URLS_BLOCK + text[m.end():]
    rep.ok("core/urls.py : import + 3 routes (stats-prix, api/bc/stock, api/bc/stats-prix)")
    return text


def patch_views(text, rep):
    pattern = re.compile(r"(SELECT\s+ITEM,\s*)(LIB_ART,\s*UNITE_MES,\s*QTE,\s*PRIX_UNIT,\s*ISNULL\(remise,\s*0\)\s+AS\s+remise)")
    if re.search(r"SELECT\s+ITEM,\s*COD_ART,\s*LIB_ART,\s*UNITE_MES,\s*QTE,\s*PRIX_UNIT", text):
        rep.skip("core/views.py : COD_ART déjà dans les lignes du bon")
        return text
    new, n = pattern.subn(lambda m: m.group(1) + "COD_ART, " + m.group(2), text, count=1)
    if n:
        rep.ok("core/views.py : COD_ART ajouté à bons_commande_details_view (lignes)")
        return new
    rep.warn("core/views.py : requête LIGNECOM de bons_commande_details_view introuvable (lien sur les lignes non activé)")
    return text


def patch_template(text, rep):
    # --- 1. en-tête STOCK RESTANT -------------------------------------------
    if "STOCK RESTANT" in text:
        rep.skip("template : colonne STOCK RESTANT déjà présente")
    else:
        pat = re.compile(r'(<table[^>]*id="etatB1Table"[\s\S]*?<th>LIB_ART</th>)')
        new, n = pat.subn(lambda m: m.group(1) + '\n                                    <th class="text-center">STOCK RESTANT</th>', text, count=1)
        if n:
            text = new
            rep.ok("template : en-tête « STOCK RESTANT » ajouté (État B1)")
        else:
            rep.warn("template : en-tête LIB_ART du tableau État B1 introuvable")

    # --- 2. cellules B1 : lien COD_ART + cellule stock -----------------------
    if "bc-stock-cell" in text:
        rep.skip("template : cellule stock/lien COD_ART déjà présents (État B1)")
    else:
        pat = re.compile(r"<td>\$\{row\.cod_art \|\| '-'\}</td>(\s*)(<td>\$\{escapeHtml\(row\.lib_art\) \|\| '-'\}</td>)")
        repl = (r"<td>${window.bcArtLink(row.cod_art, row.cod_art)}</td>\1\2\1"
                r"""<td class="text-center bc-stock-cell" data-cod="${escapeHtml(String(row.cod_art || '').trim())}"><span class="text-muted small">...</span></td>""")
        new, n = pat.subn(repl, text, count=1)
        if n:
            text = new
            rep.ok("template : COD_ART cliquable + cellule stock restant (État B1)")
        else:
            rep.warn("template : ligne <td>${row.cod_art}</td> de l'onglet État B1 introuvable")

    # colspan de la ligne « Aucune donnée »
    pat = re.compile(r"""colspan="12"(\s+class="text-center">Aucune donn)""")
    text = pat.sub(r'colspan="13"\1', text, count=1)

    # --- 3. bouton Statistiques prix réels -----------------------------------
    if "bcStatsPrixBtn" in text:
        rep.skip("template : bouton « Statistiques prix réels » déjà présent")
    else:
        pat = re.compile(r'(<button[^>]*id="syncEtatB1Btn"[\s\S]*?</button>)')
        repl = (lambda m: '<div class="d-flex gap-2">\n'
                '                            <a id="bcStatsPrixBtn" class="btn btn-outline-success btn-sm" href="#" target="_blank">\n'
                '                                <i class="bi bi-graph-up-arrow"></i> Statistiques prix réels\n'
                '                            </a>\n                            ' + m.group(1) + '\n                        </div>')
        new, n = pat.subn(repl, text, count=1)
        if n:
            text = new
            rep.ok("template : bouton « Statistiques prix réels » ajouté")
        else:
            rep.warn("template : bouton syncEtatB1Btn introuvable")

    # --- 4. onglet Comparaison : COD_ART cliquable ---------------------------
    pat = re.compile(r"""(<td class="comparaison-cell" data-statut="\$\{row\.statut_reception\}">)\$\{row\.cod_art \|\| '-'\}(</td>)""")
    if pat.search(text):
        text = pat.sub(lambda m: m.group(1) + "${window.bcArtLink(row.cod_art, row.cod_art)}" + m.group(2), text, count=1)
        rep.ok("template : COD_ART cliquable (onglet Comparaison)")
    else:
        rep.skip("template : COD_ART de l'onglet Comparaison déjà lié (ou motif absent)")

    # --- 5. lignes du bon : libellé cliquable --------------------------------
    pat = re.compile(r"<td>\$\{escapeHtml\(l\.LIB_ART\) \|\| '-'\}</td>")
    if pat.search(text):
        text = pat.sub("<td>${l.COD_ART ? window.bcArtLink(l.COD_ART, l.LIB_ART || l.COD_ART) : (escapeHtml(l.LIB_ART) || '-')}</td>", text, count=1)
        rep.ok("template : libellé article cliquable (lignes du bon)")
    else:
        rep.skip("template : lignes du bon déjà liées (ou motif absent)")

    # --- 6. bloc JS/CSS injecté en fin de fichier ----------------------------
    if INJECT_BEGIN in text:
        text = re.sub(re.escape(INJECT_BEGIN) + r".*?" + re.escape(INJECT_END) + r"\n?", lambda m: TEMPLATE_INJECT, text, flags=re.S)
        rep.skip("template : bloc JS déjà présent (mis à jour)")
    else:
        idx = text.rfind("{% endblock %}")
        if idx == -1:
            text = text.rstrip("\n") + "\n" + TEMPLATE_INJECT
            rep.warn("template : {% endblock %} final introuvable, bloc ajouté en fin de fichier")
        else:
            text = text[:idx] + TEMPLATE_INJECT + text[idx:]
            rep.ok("template : bloc JS (stock restant + liens fiche article) injecté")
    return text


# =============================================================================
#  Programme principal
# =============================================================================
def find_file(root, candidates):
    for c in candidates:
        p = os.path.join(root, *c.split("/"))
        if os.path.isfile(p):
            return p
    return None


def do_restore(root):
    base = os.path.join(root, BACKUP_ROOT)
    if not os.path.isdir(base):
        print("Aucune sauvegarde trouvée dans", base)
        return 1
    stamps = sorted(d for d in os.listdir(base) if os.path.isdir(os.path.join(base, d)))
    if not stamps:
        print("Aucune sauvegarde trouvée.")
        return 1
    folder = os.path.join(base, stamps[-1])
    with open(os.path.join(folder, "manifest.json"), "r", encoding="utf-8") as fh:
        manifest = json.load(fh)
    for rel in manifest.get("modified", []):
        shutil.copy2(os.path.join(folder, rel), os.path.join(root, rel))
        print("  restauré :", rel)
    for rel in manifest.get("created", []):
        p = os.path.join(root, rel)
        if os.path.exists(p):
            os.remove(p)
            print("  supprimé :", rel)
    print("Restauration terminée depuis", folder)
    return 0


def main():
    ap = argparse.ArgumentParser(description="Évolution du module Bons de commande (stock restant, liens fiche article, statistiques prix réels).")
    ap.add_argument("--root", default=os.getcwd(), help="racine du projet (dossier contenant manage.py)")
    ap.add_argument("--dry-run", action="store_true", help="simuler sans écrire")
    ap.add_argument("--restore", action="store_true", help="restaurer la dernière sauvegarde")
    ap.add_argument("--no-check", action="store_true", help="ne pas lancer « manage.py check » à la fin")
    args = ap.parse_args()
    root = os.path.abspath(args.root)

    if args.restore:
        return do_restore(root)

    urls_p = find_file(root, ["core/urls.py"])
    views_p = find_file(root, ["core/views.py"])
    tpl_p = find_file(root, ["templates/core/bons_commande.html", "core/templates/core/bons_commande.html"])
    if not (urls_p and views_p and tpl_p):
        print("ERREUR : projet Petro_dashboard introuvable dans:", root)
        print("  core/urls.py        :", urls_p)
        print("  core/views.py       :", views_p)
        print("  bons_commande.html  :", tpl_p)
        print("Lancez le script depuis la racine du projet ou utilisez --root.")
        return 2

    tpl_dir = os.path.dirname(tpl_p)
    stats_tpl_p = os.path.join(tpl_dir, "bc_stats_prix.html")
    module_p = os.path.join(os.path.dirname(urls_p), "bc_analytics.py")

    print("Projet :", root)
    print("Mode   :", "SIMULATION (aucune écriture)" if args.dry_run else "APPLICATION")
    rep = Report()

    # --- calcul des nouveaux contenus ---------------------------------------
    plan = []  # (path, new_text, crlf)
    for path, fn in ((urls_p, patch_urls), (views_p, patch_views), (tpl_p, patch_template)):
        text, crlf = read_text(path)
        new = fn(text, rep)
        if new != text:
            plan.append((path, new, crlf))

    creations = [(module_p, MODULE_PY), (stats_tpl_p, TEMPLATE_STATS)]

    if args.dry_run:
        for path, _n, _c in plan:
            print("  modifierait :", os.path.relpath(path, root))
        for path, _t in creations:
            print("  écrirait    :", os.path.relpath(path, root))
        print("\n".join(rep.lines))
        return 0

    # --- sauvegarde -----------------------------------------------------------
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    bdir = os.path.join(root, BACKUP_ROOT, stamp)
    os.makedirs(bdir)
    manifest = {"modified": [], "created": []}
    for path, _n, _c in plan:
        rel = os.path.relpath(path, root)
        dst = os.path.join(bdir, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(path, dst)
        manifest["modified"].append(rel)
    for path, _t in creations:
        rel = os.path.relpath(path, root)
        if os.path.exists(path):
            dst = os.path.join(bdir, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(path, dst)
            manifest["modified"].append(rel)
        else:
            manifest["created"].append(rel)
    with open(os.path.join(bdir, "manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)
    print("Sauvegarde :", bdir)

    # --- écriture ------------------------------------------------------------
    for path, new, crlf in plan:
        write_text(path, new, crlf)
    for path, content in creations:
        write_text(path, content, False)
        rep.ok("fichier écrit : " + os.path.relpath(path, root))

    # --- vérification de syntaxe Python -------------------------------------
    try:
        for p in (module_p, urls_p, views_p):
            py_compile.compile(p, doraise=True)
    except py_compile.PyCompileError as exc:
        print("ERREUR de syntaxe, restauration automatique :", exc)
        do_restore(root)
        return 3

    print("\n".join(rep.lines))

    # --- manage.py check -------------------------------------------------------
    manage = os.path.join(root, "manage.py")
    if not args.no_check and os.path.isfile(manage):
        print("\n>> python manage.py check")
        res = subprocess.run([sys.executable, manage, "check"], cwd=root)
        if res.returncode != 0:
            print("manage.py check a signalé des erreurs (voir ci-dessus). Restauration possible : python upgrade_bons_commande.py --restore")

    print("\nTerminé. Redémarrez le serveur Django, puis ouvrez :")
    print("  /core/bons-commande/            -> onglet État B1 : Stock restant + COD_ART cliquable")
    print("  /core/bons-commande/stats-prix/ -> statistiques prix réels")
    if rep.errors:
        print("\n%d avertissement(s) [ATTN] : certains motifs du gabarit n'ont pas été trouvés (voir plus haut)." % rep.errors)
    return 0


if __name__ == "__main__":
    sys.exit(main())
