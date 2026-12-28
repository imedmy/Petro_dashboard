-- ============================================
-- Table Structure: projets_projet
-- Exported: 2026-12-28 09:04:29
-- ============================================

DROP TABLE IF EXISTS `projets_projet`;
CREATE TABLE `projets_projet` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `reference` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `nom` varchar(200) COLLATE utf8mb4_unicode_ci NOT NULL,
  `description` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `date_debut_prevue` date DEFAULT NULL,
  `date_fin_prevue` date DEFAULT NULL,
  `date_debut_reelle` date DEFAULT NULL,
  `date_fin_reelle` date DEFAULT NULL,
  `delai_jours` int NOT NULL,
  `montant_initial` decimal(15,3) NOT NULL,
  `montant_avenants` decimal(15,3) NOT NULL,
  `montant_final` decimal(15,3) NOT NULL,
  `devise` varchar(3) COLLATE utf8mb4_unicode_ci NOT NULL,
  `statut` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `priorite` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `pourcentage_avancement` decimal(5,2) NOT NULL,
  `lieu` varchar(200) COLLATE utf8mb4_unicode_ci NOT NULL,
  `coordonnees_gps` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `actif` tinyint(1) NOT NULL,
  `chef_projet_id` bigint DEFAULT NULL,
  `created_by_id` bigint NOT NULL,
  `entreprise_principale_id` int NOT NULL,
  `maitre_oeuvre_id` int DEFAULT NULL,
  `maitre_ouvrage_id` int NOT NULL,
  `type_projet_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `reference` (`reference`),
  KEY `projets_projet_chef_projet_id_6f0a9018_fk_accounts_customuser_id` (`chef_projet_id`),
  KEY `projets_projet_created_by_id_e1c754c5_fk_accounts_customuser_id` (`created_by_id`),
  KEY `projets_projet_entreprise_principale_id_b0d942a5_fk_tiers_id` (`entreprise_principale_id`),
  KEY `projets_projet_maitre_oeuvre_id_da7f6000_fk_tiers_id` (`maitre_oeuvre_id`),
  KEY `projets_projet_maitre_ouvrage_id_afa8e71a_fk_tiers_id` (`maitre_ouvrage_id`),
  KEY `projets_projet_type_projet_id_1655dcd0_fk_projets_type_projet_id` (`type_projet_id`),
  CONSTRAINT `projets_projet_chef_projet_id_6f0a9018_fk_accounts_customuser_id` FOREIGN KEY (`chef_projet_id`) REFERENCES `accounts_customuser` (`id`),
  CONSTRAINT `projets_projet_created_by_id_e1c754c5_fk_accounts_customuser_id` FOREIGN KEY (`created_by_id`) REFERENCES `accounts_customuser` (`id`),
  CONSTRAINT `projets_projet_entreprise_principale_id_b0d942a5_fk_tiers_id` FOREIGN KEY (`entreprise_principale_id`) REFERENCES `tiers` (`id`),
  CONSTRAINT `projets_projet_maitre_oeuvre_id_da7f6000_fk_tiers_id` FOREIGN KEY (`maitre_oeuvre_id`) REFERENCES `tiers` (`id`),
  CONSTRAINT `projets_projet_maitre_ouvrage_id_afa8e71a_fk_tiers_id` FOREIGN KEY (`maitre_ouvrage_id`) REFERENCES `tiers` (`id`),
  CONSTRAINT `projets_projet_type_projet_id_1655dcd0_fk_projets_type_projet_id` FOREIGN KEY (`type_projet_id`) REFERENCES `projets_type_projet` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

