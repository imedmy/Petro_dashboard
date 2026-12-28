-- ============================================
-- Table Structure: projets_workflow_instance
-- Exported: 2026-12-28 09:04:29
-- ============================================

DROP TABLE IF EXISTS `projets_workflow_instance`;
CREATE TABLE `projets_workflow_instance` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `entity_type` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `entity_id` int unsigned NOT NULL,
  `statut` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `date_debut` datetime(6) NOT NULL,
  `date_fin` datetime(6) DEFAULT NULL,
  `etape_courante_id` bigint DEFAULT NULL,
  `projet_id` bigint NOT NULL,
  `workflow_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  KEY `projets_workflow_ins_etape_courante_id_25d7f099_fk_projets_w` (`etape_courante_id`),
  KEY `projets_workflow_ins_projet_id_d18b80d3_fk_projets_p` (`projet_id`),
  KEY `projets_workflow_ins_workflow_id_7a0ae834_fk_projets_w` (`workflow_id`),
  CONSTRAINT `projets_workflow_ins_etape_courante_id_25d7f099_fk_projets_w` FOREIGN KEY (`etape_courante_id`) REFERENCES `projets_workflow_etape` (`id`),
  CONSTRAINT `projets_workflow_ins_projet_id_d18b80d3_fk_projets_p` FOREIGN KEY (`projet_id`) REFERENCES `projets_projet` (`id`),
  CONSTRAINT `projets_workflow_ins_workflow_id_7a0ae834_fk_projets_w` FOREIGN KEY (`workflow_id`) REFERENCES `projets_workflow` (`id`),
  CONSTRAINT `projets_workflow_instance_chk_1` CHECK ((`entity_id` >= 0))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

