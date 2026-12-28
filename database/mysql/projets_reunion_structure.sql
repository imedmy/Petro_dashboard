-- ============================================
-- Table Structure: projets_reunion
-- Exported: 2026-12-28 09:04:29
-- ============================================

DROP TABLE IF EXISTS `projets_reunion`;
CREATE TABLE `projets_reunion` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `numero` int unsigned NOT NULL,
  `type_reunion` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `objet` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `date_reunion` datetime(6) NOT NULL,
  `lieu` varchar(200) COLLATE utf8mb4_unicode_ci NOT NULL,
  `duree_heures` decimal(4,1) NOT NULL,
  `participants` json NOT NULL,
  `ordre_jour` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `decisions` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `document` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `created_at` datetime(6) NOT NULL,
  `animateur_id` bigint DEFAULT NULL,
  `projet_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `projets_reunion_projet_id_numero_8bcab94b_uniq` (`projet_id`,`numero`),
  KEY `projets_reunion_animateur_id_d8dc7210_fk_accounts_customuser_id` (`animateur_id`),
  CONSTRAINT `projets_reunion_animateur_id_d8dc7210_fk_accounts_customuser_id` FOREIGN KEY (`animateur_id`) REFERENCES `accounts_customuser` (`id`),
  CONSTRAINT `projets_reunion_projet_id_79522367_fk_projets_projet_id` FOREIGN KEY (`projet_id`) REFERENCES `projets_projet` (`id`),
  CONSTRAINT `projets_reunion_chk_1` CHECK ((`numero` >= 0))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

