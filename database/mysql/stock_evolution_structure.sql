-- ============================================
-- Table Structure: stock_evolution
-- Exported: 2026-12-28 09:04:29
-- ============================================

DROP TABLE IF EXISTS `stock_evolution`;
CREATE TABLE `stock_evolution` (
  `id` int NOT NULL AUTO_INCREMENT,
  `cod_art` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `val_art` varchar(10) COLLATE utf8mb4_unicode_ci NOT NULL,
  `nat_stock` varchar(10) COLLATE utf8mb4_unicode_ci NOT NULL,
  `date_b` date NOT NULL,
  `stock_value` decimal(15,3) NOT NULL,
  `movement_type` varchar(50) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `movement_qty` decimal(15,3) NOT NULL,
  `nature_bon` varchar(50) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `class_cout` varchar(50) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `created_at` datetime(6) NOT NULL,
  `seq` int unsigned NOT NULL,
  `stock_before` decimal(15,3) DEFAULT NULL,
  `num_bon` varchar(40) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `stock_evolution_cod_art_8a5f86ca` (`cod_art`),
  KEY `stock_evolution_date_b_329f4dcf` (`date_b`),
  KEY `stock_evolu_cod_art_f322dd_idx` (`cod_art`,`val_art`,`nat_stock`),
  KEY `stock_evolu_cod_art_0541a7_idx` (`cod_art`,`date_b`),
  KEY `stock_evol_art_seq_idx` (`cod_art`,`seq`),
  KEY `stock_evolution_seq_c2c676bb` (`seq`),
  KEY `stock_evolution_num_bon_b894d8e2` (`num_bon`),
  KEY `stock_evol_art_num_idx` (`cod_art`,`num_bon`),
  CONSTRAINT `stock_evolution_chk_1` CHECK ((`seq` >= 0))
) ENGINE=InnoDB AUTO_INCREMENT=564656 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

