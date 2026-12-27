-- =====================================================================================
-- Requêtes utiles (MySQL) sur stock_evolution / stock_evolution_workflow  — v3
-- num_bon = fiche_ebc.num = Etat_bX.numero_bon  => clé de jointure entre les tables.
-- =====================================================================================

-- 1) Structure ajoutée par la migration (à n'utiliser QUE si vous ne lancez pas « manage.py migrate ») -------
-- ALTER TABLE stock_evolution_workflow
--   ADD COLUMN num_bon VARCHAR(40) NULL,
--   ADD COLUMN stock_before DECIMAL(15,3) NULL,
--   ADD COLUMN val_art VARCHAR(10) NOT NULL DEFAULT '1',
--   ADD COLUMN nat_stock VARCHAR(10) NOT NULL DEFAULT '1',
--   ADD COLUMN seq INT UNSIGNED NOT NULL DEFAULT 0,
--   MODIFY stock_value DECIMAL(15,3) NOT NULL,
--   MODIFY movement_qty DECIMAL(15,3) NOT NULL DEFAULT 0;
-- CREATE INDEX stock_wf_art_num_idx   ON stock_evolution_workflow (cod_art, num_bon);
-- CREATE INDEX stock_evol_art_num_idx ON stock_evolution (cod_art, num_bon);
-- (puis : python manage.py migrate core --fake  pour que Django considère la migration comme appliquée)

-- 2) Toutes les lignes d'un bon -------------------------------------------------------------------------------
SELECT cod_art, seq, date_b, movement_type, nature_bon, movement_qty, stock_before, stock_value AS stock_apres,
       val_art, nat_stock
FROM stock_evolution
WHERE num_bon = 'NUMERO_DU_BON'
ORDER BY cod_art, seq;

-- 3) Comparer le grand-livre (stock_evolution) et la copie de diagnostic de l'écran (workflow) ----------------
SELECT se.cod_art, se.num_bon, se.seq, se.stock_value AS grand_livre, w.stock_value AS ecran
FROM stock_evolution se
JOIN stock_evolution_workflow w
  ON w.cod_art = se.cod_art AND w.num_bon = se.num_bon AND w.seq = se.seq
WHERE w.session_id = 'SESSION'
  AND ABS(w.stock_value - se.stock_value) > 0.0005;

-- 4) Solde de FIN DE JOURNÉE d'une clé (article / val_art / nat_stock)  — MySQL 8 ----------------------------
SELECT date_b, stock_value AS stock_fin_journee
FROM (
  SELECT date_b, stock_value, ROW_NUMBER() OVER (PARTITION BY date_b ORDER BY seq DESC) AS rn
  FROM stock_evolution
  WHERE cod_art = 'CODE_ARTICLE' AND val_art = '1' AND nat_stock = '1'
    AND movement_type NOT IN ('OPEN', 'INITIAL')
) t
WHERE rn = 1
ORDER BY date_b;

-- 5) Contrôle de cohérence : stock_apres = stock_avant + mouvement signé (hors INV absolu / OPEN / DRIFT) -------
SELECT cod_art, seq, num_bon, movement_type, movement_qty, stock_before, stock_value
FROM stock_evolution
WHERE movement_type NOT IN ('INV', 'OPEN', 'DRIFT', 'INITIAL')
  AND ABS(ABS(stock_value - stock_before) - movement_qty) > 0.0005;

-- 6) Articles avec écart résiduel (ligne DRIFT) -----------------------------------------------------------------
SELECT cod_art, drift, stock_now, nb_rows, computed_at
FROM stock_evolution_state
WHERE ABS(drift) > 0.0005
ORDER BY ABS(drift) DESC
LIMIT 50;

-- 7) Articles à solde négatif à un moment donné -----------------------------------------------------------------
SELECT cod_art, val_art, nat_stock, MIN(stock_value) AS min_stock, MIN(date_b) AS premiere_date
FROM stock_evolution
WHERE stock_value < 0
GROUP BY cod_art, val_art, nat_stock
ORDER BY min_stock
LIMIT 50;

-- 8) Doublons « casse / accent » éventuellement déjà présents (doivent retourner 0 ligne) -------------------------
SELECT UPPER(cod_art) AS code, COUNT(DISTINCT BINARY cod_art) AS ecritures
FROM stock_evolution_state
GROUP BY UPPER(cod_art)
HAVING ecritures > 1;

-- 9) Purge des copies de diagnostic de plus de 2 jours -----------------------------------------------------------
DELETE FROM stock_evolution_workflow WHERE created_at < NOW() - INTERVAL 2 DAY;
