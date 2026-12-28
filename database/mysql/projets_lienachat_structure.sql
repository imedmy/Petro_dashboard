-- ============================================
-- Table Structure: projets_lienachat
-- Exported: 2026-12-28 09:04:29
-- ============================================

DROP TABLE IF EXISTS `projets_lienachat`;
CREATE TABLE `projets_lienachat` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `numero_bc` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `date_bc` date DEFAULT NULL,
  `fournisseur` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `montant_prevu` decimal(15,3) NOT NULL,
  `montant_reel` decimal(15,3) NOT NULL,
  `statut_livraison` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `date_livraison_prevue` date DEFAULT NULL,
  `date_livraison_reelle` date DEFAULT NULL,
  `document_bc` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `observation` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `detail_realisation_id` bigint DEFAULT NULL,
  `realisation_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  KEY `projets_lienachat_detail_realisation_i_4433cb92_fk_projets_d` (`detail_realisation_id`),
  KEY `projets_lienachat_realisation_id_d6bf0921_fk_projets_r` (`realisation_id`),
  CONSTRAINT `projets_lienachat_detail_realisation_i_4433cb92_fk_projets_d` FOREIGN KEY (`detail_realisation_id`) REFERENCES `projets_detailsrealisation` (`id`),
  CONSTRAINT `projets_lienachat_realisation_id_d6bf0921_fk_projets_r` FOREIGN KEY (`realisation_id`) REFERENCES `projets_realisation` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

