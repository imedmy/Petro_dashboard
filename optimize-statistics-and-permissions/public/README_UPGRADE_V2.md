# Petro_dashboard — mise à niveau v2 (Statistiques d'article · Grand-livre de stock · Permissions par module)

Un seul script : **`apply_petro_stock_perm_upgrade.py`** (à copier à la racine du projet, là où se trouve `manage.py`).

```bat
python apply_petro_stock_perm_upgrade.py --dry-run     :: aperçu, n'écrit rien
python apply_petro_stock_perm_upgrade.py               :: applique (sauvegarde dans _upgrade_backup/)
python fill_stock_evolution.py --audit                 :: vérifie la méthode sur VOS données (n'écrit rien)
python fill_stock_evolution.py --full                  :: 1re construction du grand-livre
schedule_fill_stock_evolution.bat                      :: tâche planifiée nocturne (incrémentale)
python apply_petro_stock_perm_upgrade.py --rollback    :: restaure les fichiers
```
Options : `--skip-stock`, `--skip-perm`, `--no-migrate`, `--no-sync`, `--no-check`, `--run-fill`, `--extract DIR`.
Puis **redémarrez** le serveur / le service Windows.

> Testé sur un clone complet de votre dépôt (SQLite à la place de MySQL/SQL Server) : migration, `sync_pages`,
> middleware, menu, écran Permissions, cache / 202 / pré-chauffage, grand-livre (construction, incrémental, `ensure_fresh`, audit),
> idempotence et rollback. **Les requêtes T-SQL réelles n'ont pas pu être exécutées sur votre SQL Server** : lancez `--audit` d'abord.

---------------------------------------------------------------------------------------------------

## 1) Vérification de l'ancien `fill_stock_evolution.py` — défauts constatés

