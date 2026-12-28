-- ============================================
-- Table Structure: article_sequence_pattern
-- Exported: 2026-12-28 09:04:26
-- ============================================

DROP TABLE IF EXISTS `article_sequence_pattern`;
CREATE TABLE `article_sequence_pattern` (
  `id` int NOT NULL AUTO_INCREMENT,
  `cod_art_ref` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `cod_art_related` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `support_count` int NOT NULL,
  `support_percent` decimal(5,2) NOT NULL,
  `confidence_percent` decimal(5,2) NOT NULL,
  `lift_ratio` decimal(10,4) NOT NULL,
  `avg_time_gap_hours` decimal(10,2) NOT NULL,
  `sequence_order` varchar(15) COLLATE utf8mb4_unicode_ci NOT NULL,
  `date_min` date NOT NULL,
  `date_max` date NOT NULL,
  `confidence_level` varchar(10) COLLATE utf8mb4_unicode_ci NOT NULL,
  `created_at` datetime(6) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `article_sequence_pattern_cod_art_ref_cod_art_rela_32e39b6a_uniq` (`cod_art_ref`,`cod_art_related`,`date_min`,`date_max`),
  KEY `article_sequence_pattern_cod_art_ref_e3b4640b` (`cod_art_ref`),
  KEY `article_sequence_pattern_cod_art_related_3fd729b6` (`cod_art_related`),
  KEY `article_seq_cod_art_3f3e63_idx` (`cod_art_ref`,`confidence_level`),
  KEY `article_seq_support_2b0583_idx` (`support_percent`,`confidence_percent` DESC)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

