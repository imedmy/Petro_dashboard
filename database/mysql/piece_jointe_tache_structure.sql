-- ============================================
-- Table Structure: piece_jointe_tache
-- Exported: 2026-12-28 09:04:29
-- ============================================

DROP TABLE IF EXISTS `piece_jointe_tache`;
CREATE TABLE `piece_jointe_tache` (
  `id` int NOT NULL AUTO_INCREMENT,
  `fichier` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `nom_original` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `description` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `uploaded_at` datetime(6) NOT NULL,
  `tache_id` int NOT NULL,
  PRIMARY KEY (`id`),
  KEY `piece_jointe_tache_tache_id_4fcb7044_fk` (`tache_id`),
  CONSTRAINT `piece_jointe_tache_tache_id_4fcb7044_fk` FOREIGN KEY (`tache_id`) REFERENCES `tache` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

