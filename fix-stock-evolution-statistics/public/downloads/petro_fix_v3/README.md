# Pétro Dashboard — correctifs v3 (stock reconstitué, stock_evolution, utilisateurs)

## Installation (Windows)
1. Copier le dossier `petro_fix_v3` à la racine du projet (à côté de `manage.py`) et **arrêter le serveur**.
2. `python petro_fix_v3\apply_fix_v3.py`   *(idempotent ; `--dry-run` pour simuler ; sauvegardes dans `_backup_fix_v3\`)*
3. `python manage.py migrate`
4. `python fill_stock_evolution.py --diagnose`   *(facultatif : liste les codes article écrits de plusieurs façons)*
5. `python fill_stock_evolution.py --full`        *(reconstruction complète avec le nouvel algorithme)*
6. Redémarrer le serveur, puis **Ctrl+F5** dans le navigateur.

## Ce qui est corrigé

### 1. `fill_stock_evolution.py` — `IntegrityError (1062) Duplicate entry '332709115s' for key 'stock_evolution_state.PRIMARY'`
**Cause** : MySQL compare `cod_art` sans tenir compte de la casse / des accents (collation `*_ci`), Python non.
`332709115s` (dans `fiche_ebc`) et `332709115S` (dans `STOCK`) étaient donc deux articles pour Python, un seul pour MySQL
→ deux lignes avec la même clé primaire dans le même `bulk_create`. De plus, les mouvements de ces articles étaient
répartis sur les deux « versions » du code → soldes faux.
**Correction** (`core/stock_ledger.py`) : clé canonique `art_key()` (sans accents, majuscules, sans espaces) pour tout le
traitement ; les variantes d'écriture sont conservées pour interroger SQL Server ; si un article échoue, la reprise se fait
article par article et le reste est enregistré (erreurs listées + `fill_stock_evolution.log`).
Autres sécurités : chaînes tronquées à la taille des colonnes (mode MySQL strict), signature versionnée (`L3`) donc tout
est recalculé au premier passage.

### 2. Stock reconstitué faux (onglet Statistiques)
* tri des mouvements du même jour : la colonne technique (`id`…) était triée **comme du texte** (`"10" < "9"`) → ordre faux
  → soldes faux. Maintenant tri numérique (+ heure de `date_b` si elle existe) ;
* mode d'inventaire `auto` : pour chaque article, choisit entre « INV = quantité comptée » et « INV = écart » celui qui
  se rapproche le plus du stock actuel (`PETRO_STOCK_INV_MODE = 'auto'`) ;
* rapprochement ligne d'écran ↔ ligne du grand-livre : N° de bon tolérant (zéros, tirets, espaces), chaque ligne du
  grand-livre n'est attribuée qu'**une fois**, repli (date + quantité) avant le repli « solde fin de journée » ;
* les lignes OPEN / INITIAL ne sont plus comptées comme des événements datés.

### 3. `num_bon` dans `stock_evolution_workflow` (et `stock_evolution`)
* `stock_evolution` avait déjà `num_bon` ; ajout de l'index `(cod_art, num_bon)`.
* `stock_evolution_workflow` : nouvelles colonnes `num_bon`, `stock_before`, `val_art`, `nat_stock`, `seq` (+ index) — même
  structure que `stock_evolution`. Elle est alimentée par l'écran Statistiques (1 seule requête `bulk_create`, seulement si la
  série a changé ; `PETRO_STOCK_WORKFLOW_MIRROR = False` pour désactiver). Requêtes prêtes à l'emploi : `sql/stock_evolution_requetes.sql`.

### 4. Graphique : suivi journalier
Le graphique « Stock reconstitué » n'est plus un solde de fin de mois : **un point par jour** (solde de fin de journée,
reporté les jours sans mouvement), courbe en escalier, axe temporel (repères au 1er du mois), info-bulle avec le nombre de
mouvements du jour et le min/max du jour. Au-delà de 1 500 jours la période est regroupée automatiquement.
Les totaux mensuels (achats, consommation…) restent affichés sur le même axe.

### 5. Gestion des utilisateurs — `NameError: name 'validate_password' is not defined`
* import manquant ajouté dans `core/views.py` ;
* vues réécrites dans `core/user_management.py` : plus de mot de passe fixe `TempPass123!` (mot de passe saisi avec
  confirmation **ou** généré aléatoirement et affiché une seule fois), validation (identifiant, e-mail, unicité),
  conservation des valeurs en cas d'erreur, réinitialisation du mot de passe à la modification, protections
  (pas d'auto-désactivation / auto-suppression, dernier super-utilisateur), journalisation.

## Fichiers
| Fichier | Action |
|---|---|
| `core/stock_ledger.py` | remplacé |
| `core/management/commands/fill_stock_evolution.py`, `fill_stock_evolution.py` | remplacés (`--diagnose` ajouté) |
| `apps/articles/stats_smart.py` | remplacé |
| `apps/articles/templates/articles/_stats_smart_js.html` | remplacé (graphique journalier) |
| `core/user_management.py`, `templates/core/user_form.html` | nouveaux / remplacé |
| `core/views.py`, `apps/users/views.py`, `core/models.py`, `petro_dashboard/settings.py` | patchés (ancres) |
| `core/migrations/00NN_stock_ledger_v3.py` | généré (dépend de votre dernière migration) |
