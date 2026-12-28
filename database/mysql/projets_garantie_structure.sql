-- ============================================
-- Table Structure: projets_garantie
-- Exported: 2026-12-28 09:04:29
-- ============================================

DROP TABLE IF EXISTS `projets_garantie`;
CREATE TABLE `projets_garantie` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `type_garantie` varchar(30) COLLATE utf8mb4_unicode_ci NOT NULL,
  `reference` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `organisme_garant` varchar(200) COLLATE utf8mb4_unicode_ci NOT NULL,
  `montant` decimal(15,3) NOT NULL,
  `date_emission` date NOT NULL,
  `date_expiration` date NOT NULL,
  `statut` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `document` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `observations` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `projet_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  KEY `projets_garantie_projet_id_a05f682e_fk_projets_projet_id` (`projet_id`),
  CONSTRAINT `projets_garantie_projet_id_a05f682e_fk_projets_projet_id` FOREIGN KEY (`projet_id`) REFERENCES `projets_projet` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

