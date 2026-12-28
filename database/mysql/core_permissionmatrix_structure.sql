-- ============================================
-- Table Structure: core_permissionmatrix
-- Exported: 2026-12-28 09:04:26
-- ============================================

DROP TABLE IF EXISTS `core_permissionmatrix`;
CREATE TABLE `core_permissionmatrix` (
  `id` int NOT NULL AUTO_INCREMENT,
  `can_consulte` tinyint(1) NOT NULL,
  `can_insert` tinyint(1) NOT NULL,
  `can_update` tinyint(1) NOT NULL,
  `can_delete` tinyint(1) NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `page_id` int NOT NULL,
  `user_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `core_permissionmatrix_user_id_page_id_0e7b8575_uniq` (`user_id`,`page_id`),
  KEY `core_permissionmatrix_page_id_0393404f_fk` (`page_id`),
  CONSTRAINT `core_permissionmatrix_page_id_0393404f_fk` FOREIGN KEY (`page_id`) REFERENCES `core_page` (`id`),
  CONSTRAINT `core_permissionmatrix_user_id_b17df8cc_fk_accounts_customuser_id` FOREIGN KEY (`user_id`) REFERENCES `accounts_customuser` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=119 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

