-- ============================================
-- Table Structure: tiers
-- Exported: 2026-12-28 09:04:50
-- ============================================

DROP TABLE IF EXISTS `tiers`;
CREATE TABLE `tiers` (
  `id` int NOT NULL AUTO_INCREMENT,
  `code_tiers` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `raison_sociale` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `contact` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `telephone` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `email` varchar(254) COLLATE utf8mb4_unicode_ci NOT NULL,
  `type_tiers` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `actif` tinyint(1) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `code_tiers` (`code_tiers`)
) ENGINE=InnoDB AUTO_INCREMENT=4 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

