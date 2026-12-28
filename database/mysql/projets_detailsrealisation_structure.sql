-- ============================================
-- Table Structure: projets_detailsrealisation
-- Exported: 2026-12-28 09:04:29
-- ============================================

DROP TABLE IF EXISTS `projets_detailsrealisation`;
CREATE TABLE `projets_detailsrealisation` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `type_detail` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `description` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `quantite` decimal(10,2) NOT NULL,
  `unite` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `prix_unitaire` decimal(12,3) NOT NULL,
  `cout_total` decimal(14,3) NOT NULL,
  `fournisseur` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `personnel` json NOT NULL,
  `document_joint` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `observation` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `engin_id` int DEFAULT NULL,
  `equipement_id` int DEFAULT NULL,
  `realisation_id` bigint NOT NULL,
  `reference_procedure_id` bigint DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `projets_detailsrealisation_engin_id_addb5007_fk_engin_id` (`engin_id`),
  KEY `projets_detailsreali_equipement_id_0b529181_fk_equipemen` (`equipement_id`),
  KEY `projets_detailsreali_realisation_id_a2ff7125_fk_projets_r` (`realisation_id`),
  KEY `projets_detailsreali_reference_procedure__7d43eaa9_fk_projets_r` (`reference_procedure_id`),
  CONSTRAINT `projets_detailsreali_equipement_id_0b529181_fk_equipemen` FOREIGN KEY (`equipement_id`) REFERENCES `equipement` (`id`),
  CONSTRAINT `projets_detailsreali_realisation_id_a2ff7125_fk_projets_r` FOREIGN KEY (`realisation_id`) REFERENCES `projets_realisation` (`id`),
  CONSTRAINT `projets_detailsreali_reference_procedure__7d43eaa9_fk_projets_r` FOREIGN KEY (`reference_procedure_id`) REFERENCES `projets_referenceprocedure` (`id`),
  CONSTRAINT `projets_detailsrealisation_engin_id_addb5007_fk_engin_id` FOREIGN KEY (`engin_id`) REFERENCES `engin` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

