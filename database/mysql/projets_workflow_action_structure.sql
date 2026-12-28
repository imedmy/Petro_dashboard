-- ============================================
-- Table Structure: projets_workflow_action
-- Exported: 2026-12-28 09:04:29
-- ============================================

DROP TABLE IF EXISTS `projets_workflow_action`;
CREATE TABLE `projets_workflow_action` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `action_effectuee` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `commentaire` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `document_joint` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `date_action` datetime(6) NOT NULL,
  `utilisateur_id` bigint NOT NULL,
  `etape_id` bigint NOT NULL,
  `instance_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  KEY `projets_workflow_act_utilisateur_id_f88e92c2_fk_accounts_` (`utilisateur_id`),
  KEY `projets_workflow_act_etape_id_9eab1053_fk_projets_w` (`etape_id`),
  KEY `projets_workflow_act_instance_id_96627aea_fk_projets_w` (`instance_id`),
  CONSTRAINT `projets_workflow_act_etape_id_9eab1053_fk_projets_w` FOREIGN KEY (`etape_id`) REFERENCES `projets_workflow_etape` (`id`),
  CONSTRAINT `projets_workflow_act_instance_id_96627aea_fk_projets_w` FOREIGN KEY (`instance_id`) REFERENCES `projets_workflow_instance` (`id`),
  CONSTRAINT `projets_workflow_act_utilisateur_id_f88e92c2_fk_accounts_` FOREIGN KEY (`utilisateur_id`) REFERENCES `accounts_customuser` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

