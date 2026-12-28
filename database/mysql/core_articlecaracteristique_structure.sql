-- ============================================
-- Table Structure: core_articlecaracteristique
-- Exported: 2026-12-28 09:04:26
-- ============================================

DROP TABLE IF EXISTS `core_articlecaracteristique`;
CREATE TABLE `core_articlecaracteristique` (
  `id` int NOT NULL AUTO_INCREMENT,
  `cod_art` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `valeur` longtext COLLATE utf8mb4_unicode_ci,
  `caracteristique_id` int NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `core_articlecaracteristi_cod_art_caracteristique__9b2e0002_uniq` (`cod_art`,`caracteristique_id`),
  KEY `core_articlecaracteristique_caracteristique_id_5e81bbf9_fk` (`caracteristique_id`),
  CONSTRAINT `core_articlecaracteristique_caracteristique_id_5e81bbf9_fk` FOREIGN KEY (`caracteristique_id`) REFERENCES `core_caracteristique` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=19 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

