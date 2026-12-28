-- ============================================
-- Table Structure: projets_realisation
-- Exported: 2026-12-28 09:04:29
-- ============================================

DROP TABLE IF EXISTS `projets_realisation`;
CREATE TABLE `projets_realisation` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `nom` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `description` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `date_debut_reelle` date DEFAULT NULL,
  `date_fin_reelle` date DEFAULT NULL,
  `statut` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `pourcentage_avancement` smallint unsigned NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `lot_id` bigint DEFAULT NULL,
  `ouvrage_id` bigint DEFAULT NULL,
  `projet_id` bigint NOT NULL,
  `responsable_id` bigint DEFAULT NULL,
  `tache_id` bigint DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `projets_realisation_lot_id_a6ec193d_fk_projets_lot_id` (`lot_id`),
  KEY `projets_realisation_ouvrage_id_62638f51_fk_projets_ouvrage_id` (`ouvrage_id`),
  KEY `projets_realisation_projet_id_86f6ca84_fk_projets_projet_id` (`projet_id`),
  KEY `projets_realisation_responsable_id_eacbb876_fk_accounts_` (`responsable_id`),
  KEY `projets_realisation_tache_id_bc9eab5e_fk_projets_tache_projet_id` (`tache_id`),
  CONSTRAINT `projets_realisation_lot_id_a6ec193d_fk_projets_lot_id` FOREIGN KEY (`lot_id`) REFERENCES `projets_lot` (`id`),
  CONSTRAINT `projets_realisation_ouvrage_id_62638f51_fk_projets_ouvrage_id` FOREIGN KEY (`ouvrage_id`) REFERENCES `projets_ouvrage` (`id`),
  CONSTRAINT `projets_realisation_projet_id_86f6ca84_fk_projets_projet_id` FOREIGN KEY (`projet_id`) REFERENCES `projets_projet` (`id`),
  CONSTRAINT `projets_realisation_responsable_id_eacbb876_fk_accounts_` FOREIGN KEY (`responsable_id`) REFERENCES `accounts_customuser` (`id`),
  CONSTRAINT `projets_realisation_tache_id_bc9eab5e_fk_projets_tache_projet_id` FOREIGN KEY (`tache_id`) REFERENCES `projets_tache_projet` (`id`),
  CONSTRAINT `projets_realisation_chk_1` CHECK ((`pourcentage_avancement` >= 0))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

