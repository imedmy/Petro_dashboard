-- ============================================
-- Table Structure: lecture_index
-- Exported: 2026-12-28 09:04:27
-- ============================================

DROP TABLE IF EXISTS `lecture_index`;
CREATE TABLE `lecture_index` (
  `id` int NOT NULL AUTO_INCREMENT,
  `date_lecture` date NOT NULL,
  `index_courant` decimal(12,1) NOT NULL,
  `engin_id` int NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `lecture_index_engin_id_date_lecture_3da698bb_uniq` (`engin_id`,`date_lecture`),
  CONSTRAINT `lecture_index_engin_id_f9fbeb5f_fk` FOREIGN KEY (`engin_id`) REFERENCES `engin` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

