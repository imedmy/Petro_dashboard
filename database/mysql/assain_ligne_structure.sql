-- ============================================
-- Table Structure: assain_ligne
-- Exported: 2026-12-28 09:04:26
-- ============================================

DROP TABLE IF EXISTS `assain_ligne`;
CREATE TABLE `assain_ligne` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `cod_art` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `lib_art` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `origine` varchar(10) COLLATE utf8mb4_unicode_ci NOT NULL,
  `classe_cout` varchar(10) COLLATE utf8mb4_unicode_ci NOT NULL,
  `service` varchar(40) COLLATE utf8mb4_unicode_ci NOT NULL,
  `emplacement` varchar(30) COLLATE utf8mb4_unicode_ci NOT NULL,
  `nature_stock` varchar(40) COLLATE utf8mb4_unicode_ci NOT NULL,
  `pct_valeur` decimal(6,2) DEFAULT NULL,
  `unite` varchar(10) COLLATE utf8mb4_unicode_ci NOT NULL,
  `qte` decimal(16,3) NOT NULL,
  `pump` decimal(18,5) NOT NULL,
  `valeur` decimal(20,4) NOT NULL,
  `date_dernier_mvt` date DEFAULT NULL,
  `avis_technique` varchar(5) COLLATE utf8mb4_unicode_ci NOT NULL,
  `decision` varchar(12) COLLATE utf8mb4_unicode_ci NOT NULL,
  `emballage_code` varchar(40) COLLATE utf8mb4_unicode_ci NOT NULL,
  `type_colis` varchar(40) COLLATE utf8mb4_unicode_ci NOT NULL,
  `regroupement_code` varchar(40) COLLATE utf8mb4_unicode_ci NOT NULL,
  `nature_regroupement` varchar(40) COLLATE utf8mb4_unicode_ci NOT NULL,
  `lot` varchar(80) COLLATE utf8mb4_unicode_ci NOT NULL,
  `verif` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `observation` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `source_fichier` varchar(150) COLLATE utf8mb4_unicode_ci NOT NULL,
  `ligne_source` int unsigned DEFAULT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `campagne_id` bigint NOT NULL,
  `colis_id` bigint DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `assain_ligne_colis_id_531c8fe9_fk_assain_colis_id` (`colis_id`),
  KEY `assain_ligne_cod_art_36cc4d02` (`cod_art`),
  KEY `assain_lg_camp_dec` (`campagne_id`,`decision`),
  KEY `assain_lg_camp_ori` (`campagne_id`,`origine`),
  KEY `assain_lg_camp_art` (`campagne_id`,`cod_art`),
  CONSTRAINT `assain_ligne_campagne_id_70faf06d_fk_assain_campagne_id` FOREIGN KEY (`campagne_id`) REFERENCES `assain_campagne` (`id`),
  CONSTRAINT `assain_ligne_colis_id_531c8fe9_fk_assain_colis_id` FOREIGN KEY (`colis_id`) REFERENCES `assain_colis` (`id`),
  CONSTRAINT `assain_ligne_chk_1` CHECK ((`ligne_source` >= 0))
) ENGINE=InnoDB AUTO_INCREMENT=4240 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

