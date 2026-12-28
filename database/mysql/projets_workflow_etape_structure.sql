-- ============================================
-- Table Structure: projets_workflow_etape
-- Exported: 2026-12-28 09:04:29
-- ============================================

DROP TABLE IF EXISTS `projets_workflow_etape`;
CREATE TABLE `projets_workflow_etape` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `ordre` int unsigned NOT NULL,
  `nom` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `action` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `role_requis` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `delai_max_jours` int unsigned NOT NULL,
  `conditions` json NOT NULL,
  `workflow_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `projets_workflow_etape_workflow_id_ordre_3b491646_uniq` (`workflow_id`,`ordre`),
  CONSTRAINT `projets_workflow_eta_workflow_id_624dd92f_fk_projets_w` FOREIGN KEY (`workflow_id`) REFERENCES `projets_workflow` (`id`),
  CONSTRAINT `projets_workflow_etape_chk_1` CHECK ((`ordre` >= 0)),
  CONSTRAINT `projets_workflow_etape_chk_2` CHECK ((`delai_max_jours` >= 0))
) ENGINE=InnoDB AUTO_INCREMENT=15 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

