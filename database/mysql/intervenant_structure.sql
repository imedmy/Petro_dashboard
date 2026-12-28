-- ============================================
-- Table Structure: intervenant
-- Exported: 2026-12-28 09:04:27
-- ============================================

DROP TABLE IF EXISTS `intervenant`;
CREATE TABLE `intervenant` (
  `id` int NOT NULL AUTO_INCREMENT,
  `role` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `personnel_id` int DEFAULT NULL,
  `tache_id` int NOT NULL,
  `tiers_id` int DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `intervenant_personnel_id_548de13b_fk` (`personnel_id`),
  KEY `intervenant_tache_id_5d1e8c5a_fk` (`tache_id`),
  KEY `intervenant_tiers_id_31108e38_fk` (`tiers_id`),
  CONSTRAINT `intervenant_personnel_id_548de13b_fk` FOREIGN KEY (`personnel_id`) REFERENCES `personnel` (`id`),
  CONSTRAINT `intervenant_tache_id_5d1e8c5a_fk` FOREIGN KEY (`tache_id`) REFERENCES `tache` (`id`),
  CONSTRAINT `intervenant_tiers_id_31108e38_fk` FOREIGN KEY (`tiers_id`) REFERENCES `tiers` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=3 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

