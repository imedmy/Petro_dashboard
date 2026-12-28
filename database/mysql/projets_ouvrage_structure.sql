-- ============================================
-- Table Structure: projets_ouvrage
-- Exported: 2026-12-28 09:04:29
-- ============================================

DROP TABLE IF EXISTS `projets_ouvrage`;
CREATE TABLE `projets_ouvrage` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `code` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `designation` varchar(200) COLLATE utf8mb4_unicode_ci NOT NULL,
  `description` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `type_ouvrage` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `quantite` decimal(12,3) NOT NULL,
  `prix_unitaire` decimal(12,3) NOT NULL,
  `montant` decimal(15,3) NOT NULL,
  `date_debut` date DEFAULT NULL,
  `date_fin` date DEFAULT NULL,
  `statut` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `pourcentage_avancement` decimal(5,2) NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `lot_id` bigint NOT NULL,
  `unite_id` bigint DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `projets_ouvrage_lot_id_code_bb9f9e11_uniq` (`lot_id`,`code`),
  KEY `projets_ouvrage_unite_id_231a93bc_fk_projets_unite_id` (`unite_id`),
  CONSTRAINT `projets_ouvrage_lot_id_c8b5af9d_fk_projets_lot_id` FOREIGN KEY (`lot_id`) REFERENCES `projets_lot` (`id`),
  CONSTRAINT `projets_ouvrage_unite_id_231a93bc_fk_projets_unite_id` FOREIGN KEY (`unite_id`) REFERENCES `projets_unite` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

