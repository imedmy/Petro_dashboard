-- ============================================
-- Table Structure: consommation_carburant
-- Exported: 2026-12-28 09:04:26
-- ============================================

DROP TABLE IF EXISTS `consommation_carburant`;
CREATE TABLE `consommation_carburant` (
  `id` int NOT NULL AUTO_INCREMENT,
  `date_ravitaillement` date NOT NULL,
  `volume_l` decimal(8,2) NOT NULL,
  `type_carburant` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `observation` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `engin_id` int NOT NULL,
  PRIMARY KEY (`id`),
  KEY `consommation_carburant_engin_id_ba9974d3_fk` (`engin_id`),
  CONSTRAINT `consommation_carburant_engin_id_ba9974d3_fk` FOREIGN KEY (`engin_id`) REFERENCES `engin` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

