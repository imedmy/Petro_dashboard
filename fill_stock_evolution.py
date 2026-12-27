#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
fill_stock_evolution.py  [UPGRADE-STOCK v3]  —  remplit / met à jour la table stock_evolution

La logique est dans core/stock_ledger.py.  Ce fichier garde le même nom et la même façon
de l'appeler que l'ancien script :

    python fill_stock_evolution.py                 # incrémental (articles dont les mouvements ont changé)
    python fill_stock_evolution.py --full          # reconstruction complète (à lancer une fois après la mise à niveau)
    python fill_stock_evolution.py --cod-art XXX   # un seul article
    python fill_stock_evolution.py --audit         # contrôle de cohérence sur vos données (n'écrit rien)
    python fill_stock_evolution.py --diagnose      # codes article écrits de plusieurs façons (casse / accents)
    python fill_stock_evolution.py --dry-run

Planification conseillée (Windows) : tâche planifiée chaque nuit  ->  python fill_stock_evolution.py
(l'écran Statistiques recalcule en plus, à la volée, l'article ouvert s'il a de nouveaux mouvements).
"""
import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE_DIR)                       # le journal fill_stock_evolution.log est écrit à côté du script
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import django  # noqa: E402

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'petro_dashboard.settings')
django.setup()

from django.core.management import call_command  # noqa: E402

if __name__ == '__main__':
    call_command('fill_stock_evolution', *sys.argv[1:])
