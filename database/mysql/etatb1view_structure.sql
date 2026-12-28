-- ============================================
-- Table Structure: etatb1view
-- Exported: 2026-12-28 09:04:27
-- ============================================

DROP TABLE IF EXISTS `etatb1view`;
CREATE TABLE `etatb1view` (
  `id` int NOT NULL AUTO_INCREMENT,
  `doc_ref` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `date_ref` date DEFAULT NULL,
  `item` varchar(50) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `cod_art` varchar(50) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `lib_art` longtext COLLATE utf8mb4_unicode_ci,
  `qte_commande` decimal(15,3) DEFAULT NULL,
  `nature_bon` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `date_b` date NOT NULL,
  `numero_bon` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `qte_recept` decimal(15,3) DEFAULT NULL,
  `lib_um_com` varchar(20) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `lib_um` varchar(20) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `valeur_tot` decimal(18,3) DEFAULT NULL,
  `class_cout` varchar(50) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `empl` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `old_qte` decimal(15,3) DEFAULT NULL,
  `val_art` decimal(18,3) DEFAULT NULL,
  `num_facture` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `numero_bp` longtext COLLATE utf8mb4_unicode_ci,
  `taux_change` decimal(10,6) DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `etat_b1_primary_key` (`date_b`,`numero_bon`)
) ENGINE=InnoDB AUTO_INCREMENT=476 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

