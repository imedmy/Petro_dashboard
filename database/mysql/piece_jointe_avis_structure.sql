-- ============================================
-- Table Structure: piece_jointe_avis
-- Exported: 2026-12-28 09:04:29
-- ============================================

DROP TABLE IF EXISTS `piece_jointe_avis`;
CREATE TABLE `piece_jointe_avis` (
  `id` int NOT NULL AUTO_INCREMENT,
  `fichier` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `nom_original` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `description` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `uploaded_at` datetime(6) NOT NULL,
  `avis_id` int NOT NULL,
  PRIMARY KEY (`id`),
  KEY `piece_jointe_avis_avis_id_04c5d1db_fk` (`avis_id`),
  CONSTRAINT `piece_jointe_avis_avis_id_04c5d1db_fk` FOREIGN KEY (`avis_id`) REFERENCES `avis_arrivee` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

