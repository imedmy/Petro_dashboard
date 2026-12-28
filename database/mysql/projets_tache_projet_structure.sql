-- ============================================
-- Table Structure: projets_tache_projet
-- Exported: 2026-12-28 09:04:29
-- ============================================

DROP TABLE IF EXISTS `projets_tache_projet`;
CREATE TABLE `projets_tache_projet` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `code` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `designation` varchar(200) COLLATE utf8mb4_unicode_ci NOT NULL,
  `description` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `date_debut_prevue` date DEFAULT NULL,
  `date_fin_prevue` date DEFAULT NULL,
  `date_debut_reelle` date DEFAULT NULL,
  `date_fin_reelle` date DEFAULT NULL,
  `statut` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `priorite` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `pourcentage_avancement` decimal(5,2) NOT NULL,
  `heures_prevues` decimal(8,2) NOT NULL,
  `heures_reelles` decimal(8,2) NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `ouvrage_id` bigint NOT NULL,
  `personnel_responsable_id` int DEFAULT NULL,
  `responsable_id` bigint DEFAULT NULL,
  `tache_parente_id` bigint DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `projets_tache_projet_ouvrage_id_code_478f8aee_uniq` (`ouvrage_id`,`code`),
  KEY `projets_tache_projet_personnel_responsabl_16c06d91_fk_personnel` (`personnel_responsable_id`),
  KEY `projets_tache_projet_responsable_id_06c525e2_fk_accounts_` (`responsable_id`),
  KEY `projets_tache_projet_tache_parente_id_7503a979_fk_projets_t` (`tache_parente_id`),
  CONSTRAINT `projets_tache_projet_ouvrage_id_0dc78a33_fk_projets_ouvrage_id` FOREIGN KEY (`ouvrage_id`) REFERENCES `projets_ouvrage` (`id`),
  CONSTRAINT `projets_tache_projet_personnel_responsabl_16c06d91_fk_personnel` FOREIGN KEY (`personnel_responsable_id`) REFERENCES `personnel` (`id`),
  CONSTRAINT `projets_tache_projet_responsable_id_06c525e2_fk_accounts_` FOREIGN KEY (`responsable_id`) REFERENCES `accounts_customuser` (`id`),
  CONSTRAINT `projets_tache_projet_tache_parente_id_7503a979_fk_projets_t` FOREIGN KEY (`tache_parente_id`) REFERENCES `projets_tache_projet` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

