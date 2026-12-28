-- ============================================
-- Table Structure: projets_livrable
-- Exported: 2026-12-28 09:04:29
-- ============================================

DROP TABLE IF EXISTS `projets_livrable`;
CREATE TABLE `projets_livrable` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `designation` varchar(200) COLLATE utf8mb4_unicode_ci NOT NULL,
  `description` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `type_livrable` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `date_echeance` date NOT NULL,
  `date_livraison_reelle` date DEFAULT NULL,
  `version` int unsigned NOT NULL,
  `statut` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `document` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `created_at` datetime(6) NOT NULL,
  `valide_par_id` bigint DEFAULT NULL,
  `projet_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  KEY `projets_livrable_valide_par_id_24a9542e_fk_accounts_` (`valide_par_id`),
  KEY `projets_livrable_projet_id_d04d29f9_fk_projets_projet_id` (`projet_id`),
  CONSTRAINT `projets_livrable_projet_id_d04d29f9_fk_projets_projet_id` FOREIGN KEY (`projet_id`) REFERENCES `projets_projet` (`id`),
  CONSTRAINT `projets_livrable_valide_par_id_24a9542e_fk_accounts_` FOREIGN KEY (`valide_par_id`) REFERENCES `accounts_customuser` (`id`),
  CONSTRAINT `projets_livrable_chk_1` CHECK ((`version` >= 0))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

