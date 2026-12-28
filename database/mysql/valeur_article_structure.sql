-- ============================================
-- Table Structure: valeur_article
-- Exported: 2026-12-28 09:04:50
-- ============================================

DROP TABLE IF EXISTS `valeur_article`;
CREATE TABLE `valeur_article` (
  `id` int NOT NULL AUTO_INCREMENT,
  `code_valeur` smallint unsigned NOT NULL,
  `libelle_valeur` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `code_valeur` (`code_valeur`),
  CONSTRAINT `valeur_article_chk_1` CHECK ((`code_valeur` >= 0))
) ENGINE=InnoDB AUTO_INCREMENT=5 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

