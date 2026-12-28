-- ============================================
-- Table Structure: projets_tache_projet_dependances
-- Exported: 2026-12-28 09:04:29
-- ============================================

DROP TABLE IF EXISTS `projets_tache_projet_dependances`;
CREATE TABLE `projets_tache_projet_dependances` (
  `id` int NOT NULL AUTO_INCREMENT,
  `from_tacheprojet_id` bigint NOT NULL,
  `to_tacheprojet_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `projets_tache_projet_dep_from_tacheprojet_id_to_t_e64ae845_uniq` (`from_tacheprojet_id`,`to_tacheprojet_id`),
  KEY `projets_tache_projet_to_tacheprojet_id_b7a3e982_fk_projets_t` (`to_tacheprojet_id`),
  CONSTRAINT `projets_tache_projet_from_tacheprojet_id_003d101c_fk_projets_t` FOREIGN KEY (`from_tacheprojet_id`) REFERENCES `projets_tache_projet` (`id`),
  CONSTRAINT `projets_tache_projet_to_tacheprojet_id_b7a3e982_fk_projets_t` FOREIGN KEY (`to_tacheprojet_id`) REFERENCES `projets_tache_projet` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

