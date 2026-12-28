-- ============================================
-- Table Structure: core_piecejointeetape
-- Exported: 2026-12-28 09:04:26
-- ============================================

DROP TABLE IF EXISTS `core_piecejointeetape`;
CREATE TABLE `core_piecejointeetape` (
  `id` int NOT NULL AUTO_INCREMENT,
  `fichier` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `nom_original` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `date_upload` datetime(6) NOT NULL,
  `description` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `etape_id` int NOT NULL,
  PRIMARY KEY (`id`),
  KEY `core_piecejointeetape_etape_id_9cafb485_fk` (`etape_id`),
  CONSTRAINT `core_piecejointeetape_etape_id_9cafb485_fk` FOREIGN KEY (`etape_id`) REFERENCES `suivi_dossier` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=13 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

