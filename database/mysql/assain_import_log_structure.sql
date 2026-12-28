-- ============================================
-- Table Structure: assain_import_log
-- Exported: 2026-12-28 09:04:26
-- ============================================

DROP TABLE IF EXISTS `assain_import_log`;
CREATE TABLE `assain_import_log` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `fichier` varchar(200) COLLATE utf8mb4_unicode_ci NOT NULL,
  `nb_lignes` int unsigned NOT NULL,
  `nb_colis` int unsigned NOT NULL,
  `statut` varchar(10) COLLATE utf8mb4_unicode_ci NOT NULL,
  `message` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `campagne_id` bigint DEFAULT NULL,
  `created_by_id` bigint DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `assain_import_log_campagne_id_9a09d860_fk_assain_campagne_id` (`campagne_id`),
  KEY `assain_import_log_created_by_id_44b51506_fk_accounts_` (`created_by_id`),
  CONSTRAINT `assain_import_log_campagne_id_9a09d860_fk_assain_campagne_id` FOREIGN KEY (`campagne_id`) REFERENCES `assain_campagne` (`id`),
  CONSTRAINT `assain_import_log_created_by_id_44b51506_fk_accounts_` FOREIGN KEY (`created_by_id`) REFERENCES `accounts_customuser` (`id`),
  CONSTRAINT `assain_import_log_chk_1` CHECK ((`nb_lignes` >= 0)),
  CONSTRAINT `assain_import_log_chk_2` CHECK ((`nb_colis` >= 0))
) ENGINE=InnoDB AUTO_INCREMENT=5 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

