-- ============================================
-- Table Structure: article_correlation
-- Exported: 2026-12-28 09:04:23
-- ============================================

DROP TABLE IF EXISTS `article_correlation`;
CREATE TABLE `article_correlation` (
  `id` int NOT NULL AUTO_INCREMENT,
  `cod_art_ref` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `cod_art_related` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `support_count` int NOT NULL,
  `support_percent` decimal(5,2) NOT NULL,
  `confidence_percent` decimal(5,2) NOT NULL,
  `lift_ratio` decimal(10,4) NOT NULL,
  `avg_time_gap_hours` decimal(10,2) NOT NULL,
  `sequence_order` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `date_min` date NOT NULL,
  `date_max` date NOT NULL,
  `last_updated` datetime(6) NOT NULL,
  `last_movement_date` date DEFAULT NULL,
  `confidence_level` varchar(10) COLLATE utf8mb4_unicode_ci NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  `is_verified` tinyint(1) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `article_correlation_cod_art_ref_cod_art_rela_956db292_uniq` (`cod_art_ref`,`cod_art_related`,`date_min`,`date_max`),
  KEY `article_correlation_cod_art_ref_9ac95e82` (`cod_art_ref`),
  KEY `article_correlation_cod_art_related_e33b24b3` (`cod_art_related`),
  KEY `article_cor_cod_art_318f34_idx` (`cod_art_ref`,`confidence_level`),
  KEY `article_cor_support_4989b6_idx` (`support_percent`,`confidence_percent` DESC),
  KEY `article_cor_last_up_51a821_idx` (`last_updated`),
  KEY `article_cor_cod_art_3b729d_idx` (`cod_art_ref`,`is_active`)
) ENGINE=InnoDB AUTO_INCREMENT=64764 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

