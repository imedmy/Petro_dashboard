-- ============================================
-- Table Structure: projets_suspension
-- Exported: 2026-12-28 09:04:29
-- ============================================

DROP TABLE IF EXISTS `projets_suspension`;
CREATE TABLE `projets_suspension` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `motif` varchar(25) COLLATE utf8mb4_unicode_ci NOT NULL,
  `motif_detail` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `date_debut` date NOT NULL,
  `date_fin_prevue` date DEFAULT NULL,
  `date_fin_reelle` date DEFAULT NULL,
  `delai_accorde` int NOT NULL,
  `reference_os` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `document` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `created_at` datetime(6) NOT NULL,
  `projet_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  KEY `projets_suspension_projet_id_55fe111a_fk_projets_projet_id` (`projet_id`),
  CONSTRAINT `projets_suspension_projet_id_55fe111a_fk_projets_projet_id` FOREIGN KEY (`projet_id`) REFERENCES `projets_projet` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

