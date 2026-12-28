-- ============================================
-- Table Structure: core_serialunit
-- Exported: 2026-12-28 09:04:26
-- ============================================

DROP TABLE IF EXISTS `core_serialunit`;
CREATE TABLE `core_serialunit` (
  `id` int NOT NULL AUTO_INCREMENT,
  `cod_art` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `val_art` int NOT NULL,
  `numero_serie` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `date_ajout` datetime(6) NOT NULL,
  `statut` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `emplacement` varchar(50) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `utilisateur` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `core_serialunit_cod_art_val_art_numero_serie_2dd9fdaa_uniq` (`cod_art`,`val_art`,`numero_serie`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

