-- ============================================
-- Table Structure: citerne
-- Exported: 2026-12-28 09:04:26
-- ============================================

DROP TABLE IF EXISTS `citerne`;
CREATE TABLE `citerne` (
  `id` int NOT NULL AUTO_INCREMENT,
  `code_citerne` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `nom` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `type_citerne` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `diametre_cm` decimal(8,2) DEFAULT NULL,
  `longueur_cm` decimal(8,2) DEFAULT NULL,
  `epaisseur_cm` decimal(8,2) DEFAULT NULL,
  `cod_art_fluide` varchar(50) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `libelle_fluide` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `actif` tinyint(1) NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `code_citerne` (`code_citerne`)
) ENGINE=InnoDB AUTO_INCREMENT=8 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

