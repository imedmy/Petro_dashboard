-- ============================================
-- Table Structure: projets_resultat
-- Exported: 2026-12-28 09:04:29
-- ============================================

DROP TABLE IF EXISTS `projets_resultat`;
CREATE TABLE `projets_resultat` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `type_resultat` varchar(30) COLLATE utf8mb4_unicode_ci NOT NULL,
  `titre` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `description` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `valeurs_mesurees` json NOT NULL,
  `valeurs_reference` json NOT NULL,
  `conforme` tinyint(1) NOT NULL,
  `ecart_constate` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `date_resultat` date NOT NULL,
  `document_joint` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `laboratoire` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `realisation_id` bigint NOT NULL,
  `realise_par_id` bigint DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `projets_resultat_realisation_id_faf5d1ce_fk_projets_r` (`realisation_id`),
  KEY `projets_resultat_realise_par_id_d1ae2014_fk_accounts_` (`realise_par_id`),
  CONSTRAINT `projets_resultat_realisation_id_faf5d1ce_fk_projets_r` FOREIGN KEY (`realisation_id`) REFERENCES `projets_realisation` (`id`),
  CONSTRAINT `projets_resultat_realise_par_id_d1ae2014_fk_accounts_` FOREIGN KEY (`realise_par_id`) REFERENCES `accounts_customuser` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

