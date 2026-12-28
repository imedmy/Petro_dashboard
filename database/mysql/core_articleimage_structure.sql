-- ============================================
-- Table Structure: core_articleimage
-- Exported: 2026-12-28 09:04:26
-- ============================================

DROP TABLE IF EXISTS `core_articleimage`;
CREATE TABLE `core_articleimage` (
  `id` int NOT NULL AUTO_INCREMENT,
  `cod_art` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `image` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `uploaded_at` datetime(6) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=25 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

