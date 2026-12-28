-- ============================================
-- Table Structure: projets_mobilisation_materiel
-- Exported: 2026-12-28 09:04:29
-- ============================================

DROP TABLE IF EXISTS `projets_mobilisation_materiel`;
CREATE TABLE `projets_mobilisation_materiel` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `type_mobilisation` varchar(10) COLLATE utf8mb4_unicode_ci NOT NULL,
  `date_debut` date NOT NULL,
  `date_fin` date DEFAULT NULL,
  `heures_utilisees` decimal(8,2) NOT NULL,
  `cout` decimal(15,3) NOT NULL,
  `engin_id` int DEFAULT NULL,
  `equipement_id` int DEFAULT NULL,
  `projet_id` bigint NOT NULL,
  `tache_id` bigint DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `projets_mobilisation_materiel_engin_id_bacdd839_fk_engin_id` (`engin_id`),
  KEY `projets_mobilisation_equipement_id_a06c74c9_fk_equipemen` (`equipement_id`),
  KEY `projets_mobilisation_projet_id_b9754465_fk_projets_p` (`projet_id`),
  KEY `projets_mobilisation_tache_id_ecdd8a0f_fk_projets_t` (`tache_id`),
  CONSTRAINT `projets_mobilisation_equipement_id_a06c74c9_fk_equipemen` FOREIGN KEY (`equipement_id`) REFERENCES `equipement` (`id`),
  CONSTRAINT `projets_mobilisation_materiel_engin_id_bacdd839_fk_engin_id` FOREIGN KEY (`engin_id`) REFERENCES `engin` (`id`),
  CONSTRAINT `projets_mobilisation_projet_id_b9754465_fk_projets_p` FOREIGN KEY (`projet_id`) REFERENCES `projets_projet` (`id`),
  CONSTRAINT `projets_mobilisation_tache_id_ecdd8a0f_fk_projets_t` FOREIGN KEY (`tache_id`) REFERENCES `projets_tache_projet` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

