-- ============================================
-- Table Structure: stock_evolution_state
-- Exported: 2026-12-28 09:04:44
-- ============================================

DROP TABLE IF EXISTS `stock_evolution_state`;
CREATE TABLE `stock_evolution_state` (
  `cod_art` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `signature` varchar(160) COLLATE utf8mb4_unicode_ci NOT NULL,
  `nb_rows` int NOT NULL,
  `drift` decimal(18,3) NOT NULL,
  `stock_now` decimal(18,3) NOT NULL,
  `computed_at` datetime(6) DEFAULT NULL,
  PRIMARY KEY (`cod_art`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

