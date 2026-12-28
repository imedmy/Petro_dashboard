-- ============================================
-- Table Structure: projets_avenant
-- Exported: 2026-12-28 09:04:29
-- ============================================

DROP TABLE IF EXISTS `projets_avenant`;
CREATE TABLE `projets_avenant` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `numero` int unsigned NOT NULL,
  `objet` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `motif` varchar(30) COLLATE utf8mb4_unicode_ci NOT NULL,
  `motif_detail` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `montant_avenant` decimal(15,3) NOT NULL,
  `delai_supplementaire` int NOT NULL,
  `pourcentage_revision` decimal(5,2) NOT NULL,
  `date_signature` date DEFAULT NULL,
  `statut` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `document` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `contrat_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `projets_avenant_contrat_id_numero_780158b3_uniq` (`contrat_id`,`numero`),
  CONSTRAINT `projets_avenant_contrat_id_6f56404d_fk_projets_contrat_id` FOREIGN KEY (`contrat_id`) REFERENCES `projets_contrat` (`id`),
  CONSTRAINT `projets_avenant_chk_1` CHECK ((`numero` >= 0))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

