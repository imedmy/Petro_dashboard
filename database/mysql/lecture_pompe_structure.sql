-- ============================================
-- Table Structure: lecture_pompe
-- Exported: 2026-12-28 09:04:27
-- ============================================

DROP TABLE IF EXISTS `lecture_pompe`;
CREATE TABLE `lecture_pompe` (
  `id` int NOT NULL AUTO_INCREMENT,
  `date_lecture` date NOT NULL,
  `index_courant` decimal(12,1) NOT NULL,
  `consommation_depuis_derniere` decimal(12,1) DEFAULT NULL,
  `pompe_id` int NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `lecture_pompe_pompe_id_date_lecture_2a152088_uniq` (`pompe_id`,`date_lecture`),
  CONSTRAINT `lecture_pompe_pompe_id_b186e6c4_fk` FOREIGN KEY (`pompe_id`) REFERENCES `engin` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

