-- ============================================
-- Table Structure: tache
-- Exported: 2026-12-28 09:04:50
-- ============================================

DROP TABLE IF EXISTS `tache`;
CREATE TABLE `tache` (
  `id` int NOT NULL AUTO_INCREMENT,
  `libelle` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `description` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `date_prevue` date NOT NULL,
  `observation` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `delai_repetition` int unsigned NOT NULL,
  `etat` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `planning_id` int DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `tache_planning_id_d13aab34_fk` (`planning_id`),
  CONSTRAINT `tache_planning_id_d13aab34_fk` FOREIGN KEY (`planning_id`) REFERENCES `planning_tache` (`id`),
  CONSTRAINT `tache_chk_1` CHECK ((`delai_repetition` >= 0))
) ENGINE=InnoDB AUTO_INCREMENT=3 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

