-- ============================================
-- Table Structure: projets_ged_document
-- Exported: 2026-12-28 09:04:29
-- ============================================

DROP TABLE IF EXISTS `projets_ged_document`;
CREATE TABLE `projets_ged_document` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `titre` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `reference` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `categorie` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `description` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `version_courante` int unsigned NOT NULL,
  `fichier` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `taille` bigint NOT NULL,
  `type_mime` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `statut` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `linked_model` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `linked_id` int unsigned DEFAULT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `uploaded_by_id` bigint NOT NULL,
  `projet_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  KEY `projets_ged_document_uploaded_by_id_252bc214_fk_accounts_` (`uploaded_by_id`),
  KEY `projets_ged_document_projet_id_dae046d7_fk_projets_projet_id` (`projet_id`),
  CONSTRAINT `projets_ged_document_projet_id_dae046d7_fk_projets_projet_id` FOREIGN KEY (`projet_id`) REFERENCES `projets_projet` (`id`),
  CONSTRAINT `projets_ged_document_uploaded_by_id_252bc214_fk_accounts_` FOREIGN KEY (`uploaded_by_id`) REFERENCES `accounts_customuser` (`id`),
  CONSTRAINT `projets_ged_document_chk_1` CHECK ((`version_courante` >= 0)),
  CONSTRAINT `projets_ged_document_chk_2` CHECK ((`linked_id` >= 0))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

