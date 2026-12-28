-- ============================================
-- Table Structure: projets_consommation
-- Exported: 2026-12-28 09:04:29
-- ============================================

DROP TABLE IF EXISTS `projets_consommation`;
CREATE TABLE `projets_consommation` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `type_consommation` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `date_consommation` date NOT NULL,
  `designation` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `quantite` decimal(12,2) NOT NULL,
  `unite` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `cout_unitaire` decimal(12,3) NOT NULL,
  `cout_total` decimal(15,3) NOT NULL,
  `cod_art` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `observation` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `realisation_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  KEY `projets_consommation_realisation_id_7ffdf744_fk_projets_r` (`realisation_id`),
  CONSTRAINT `projets_consommation_realisation_id_7ffdf744_fk_projets_r` FOREIGN KEY (`realisation_id`) REFERENCES `projets_realisation` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

