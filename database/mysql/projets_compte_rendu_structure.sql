-- ============================================
-- Table Structure: projets_compte_rendu
-- Exported: 2026-12-28 09:04:29
-- ============================================

DROP TABLE IF EXISTS `projets_compte_rendu`;
CREATE TABLE `projets_compte_rendu` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `numero` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `type_cr` varchar(25) COLLATE utf8mb4_unicode_ci NOT NULL,
  `date_cr` date NOT NULL,
  `periode_du` date DEFAULT NULL,
  `periode_au` date DEFAULT NULL,
  `objet` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `contenu` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `document` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `created_at` datetime(6) NOT NULL,
  `redige_par_id` bigint NOT NULL,
  `valide_par_id` bigint DEFAULT NULL,
  `projet_id` bigint NOT NULL,
  `reunion_id` bigint DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `projets_compte_rendu_redige_par_id_ec4081d5_fk_accounts_` (`redige_par_id`),
  KEY `projets_compte_rendu_valide_par_id_99cdedfc_fk_accounts_` (`valide_par_id`),
  KEY `projets_compte_rendu_projet_id_3fdb1470_fk_projets_projet_id` (`projet_id`),
  KEY `projets_compte_rendu_reunion_id_8a80be1a_fk_projets_reunion_id` (`reunion_id`),
  CONSTRAINT `projets_compte_rendu_projet_id_3fdb1470_fk_projets_projet_id` FOREIGN KEY (`projet_id`) REFERENCES `projets_projet` (`id`),
  CONSTRAINT `projets_compte_rendu_redige_par_id_ec4081d5_fk_accounts_` FOREIGN KEY (`redige_par_id`) REFERENCES `accounts_customuser` (`id`),
  CONSTRAINT `projets_compte_rendu_reunion_id_8a80be1a_fk_projets_reunion_id` FOREIGN KEY (`reunion_id`) REFERENCES `projets_reunion` (`id`),
  CONSTRAINT `projets_compte_rendu_valide_par_id_99cdedfc_fk_accounts_` FOREIGN KEY (`valide_par_id`) REFERENCES `accounts_customuser` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

