-- ============================================
-- Table Structure: planning_tache
-- Exported: 2026-12-28 09:04:29
-- ============================================

DROP TABLE IF EXISTS `planning_tache`;
CREATE TABLE `planning_tache` (
  `id` int NOT NULL AUTO_INCREMENT,
  `nature` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `delai_repetition` int unsigned NOT NULL,
  `observation` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `libelle` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  PRIMARY KEY (`id`),
  CONSTRAINT `planning_tache_chk_1` CHECK ((`delai_repetition` >= 0))
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

