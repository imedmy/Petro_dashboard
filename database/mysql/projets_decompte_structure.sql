-- ============================================
-- Table Structure: projets_decompte
-- Exported: 2026-12-28 09:04:29
-- ============================================

DROP TABLE IF EXISTS `projets_decompte`;
CREATE TABLE `projets_decompte` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `numero` int unsigned NOT NULL,
  `type_decompte` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `date_decompte` date NOT NULL,
  `montant_brut` decimal(15,3) NOT NULL,
  `retenue_garantie` decimal(15,3) NOT NULL,
  `penalites` decimal(15,3) NOT NULL,
  `tva_taux` decimal(5,2) NOT NULL,
  `tva_montant` decimal(15,3) NOT NULL,
  `montant_net` decimal(15,3) NOT NULL,
  `statut` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `observations` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `document` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `date_paiement` date DEFAULT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `valide_par_id` bigint DEFAULT NULL,
  `projet_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `projets_decompte_projet_id_numero_07d74cab_uniq` (`projet_id`,`numero`),
  KEY `projets_decompte_valide_par_id_214a6017_fk_accounts_` (`valide_par_id`),
  CONSTRAINT `projets_decompte_projet_id_964b87f2_fk_projets_projet_id` FOREIGN KEY (`projet_id`) REFERENCES `projets_projet` (`id`),
  CONSTRAINT `projets_decompte_valide_par_id_214a6017_fk_accounts_` FOREIGN KEY (`valide_par_id`) REFERENCES `accounts_customuser` (`id`),
  CONSTRAINT `projets_decompte_chk_1` CHECK ((`numero` >= 0))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

