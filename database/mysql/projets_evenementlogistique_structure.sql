-- ============================================
-- Table Structure: projets_evenementlogistique
-- Exported: 2026-12-28 09:04:29
-- ============================================

DROP TABLE IF EXISTS `projets_evenementlogistique`;
CREATE TABLE `projets_evenementlogistique` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `type_evenement` varchar(30) COLLATE utf8mb4_unicode_ci NOT NULL,
  `date_evenement` datetime(6) NOT NULL,
  `description` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `impact_delai_jours` double NOT NULL,
  `document_joint` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `created_at` datetime(6) NOT NULL,
  `declare_par_id` bigint DEFAULT NULL,
  `engin_id` int DEFAULT NULL,
  `equipement_id` int DEFAULT NULL,
  `projet_id` bigint NOT NULL,
  `realisation_id` bigint DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `projets_evenementlog_declare_par_id_1cd80d8b_fk_accounts_` (`declare_par_id`),
  KEY `projets_evenementlogistique_engin_id_d00778c6_fk_engin_id` (`engin_id`),
  KEY `projets_evenementlog_equipement_id_9b51f826_fk_equipemen` (`equipement_id`),
  KEY `projets_evenementlog_projet_id_423e706b_fk_projets_p` (`projet_id`),
  KEY `projets_evenementlog_realisation_id_3b188e5f_fk_projets_r` (`realisation_id`),
  CONSTRAINT `projets_evenementlog_declare_par_id_1cd80d8b_fk_accounts_` FOREIGN KEY (`declare_par_id`) REFERENCES `accounts_customuser` (`id`),
  CONSTRAINT `projets_evenementlog_equipement_id_9b51f826_fk_equipemen` FOREIGN KEY (`equipement_id`) REFERENCES `equipement` (`id`),
  CONSTRAINT `projets_evenementlog_projet_id_423e706b_fk_projets_p` FOREIGN KEY (`projet_id`) REFERENCES `projets_projet` (`id`),
  CONSTRAINT `projets_evenementlog_realisation_id_3b188e5f_fk_projets_r` FOREIGN KEY (`realisation_id`) REFERENCES `projets_realisation` (`id`),
  CONSTRAINT `projets_evenementlogistique_engin_id_d00778c6_fk_engin_id` FOREIGN KEY (`engin_id`) REFERENCES `engin` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

