-- ============================================
-- Table Structure: core_caracteristique
-- Exported: 2026-12-28 09:04:26
-- ============================================

DROP TABLE IF EXISTS `core_caracteristique`;
CREATE TABLE `core_caracteristique` (
  `id` int NOT NULL AUTO_INCREMENT,
  `nom` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `type_valeur` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `unite` varchar(20) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `utilisable_dans_recherche` tinyint(1) NOT NULL,
  `parent_id` int DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `core_caracteristique_parent_id_e307f882_fk` (`parent_id`),
  CONSTRAINT `core_caracteristique_parent_id_e307f882_fk` FOREIGN KEY (`parent_id`) REFERENCES `core_caracteristique` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=134 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

