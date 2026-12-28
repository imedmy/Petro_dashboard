-- ============================================
-- Table Structure: projets_lot
-- Exported: 2026-12-28 09:04:29
-- ============================================

DROP TABLE IF EXISTS `projets_lot`;
CREATE TABLE `projets_lot` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `numero` int unsigned NOT NULL,
  `designation` varchar(200) COLLATE utf8mb4_unicode_ci NOT NULL,
  `description` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `montant` decimal(15,3) NOT NULL,
  `pourcentage` decimal(5,2) NOT NULL,
  `ordre_execution` int unsigned NOT NULL,
  `date_debut` date DEFAULT NULL,
  `date_fin` date DEFAULT NULL,
  `statut` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `pourcentage_avancement` decimal(5,2) NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `projet_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `projets_lot_projet_id_numero_d2ca9b06_uniq` (`projet_id`,`numero`),
  CONSTRAINT `projets_lot_projet_id_c444698f_fk_projets_projet_id` FOREIGN KEY (`projet_id`) REFERENCES `projets_projet` (`id`),
  CONSTRAINT `projets_lot_chk_1` CHECK ((`numero` >= 0)),
  CONSTRAINT `projets_lot_chk_2` CHECK ((`ordre_execution` >= 0))
) ENGINE=InnoDB AUTO_INCREMENT=4 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

