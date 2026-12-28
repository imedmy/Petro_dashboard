-- ============================================
-- Table Structure: core_articlefamily
-- Exported: 2026-12-28 09:04:26
-- ============================================

DROP TABLE IF EXISTS `core_articlefamily`;
CREATE TABLE `core_articlefamily` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(200) COLLATE utf8mb4_unicode_ci NOT NULL,
  `description` longtext COLLATE utf8mb4_unicode_ci,
  `parent_id` int DEFAULT NULL,
  `code_segment` varchar(5) COLLATE utf8mb4_unicode_ci NOT NULL,
  `full_code` varchar(9) COLLATE utf8mb4_unicode_ci NOT NULL,
  PRIMARY KEY (`id`),
  KEY `core_articlefamily_full_code_d0c82f32` (`full_code`),
  KEY `core_articlefamily_parent_id_24479077_fk` (`parent_id`),
  CONSTRAINT `core_articlefamily_parent_id_24479077_fk` FOREIGN KEY (`parent_id`) REFERENCES `core_articlefamily` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=154 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

