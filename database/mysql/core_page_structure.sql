-- ============================================
-- Table Structure: core_page
-- Exported: 2026-12-28 09:04:26
-- ============================================

DROP TABLE IF EXISTS `core_page`;
CREATE TABLE `core_page` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name_fr` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `name_ar` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `url_name` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `order` int NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `module_id` int DEFAULT NULL,
  `icon` varchar(60) COLLATE utf8mb4_unicode_ci NOT NULL,
  `route_name` varchar(120) COLLATE utf8mb4_unicode_ci NOT NULL,
  `route_args` varchar(120) COLLATE utf8mb4_unicode_ci NOT NULL,
  `route_patterns` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `show_in_menu` tinyint(1) NOT NULL,
  `aliases` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `url_name` (`url_name`),
  KEY `core_page_module_id_22d87b4a_fk_core_module_id` (`module_id`),
  CONSTRAINT `core_page_module_id_22d87b4a_fk_core_module_id` FOREIGN KEY (`module_id`) REFERENCES `core_module` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=52 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

