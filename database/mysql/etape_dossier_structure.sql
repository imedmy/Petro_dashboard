-- ============================================
-- Table Structure: etape_dossier
-- Exported: 2026-12-28 09:04:27
-- ============================================

DROP TABLE IF EXISTS `etape_dossier`;
CREATE TABLE `etape_dossier` (
  `id` int NOT NULL AUTO_INCREMENT,
  `code_etape` smallint unsigned NOT NULL,
  `libelle_etape` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `influence` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `code_etape` (`code_etape`),
  CONSTRAINT `etape_dossier_chk_1` CHECK ((`code_etape` >= 0))
) ENGINE=InnoDB AUTO_INCREMENT=13 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

