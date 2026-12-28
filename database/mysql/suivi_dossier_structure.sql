-- ============================================
-- Table Structure: suivi_dossier
-- Exported: 2026-12-28 09:04:50
-- ============================================

DROP TABLE IF EXISTS `suivi_dossier`;
CREATE TABLE `suivi_dossier` (
  `id` int NOT NULL AUTO_INCREMENT,
  `numero_com` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `dat_com` date NOT NULL,
  `code_fourn` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `id_etape` smallint unsigned NOT NULL,
  `influence_sur_dossier` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `libelle_etape` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `date_etape` date NOT NULL,
  `numero_bordereau` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `numero_avis` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `numero_ci` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `numero_facture` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `date_facture` date DEFAULT NULL,
  `numero_bl` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `date_bl` date DEFAULT NULL,
  `observation` longtext COLLATE utf8mb4_unicode_ci,
  `email_data` json DEFAULT NULL,
  `date_avis` date DEFAULT NULL,
  `bct` varchar(50) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `date_bct` date DEFAULT NULL,
  `date_bordereau` date DEFAULT NULL,
  `date_email` date DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `suivi_dossi_numero__9b1ab1_idx` (`numero_com`,`dat_com`,`code_fourn`),
  KEY `suivi_dossi_id_etap_e383e6_idx` (`id_etape`),
  CONSTRAINT `suivi_dossier_chk_1` CHECK ((`id_etape` >= 0))
) ENGINE=InnoDB AUTO_INCREMENT=117 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

