-- ============================================
-- Table Structure: projets_referenceprocedure
-- Exported: 2026-12-28 09:04:29
-- ============================================

DROP TABLE IF EXISTS `projets_referenceprocedure`;
CREATE TABLE `projets_referenceprocedure` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `code` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `nom` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `description_standard` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `criteres_qualite` json NOT NULL,
  `ressources_typiques` json NOT NULL,
  `documents_reference` json NOT NULL,
  `actif` tinyint(1) NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `domaine_id` bigint DEFAULT NULL,
  `details_attendus` json NOT NULL DEFAULT (_utf8mb4'[]'),
  PRIMARY KEY (`id`),
  UNIQUE KEY `code` (`code`),
  KEY `projets_referencepro_domaine_id_ccf2c242_fk_projets_d` (`domaine_id`),
  CONSTRAINT `projets_referencepro_domaine_id_ccf2c242_fk_projets_d` FOREIGN KEY (`domaine_id`) REFERENCES `projets_domaine_competence` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

