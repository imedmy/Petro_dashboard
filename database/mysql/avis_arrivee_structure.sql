-- ============================================
-- Table Structure: avis_arrivee
-- Exported: 2026-12-28 09:04:26
-- ============================================

DROP TABLE IF EXISTS `avis_arrivee`;
CREATE TABLE `avis_arrivee` (
  `id` int NOT NULL AUTO_INCREMENT,
  `numero_com` varchar(50) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `numero_avis` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `date_avis` date NOT NULL,
  `numero_bordereau` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `bct` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `numero_facture` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `numero_bl` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `observation` longtext COLLATE utf8mb4_unicode_ci,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `dat_com` date DEFAULT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=9 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

