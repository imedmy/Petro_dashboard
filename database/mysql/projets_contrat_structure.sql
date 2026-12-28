-- ============================================
-- Table Structure: projets_contrat
-- Exported: 2026-12-28 09:04:29
-- ============================================

DROP TABLE IF EXISTS `projets_contrat`;
CREATE TABLE `projets_contrat` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `numero` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `type_contrat` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `objet` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `montant_initial` decimal(15,3) NOT NULL,
  `delai_jours` int NOT NULL,
  `delai_mois` int NOT NULL,
  `date_signature` date NOT NULL,
  `date_notification` date DEFAULT NULL,
  `conditions_paiement` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `conditions_revision` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `retenue_garantie_pourcentage` decimal(5,2) NOT NULL,
  `penalites_retard_pourcentage` decimal(5,4) NOT NULL,
  `document` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `projet_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `numero` (`numero`),
  UNIQUE KEY `projet_id` (`projet_id`),
  CONSTRAINT `projets_contrat_projet_id_d9bf9feb_fk_projets_projet_id` FOREIGN KEY (`projet_id`) REFERENCES `projets_projet` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

