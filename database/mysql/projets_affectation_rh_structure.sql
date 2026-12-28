-- ============================================
-- Table Structure: projets_affectation_rh
-- Exported: 2026-12-28 09:04:29
-- ============================================

DROP TABLE IF EXISTS `projets_affectation_rh`;
CREATE TABLE `projets_affectation_rh` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `role` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `date_debut` date NOT NULL,
  `date_fin` date DEFAULT NULL,
  `pourcentage_temps` decimal(5,2) NOT NULL,
  `heures_prevues` decimal(8,2) NOT NULL,
  `heures_reelles` decimal(8,2) NOT NULL,
  `personnel_id` int NOT NULL,
  `projet_id` bigint NOT NULL,
  `tache_id` bigint DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `projets_affectation_rh_personnel_id_6f7d146f_fk_personnel_id` (`personnel_id`),
  KEY `projets_affectation_rh_projet_id_aaf6c303_fk_projets_projet_id` (`projet_id`),
  KEY `projets_affectation__tache_id_61347095_fk_projets_t` (`tache_id`),
  CONSTRAINT `projets_affectation__tache_id_61347095_fk_projets_t` FOREIGN KEY (`tache_id`) REFERENCES `projets_tache_projet` (`id`),
  CONSTRAINT `projets_affectation_rh_personnel_id_6f7d146f_fk_personnel_id` FOREIGN KEY (`personnel_id`) REFERENCES `personnel` (`id`),
  CONSTRAINT `projets_affectation_rh_projet_id_aaf6c303_fk_projets_projet_id` FOREIGN KEY (`projet_id`) REFERENCES `projets_projet` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

