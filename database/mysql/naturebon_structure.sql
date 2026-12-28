-- ============================================
-- Table Structure: naturebon
-- Exported: 2026-12-28 09:04:27
-- ============================================

DROP TABLE IF EXISTS `naturebon`;
CREATE TABLE `naturebon` (
  `code_nature` varchar(10) COLLATE utf8mb4_unicode_ci NOT NULL,
  `libelle` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `type_mouvement` varchar(20) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `sign` int NOT NULL,
  PRIMARY KEY (`code_nature`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

