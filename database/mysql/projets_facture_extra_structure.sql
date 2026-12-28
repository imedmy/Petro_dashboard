-- ============================================
-- Table Structure: projets_facture_extra
-- Exported: 2026-12-28 09:04:29
-- ============================================

DROP TABLE IF EXISTS `projets_facture_extra`;
CREATE TABLE `projets_facture_extra` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `numero` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `reference_os` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `description` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `justification` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `montant_ht` decimal(15,3) NOT NULL,
  `tva_taux` decimal(5,2) NOT NULL,
  `tva_montant` decimal(15,3) NOT NULL,
  `montant_ttc` decimal(15,3) NOT NULL,
  `statut` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `date_facture` date NOT NULL,
  `document` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `created_at` datetime(6) NOT NULL,
  `approuvee_par_id` bigint DEFAULT NULL,
  `projet_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  KEY `projets_facture_extr_approuvee_par_id_33f2f09f_fk_accounts_` (`approuvee_par_id`),
  KEY `projets_facture_extra_projet_id_4f31f1b3_fk_projets_projet_id` (`projet_id`),
  CONSTRAINT `projets_facture_extr_approuvee_par_id_33f2f09f_fk_accounts_` FOREIGN KEY (`approuvee_par_id`) REFERENCES `accounts_customuser` (`id`),
  CONSTRAINT `projets_facture_extra_projet_id_4f31f1b3_fk_projets_projet_id` FOREIGN KEY (`projet_id`) REFERENCES `projets_projet` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

