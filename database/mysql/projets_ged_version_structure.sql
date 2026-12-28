-- ============================================
-- Table Structure: projets_ged_version
-- Exported: 2026-12-28 09:04:29
-- ============================================

DROP TABLE IF EXISTS `projets_ged_version`;
CREATE TABLE `projets_ged_version` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `numero_version` int unsigned NOT NULL,
  `fichier` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `taille` bigint NOT NULL,
  `description` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `document_id` bigint NOT NULL,
  `uploaded_by_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `projets_ged_version_document_id_numero_version_e95dc3b4_uniq` (`document_id`,`numero_version`),
  KEY `projets_ged_version_uploaded_by_id_307768e8_fk_accounts_` (`uploaded_by_id`),
  CONSTRAINT `projets_ged_version_document_id_8665985c_fk_projets_g` FOREIGN KEY (`document_id`) REFERENCES `projets_ged_document` (`id`),
  CONSTRAINT `projets_ged_version_uploaded_by_id_307768e8_fk_accounts_` FOREIGN KEY (`uploaded_by_id`) REFERENCES `accounts_customuser` (`id`),
  CONSTRAINT `projets_ged_version_chk_1` CHECK ((`numero_version` >= 0))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

