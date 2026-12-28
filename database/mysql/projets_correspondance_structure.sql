-- ============================================
-- Table Structure: projets_correspondance
-- Exported: 2026-12-28 09:04:29
-- ============================================

DROP TABLE IF EXISTS `projets_correspondance`;
CREATE TABLE `projets_correspondance` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `reference` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `type_correspondance` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `direction` varchar(10) COLLATE utf8mb4_unicode_ci NOT NULL,
  `date_document` date NOT NULL,
  `date_reception_envoi` date NOT NULL,
  `expediteur` varchar(200) COLLATE utf8mb4_unicode_ci NOT NULL,
  `destinataire` varchar(200) COLLATE utf8mb4_unicode_ci NOT NULL,
  `objet` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `contenu` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `document` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `created_at` datetime(6) NOT NULL,
  `correspondance_parente_id` bigint DEFAULT NULL,
  `created_by_id` bigint NOT NULL,
  `projet_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  KEY `projets_correspondan_correspondance_paren_aa4e0b1d_fk_projets_c` (`correspondance_parente_id`),
  KEY `projets_correspondan_created_by_id_34151554_fk_accounts_` (`created_by_id`),
  KEY `projets_correspondance_projet_id_9b1e19bf_fk_projets_projet_id` (`projet_id`),
  CONSTRAINT `projets_correspondan_correspondance_paren_aa4e0b1d_fk_projets_c` FOREIGN KEY (`correspondance_parente_id`) REFERENCES `projets_correspondance` (`id`),
  CONSTRAINT `projets_correspondan_created_by_id_34151554_fk_accounts_` FOREIGN KEY (`created_by_id`) REFERENCES `accounts_customuser` (`id`),
  CONSTRAINT `projets_correspondance_projet_id_9b1e19bf_fk_projets_projet_id` FOREIGN KEY (`projet_id`) REFERENCES `projets_projet` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

