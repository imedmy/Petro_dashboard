-- ============================================
-- Table Structure: lecture_jauge
-- Exported: 2026-12-28 09:04:27
-- ============================================

DROP TABLE IF EXISTS `lecture_jauge`;
CREATE TABLE `lecture_jauge` (
  `id` int NOT NULL AUTO_INCREMENT,
  `date_lecture` date NOT NULL,
  `hauteur_cm` decimal(6,2) NOT NULL,
  `volume_litres` decimal(12,3) DEFAULT NULL,
  `citerne_id` int NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `lecture_jauge_citerne_id_date_lecture_f52a0f46_uniq` (`citerne_id`,`date_lecture`),
  CONSTRAINT `lecture_jauge_citerne_id_b305ce12_fk` FOREIGN KEY (`citerne_id`) REFERENCES `citerne` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

