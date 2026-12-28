-- ============================================
-- Table Structure: stock_evolution_workflow
-- Exported: 2026-12-28 09:04:45
-- ============================================

DROP TABLE IF EXISTS `stock_evolution_workflow`;
CREATE TABLE `stock_evolution_workflow` (
  `id` int NOT NULL AUTO_INCREMENT,
  `session_id` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `cod_art` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `date_b` date NOT NULL,
  `stock_value` decimal(15,3) NOT NULL,
  `movement_type` varchar(50) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `movement_qty` decimal(15,3) NOT NULL,
  `nature_bon` varchar(50) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `class_cout` varchar(50) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `created_at` datetime(6) NOT NULL,
  `num_bon` varchar(40) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `stock_before` decimal(15,3) DEFAULT NULL,
  `val_art` varchar(10) COLLATE utf8mb4_unicode_ci NOT NULL,
  `nat_stock` varchar(10) COLLATE utf8mb4_unicode_ci NOT NULL,
  `seq` int unsigned NOT NULL,
  PRIMARY KEY (`id`),
  KEY `stock_evolution_workflow_session_id_263b7600` (`session_id`),
  KEY `stock_evolu_session_23ee52_idx` (`session_id`,`cod_art`),
  KEY `stock_wf_art_num_idx` (`cod_art`,`num_bon`),
  KEY `stock_evolution_workflow_num_bon_b78a626d` (`num_bon`),
  CONSTRAINT `stock_evolution_workflow_chk_1` CHECK ((`seq` >= 0))
) ENGINE=InnoDB AUTO_INCREMENT=123238 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

