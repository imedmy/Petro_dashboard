-- ============================================
-- Table Structure: assain_colis
-- Exported: 2026-12-28 09:04:26
-- ============================================

DROP TABLE IF EXISTS `assain_colis`;
CREATE TABLE `assain_colis` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `code` varchar(40) COLLATE utf8mb4_unicode_ci NOT NULL,
  `type_colis` varchar(40) COLLATE utf8mb4_unicode_ci NOT NULL,
  `lieu` varchar(80) COLLATE utf8mb4_unicode_ci NOT NULL,
  `lot` varchar(80) COLLATE utf8mb4_unicode_ci NOT NULL,
  `origine` varchar(10) COLLATE utf8mb4_unicode_ci NOT NULL,
  `observation` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `campagne_id` bigint NOT NULL,
  `parent_id` bigint DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `assain_colis_campagne_id_code_618f781e_uniq` (`campagne_id`,`code`),
  KEY `assain_colis_parent_id_58a6527b_fk_assain_colis_id` (`parent_id`),
  CONSTRAINT `assain_colis_campagne_id_02227239_fk_assain_campagne_id` FOREIGN KEY (`campagne_id`) REFERENCES `assain_campagne` (`id`),
  CONSTRAINT `assain_colis_parent_id_58a6527b_fk_assain_colis_id` FOREIGN KEY (`parent_id`) REFERENCES `assain_colis` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=249 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

