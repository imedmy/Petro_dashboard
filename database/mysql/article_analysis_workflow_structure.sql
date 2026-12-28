-- ============================================
-- Table Structure: article_analysis_workflow
-- Exported: 2026-12-28 09:04:23
-- ============================================

DROP TABLE IF EXISTS `article_analysis_workflow`;
CREATE TABLE `article_analysis_workflow` (
  `id` char(32) COLLATE utf8mb4_unicode_ci NOT NULL,
  `session_key` varchar(40) COLLATE utf8mb4_unicode_ci NOT NULL,
  `cod_art` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `lib_art` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `status` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `algorithm` varchar(30) COLLATE utf8mb4_unicode_ci NOT NULL,
  `window_days` int NOT NULL,
  `min_support` decimal(5,3) NOT NULL,
  `min_confidence` decimal(5,3) NOT NULL,
  `progress_percent` int NOT NULL,
  `total_movements` int NOT NULL,
  `processed_movements` int NOT NULL,
  `total_related` int NOT NULL,
  `analysis_result` json NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `started_at` datetime(6) DEFAULT NULL,
  `completed_at` datetime(6) DEFAULT NULL,
  `expires_at` datetime(6) NOT NULL,
  `error_message` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `user_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  KEY `article_analysis_workflow_session_key_5165434c` (`session_key`),
  KEY `article_analysis_workflow_cod_art_6d429c10` (`cod_art`),
  KEY `article_ana_session_fd5d80_idx` (`session_key`,`status`),
  KEY `article_ana_user_id_4e612b_idx` (`user_id`,`created_at` DESC),
  KEY `article_ana_cod_art_d5123e_idx` (`cod_art`,`status`),
  CONSTRAINT `article_analysis_wor_user_id_b1a859b2_fk_accounts_` FOREIGN KEY (`user_id`) REFERENCES `accounts_customuser` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

