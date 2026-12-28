-- ============================================
-- Table Structure: barremage
-- Exported: 2026-12-28 09:04:26
-- ============================================

DROP TABLE IF EXISTS `barremage`;
CREATE TABLE `barremage` (
  `id` int NOT NULL AUTO_INCREMENT,
  `hauteur_cm` decimal(6,2) NOT NULL,
  `volume_litres` decimal(12,3) NOT NULL,
  `date_enregistrement` datetime(6) NOT NULL,
  `citerne_id` int NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `barremage_citerne_id_hauteur_cm_b79d195c_uniq` (`citerne_id`,`hauteur_cm`),
  CONSTRAINT `barremage_citerne_id_9e2addb7_fk` FOREIGN KEY (`citerne_id`) REFERENCES `citerne` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=644 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