| # | Défaut | Conséquence |
|---|--------|-------------|
| 1 | Pour chaque couple (val_art, nat_stock) **tous** les mouvements de l'article sont rejoués | un article avec 2 natures de stock est calculé 2 fois sur des mouvements qui ne le concernent pas → soldes faux |
| 2 | La valeur enregistrée est le stock **avant** le mouvement (après « dé-application »), mais portée par la date du mouvement ; en plus une ligne `INITIAL` datée d'aujourd'hui | le graphique (« dernière valeur ≤ fin de mois ») est décalé d'un mouvement |
| 3 | Un `INV` en parcours inverse fait `stock = qte_mvt` | on ne peut pas remonter **à travers** un inventaire (le stock d'avant est inconnu) ; l'historique avant l'inventaire est faux |
| 4 | Nature absente de `naturebon` → signe 0 **silencieusement** | mouvements ignorés sans alerte |
| 5 | Aucun ordre stable pour les mouvements d'une même date | résultat non déterministe |
| 6 | 2 requêtes SQL **par mouvement et par clé** (`get_default_nat_stock`, `Etat_bX`) + `INSERT` ligne par ligne | durée de plusieurs heures |
| 7 | Table vidée au début, pas de transaction ; `connection.close()` sur la mauvaise connexion | si le script s'arrête, `stock_evolution` reste vide/incomplète |
| 8 | Rien pour les **nouveaux mouvements** (tout est refait) et la vue web recalculait tout à chaque appel (+ des milliers d'INSERT dans `stock_evolution_workflow`) | lenteur de l'onglet Statistiques |

## 2) Méthode corrigée (standard des ERP : SAP MB5B, Odoo, Sage)

* Le stock est un **solde courant** par clé *(article, val_art, nat_stock)* ; chaque ligne porte `stock_before` et `stock_value` (= **après**).
* Ordre : date → (colonne technique si elle existe : `id`, `heure_b`…) → entrées avant sorties → inventaire en fin de journée.
* **INV = point d'ancrage** (`PETRO_STOCK_INV_MODE='absolute'` : la quantité INV est la quantité comptée ; `'delta'` : c'est un écart).
  `fill_stock_evolution.py --audit` compare les deux hypothèses sur vos données et recommande la bonne.
* Sans inventaire : ouverture = stock actuel − Σ(mouvements signés) ⇒ le solde final colle **exactement** à `STOCK.QTE_SURSTK`.
* Avec inventaire : on part de la quantité comptée ; tout écart résiduel avec `STOCK` est enregistré dans une ligne **`DRIFT`** (visible dans l'écran).
* Chaque mouvement est rattaché à **sa** clé (`fiche_ebc.val_art / nat_stock`, sinon `Etat_bX`, sinon règle par défaut de l'ancien script).
* Natures inconnues, soldes négatifs et écarts sont **comptés et affichés**.

### Nouveaux mouvements
* **Nuit** : `python fill_stock_evolution.py` (incrémental) compare, par article, une signature *(nb lignes, somme, dernière date, checksum, stock actuel)* stockée dans `stock_evolution_state` et ne recalcule que les articles modifiés (écriture atomique par lot).
* **À l'ouverture de l'écran** : `ensure_fresh(cod_art)` fait la même comparaison pour l'article affiché → un mouvement saisi à 10h apparaît à 10h, sans attendre la nuit.
* `--full` : reconstruction complète (1re fois, ou après un changement de règle) ; `--cod-art X` : un article ; `--dry-run`.

## 3) Statistiques d'article : requêtes SQL lentes traitées intelligemment (`apps/articles/stats_smart.py`)

* **Cache serveur** (3 min) + **stale-while-revalidate** (réponse instantanée, rafraîchie en arrière-plan jusqu'à 15 min).
* **Single-flight** : N requêtes identiques ⇒ 1 seule requête SQL (changement rapide de ligne/onglet).
* **Pool borné** (3 requêtes SQL lourdes max.) : plus d'empilement sur SQL Server.
* Au-delà de 4 s : réponse **202 « pending »** ; le navigateur sonde `/articles/api/stats-job/<id>/` avec chronomètre et message — la page reste utilisable.
* **Pré-chauffage** : dès qu'une ligne est sélectionnée (onglet Statistiques pas encore ouvert), le calcul démarre en tâche de fond.
* **Annulation** côté navigateur des requêtes obsolètes, cache navigateur de 2 min.
* **Timeout SQL** (90 s) + journal **`logs/slow_sql.log`** (SQL + durée) ; un résultat partiel n'est jamais mis en cache.
* Le « Stock reconstitué » (colonne) et le **graphique Stock** lisent `stock_evolution` — plus aucun recalcul ni INSERT à chaque appel.
  La valeur d'une ligne est le **stock total après CE mouvement** (bon + date + quantité), le graphique = solde de **fin de mois**.
* `apps/articles/sql/optimisation_indexes_stock.sql` : index conseillés au DBA (le compte `Consulte` est en lecture seule).
* Réglages : `PETRO_STATS_*` en fin de `settings.py`.

## 4) Permissions par module

Tables : `core_module` → `core_page` (module, icône, route du menu, motifs de routes) → `core_permissionmatrix`.

| Module | Pages |
|---|---|
| Tableau de bord | Tableau de bord |
| Paramétrage | Services · Personnel · Tiers · Types de mouvements · Nature du stock · Valeur d'article · Centres de coût · Classes de coût · Fournisseurs · Autres référentiels ERP · Étapes de dossier |
| Gestion des articles | Articles en stock · Caractéristiques · Codification · Recherche · Statistiques & Historiques |
| Gestion des BC | Bons de commande · Suivi des étapes · État B1 · Commande/Réception · Avis d'arrivée |
| Gestion des projets | Tableau de bord · Liste · Contrats & décomptes · Réunions/courriers/GED · Ressources · Exécution · Références |
| Gestion des tâches | Planning · Liste des tâches |
| Station service | Citernes · Engins · Équipements · Lectures jauge/index/pompe · Consommations · Lectures & consommations |
| Utilisateurs & droits | Utilisateurs · Permissions |
| Administration | Sessions et connexions · Surveillance DB |

* `python manage.py sync_pages` **vide `core_page`** et la remplace par ce catalogue (`core/page_catalog.py`) ; les droits existants sont sauvegardés (JSON dans `_upgrade_backup/`) puis **repris** (même code, alias ou module). Les **administrateurs** (superuser / staff) reçoivent **tous les droits**. Tous les comptes actifs reçoivent la consultation du tableau de bord.
* **Application à chaque requête** (`core.permissions.PermissionMiddleware`) : GET → consultation ; routes `create/add/upload` → ajout (même l'affichage du formulaire) ; `update/edit/save` → modification ; `delete/kick/kill` → suppression. AJAX/API refusés = JSON 403 ; sinon redirection vers `core:forbidden`.
* Routes partagées d'un module (ex. APIs articles) : autorisées si l'utilisateur a un droit sur **une** page du module.
* Route non rattachée à une page → refusée aux non-admins (`PETRO_PERMISSIONS_UNMAPPED='allow'` pour tolérer). Le contrôle de couverture de `sync_pages` ne signale **aucune** route non couverte (217 routes).
* **Menu latéral** généré par module selon les droits ; **écran Permissions** refait (matrice par module, « tout le module », copie de droits, enregistrement groupé, un non-admin ne peut pas donner plus qu'il n'a).
* Nouvelle page à ajouter plus tard : l'ajouter à `core/page_catalog.py` puis `python manage.py sync_pages`.
