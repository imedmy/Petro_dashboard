-- ============================================
-- Table Structure: notification
-- Exported: 2026-12-28 09:04:27
-- ============================================

DROP TABLE IF EXISTS `notification`;
CREATE TABLE `notification` (
  `id` int NOT NULL AUTO_INCREMENT,
  `user_id` int NOT NULL,
  `type` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `message` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `is_read` tinyint(1) NOT NULL DEFAULT '0',
  `created_at` datetime(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  `related_tache_id` int DEFAULT NULL,
  `related_article` varchar(50) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `notification_user_id_fk` (`user_id`),
  KEY `notification_related_tache_id_fk` (`related_tache_id`),
  CONSTRAINT `notification_related_tache_id_5ff9e948_fk` FOREIGN KEY (`related_tache_id`) REFERENCES `tache` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=110741 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

