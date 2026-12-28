-- ============================================
-- Table Structure: accounts_usersession
-- Exported: 2026-12-28 09:04:23
-- ============================================

DROP TABLE IF EXISTS `accounts_usersession`;
CREATE TABLE `accounts_usersession` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `session_key` varchar(40) COLLATE utf8mb4_unicode_ci NOT NULL,
  `ip_address` char(39) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `user_agent` varchar(400) COLLATE utf8mb4_unicode_ci NOT NULL,
  `login_at` datetime(6) NOT NULL,
  `last_activity` datetime(6) NOT NULL,
  `last_path` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `request_count` int unsigned NOT NULL,
  `ended_at` datetime(6) DEFAULT NULL,
  `end_reason` varchar(10) COLLATE utf8mb4_unicode_ci NOT NULL,
  `notified` tinyint(1) NOT NULL,
  `ended_by_id` bigint DEFAULT NULL,
  `user_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `session_key` (`session_key`),
  KEY `accounts_usersession_ended_by_id_3fdbe06c_fk_accounts_` (`ended_by_id`),
  KEY `accounts_usersession_user_id_567c9519_fk_accounts_customuser_id` (`user_id`),
  KEY `accounts_usersession_last_activity_fbfd1386` (`last_activity`),
  CONSTRAINT `accounts_usersession_ended_by_id_3fdbe06c_fk_accounts_` FOREIGN KEY (`ended_by_id`) REFERENCES `accounts_customuser` (`id`),
  CONSTRAINT `accounts_usersession_user_id_567c9519_fk_accounts_customuser_id` FOREIGN KEY (`user_id`) REFERENCES `accounts_customuser` (`id`),
  CONSTRAINT `accounts_usersession_chk_1` CHECK ((`request_count` >= 0))
) ENGINE=InnoDB AUTO_INCREMENT=18 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

