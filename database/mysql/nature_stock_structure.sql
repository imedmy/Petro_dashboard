-- ============================================
-- Table Structure: nature_stock
-- Exported: 2026-12-28 09:04:27
-- ============================================

DROP TABLE IF EXISTS `nature_stock`;
CREATE TABLE `nature_stock` (
  `id` int NOT NULL AUTO_INCREMENT,
  `code_nature` smallint unsigned NOT NULL,
  `libelle_nature` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `code_nature` (`code_nature`),
  CONSTRAINT `nature_stock_chk_1` CHECK ((`code_nature` >= 0))
) ENGINE=InnoDB AUTO_INCREMENT=9 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

