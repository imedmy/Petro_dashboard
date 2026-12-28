-- ============================================
-- Table Structure: projets_article_bordereau
-- Exported: 2026-12-28 09:04:29
-- ============================================

DROP TABLE IF EXISTS `projets_article_bordereau`;
CREATE TABLE `projets_article_bordereau` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `code_bordereau` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `designation` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `description` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `type_article` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `quantite_prevue` decimal(12,3) NOT NULL,
  `quantite_realisee` decimal(12,3) NOT NULL,
  `quantite_contradictoire` decimal(12,3) NOT NULL,
  `prix_unitaire` decimal(12,3) NOT NULL,
  `montant_partiel` decimal(15,3) NOT NULL,
  `pourcentage_avancement` decimal(5,2) NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `ouvrage_id` bigint DEFAULT NULL,
  `tache_id` bigint DEFAULT NULL,
  `unite_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  KEY `projets_article_bord_ouvrage_id_59c6268a_fk_projets_o` (`ouvrage_id`),
  KEY `projets_article_bord_tache_id_6b3202b2_fk_projets_t` (`tache_id`),
  KEY `projets_article_bordereau_unite_id_e2e1cae9_fk_projets_unite_id` (`unite_id`),
  CONSTRAINT `projets_article_bord_ouvrage_id_59c6268a_fk_projets_o` FOREIGN KEY (`ouvrage_id`) REFERENCES `projets_ouvrage` (`id`),
  CONSTRAINT `projets_article_bord_tache_id_6b3202b2_fk_projets_t` FOREIGN KEY (`tache_id`) REFERENCES `projets_tache_projet` (`id`),
  CONSTRAINT `projets_article_bordereau_unite_id_e2e1cae9_fk_projets_unite_id` FOREIGN KEY (`unite_id`) REFERENCES `projets_unite` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

