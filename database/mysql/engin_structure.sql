-- ============================================
-- Table Structure: engin
-- Exported: 2026-12-28 09:04:26
-- ============================================

DROP TABLE IF EXISTS `engin`;
CREATE TABLE `engin` (
  `id` int NOT NULL AUTO_INCREMENT,
  `libelle` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `numero_serie` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `actif` tinyint(1) NOT NULL,
  `capacite_reservoir` decimal(6,1) DEFAULT NULL,
  `immatriculation` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `index_initial` decimal(12,1) NOT NULL,
  `type_carburant` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `type_engin` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `numero_bp` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `date_1ere_mise_en_circulation` date DEFAULT NULL,
  `date_derniere_visite` date DEFAULT NULL,
  `genre` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `marque` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `observations` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `puissance_fiscale` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `situation` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `service_id` int DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `engin_service_id_09fdca0b_fk` (`service_id`),
  CONSTRAINT `engin_service_id_09fdca0b_fk` FOREIGN KEY (`service_id`) REFERENCES `service` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=45 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

