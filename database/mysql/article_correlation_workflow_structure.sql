-- ============================================
-- Table Structure: article_correlation_workflow
-- Exported: 2026-12-28 09:04:26
-- ============================================

DROP TABLE IF EXISTS `article_correlation_workflow`;
CREATE TABLE `article_correlation_workflow` (
  `id` char(32) COLLATE utf8mb4_unicode_ci NOT NULL,
  `session_key` varchar(40) COLLATE utf8mb4_unicode_ci NOT NULL,
  `cod_art` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `status` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `date_from` date NOT NULL,
  `date_to` date NOT NULL,
  `progress_percent` int NOT NULL,
  `movements_processed` int NOT NULL,
  `movements_total` int NOT NULL,
  `correlations_found` int NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `started_at` datetime(6) DEFAULT NULL,
  `completed_at` datetime(6) DEFAULT NULL,
  `error_message` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `is_incremental` tinyint(1) NOT NULL,
  `last_movement_date_processed` date DEFAULT NULL,
  `user_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  KEY `article_correlation_workflow_session_key_b0ed8f92` (`session_key`),
  KEY `article_correlation_workflow_cod_art_b3980982` (`cod_art`),
  KEY `article_cor_session_344737_idx` (`session_key`,`status`),
  KEY `article_cor_user_id_ef5f73_idx` (`user_id`,`created_at` DESC),
  KEY `article_cor_cod_art_b70ce3_idx` (`cod_art`,`status`),
  CONSTRAINT `article_correlation__user_id_cfb2e4e6_fk_accounts_` FOREIGN KEY (`user_id`) REFERENCES `accounts_customuser` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

