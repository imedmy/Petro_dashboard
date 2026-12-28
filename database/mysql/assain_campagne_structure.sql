-- ============================================
-- Table Structure: assain_campagne
-- Exported: 2026-12-28 09:04:26
-- ============================================

DROP TABLE IF EXISTS `assain_campagne`;
CREATE TABLE `assain_campagne` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `annee` smallint unsigned NOT NULL,
  `libelle` varchar(200) COLLATE utf8mb4_unicode_ci NOT NULL,
  `statut` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `date_debut` date DEFAULT NULL,
  `date_cloture` date DEFAULT NULL,
  `criteres` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `observation` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `created_by_id` bigint DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `annee` (`annee`),
  KEY `assain_campagne_created_by_id_90ef3969_fk_accounts_customuser_id` (`created_by_id`),
  CONSTRAINT `assain_campagne_created_by_id_90ef3969_fk_accounts_customuser_id` FOREIGN KEY (`created_by_id`) REFERENCES `accounts_customuser` (`id`),
  CONSTRAINT `assain_campagne_chk_1` CHECK ((`annee` >= 0))
) ENGINE=InnoDB AUTO_INCREMENT=4 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

