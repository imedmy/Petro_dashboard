-- ============================================
-- Table Structure: detail_avis
-- Exported: 2026-12-28 09:04:26
-- ============================================

DROP TABLE IF EXISTS `detail_avis`;
CREATE TABLE `detail_avis` (
  `id` int NOT NULL AUTO_INCREMENT,
  `item` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `cod_art` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `lib_art` longtext COLLATE utf8mb4_unicode_ci,
  `qte_commande` decimal(15,3) DEFAULT NULL,
  `qte_receptionnee` decimal(15,3) NOT NULL,
  `um_commande` varchar(20) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `um_reception` varchar(20) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `observation` longtext COLLATE utf8mb4_unicode_ci,
  `avis_id` int NOT NULL,
  `conformite` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  PRIMARY KEY (`id`),
  KEY `detail_avis_avis_id_5d0365_idx` (`avis_id`,`item`),
  KEY `detail_avis_cod_art_da8ca9_idx` (`cod_art`),
  CONSTRAINT `detail_avis_avis_id_72ad7a7b_fk` FOREIGN KEY (`avis_id`) REFERENCES `avis_arrivee` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=7 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

