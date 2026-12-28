-- ============================================
-- Table Data: projets_workflow_etape
-- Part: 1
-- Exported: 2026-12-28 09:04:29
-- ============================================

INSERT INTO `projets_workflow_etape` (`id`, `ordre`, `nom`, `action`, `role_requis`, `delai_max_jours`, `conditions`, `workflow_id`) VALUES (1, 1, 'Préparation', 'CREATION', 'chef_projet', 5, '{}', 1);
INSERT INTO `projets_workflow_etape` (`id`, `ordre`, `nom`, `action`, `role_requis`, `delai_max_jours`, `conditions`, `workflow_id`) VALUES (2, 2, 'Vérification technique', 'VALIDATION', 'directeur_technique', 3, '{}', 1);
INSERT INTO `projets_workflow_etape` (`id`, `ordre`, `nom`, `action`, `role_requis`, `delai_max_jours`, `conditions`, `workflow_id`) VALUES (3, 3, 'Validation financière', 'VALIDATION', 'directeur_financier', 5, '{}', 1);
INSERT INTO `projets_workflow_etape` (`id`, `ordre`, `nom`, `action`, `role_requis`, `delai_max_jours`, `conditions`, `workflow_id`) VALUES (4, 4, 'Signature', 'SIGNATURE', 'directeur_general', 2, '{}', 1);
INSERT INTO `projets_workflow_etape` (`id`, `ordre`, `nom`, `action`, `role_requis`, `delai_max_jours`, `conditions`, `workflow_id`) VALUES (5, 1, 'Rédaction', 'CREATION', 'chef_projet', 7, '{}', 2);
INSERT INTO `projets_workflow_etape` (`id`, `ordre`, `nom`, `action`, `role_requis`, `delai_max_jours`, `conditions`, `workflow_id`) VALUES (6, 2, 'Vérification juridique', 'VALIDATION', 'juriste', 5, '{}', 2);
INSERT INTO `projets_workflow_etape` (`id`, `ordre`, `nom`, `action`, `role_requis`, `delai_max_jours`, `conditions`, `workflow_id`) VALUES (7, 3, 'Approbation direction', 'VALIDATION', 'directeur_general', 3, '{}', 2);
INSERT INTO `projets_workflow_etape` (`id`, `ordre`, `nom`, `action`, `role_requis`, `delai_max_jours`, `conditions`, `workflow_id`) VALUES (8, 4, 'Signature client', 'SIGNATURE', 'maitre_ouvrage', 15, '{}', 2);
INSERT INTO `projets_workflow_etape` (`id`, `ordre`, `nom`, `action`, `role_requis`, `delai_max_jours`, `conditions`, `workflow_id`) VALUES (9, 1, 'Soumission', 'CREATION', 'chef_projet', 0, '{}', 3);
INSERT INTO `projets_workflow_etape` (`id`, `ordre`, `nom`, `action`, `role_requis`, `delai_max_jours`, `conditions`, `workflow_id`) VALUES (10, 2, 'Revue technique', 'VALIDATION', 'responsable_technique', 5, '{}', 3);
INSERT INTO `projets_workflow_etape` (`id`, `ordre`, `nom`, `action`, `role_requis`, `delai_max_jours`, `conditions`, `workflow_id`) VALUES (11, 3, 'Approbation client', 'VALIDATION', 'maitre_ouvrage', 10, '{}', 3);
INSERT INTO `projets_workflow_etape` (`id`, `ordre`, `nom`, `action`, `role_requis`, `delai_max_jours`, `conditions`, `workflow_id`) VALUES (12, 1, 'Justification', 'CREATION', 'chef_projet', 3, '{}', 4);
INSERT INTO `projets_workflow_etape` (`id`, `ordre`, `nom`, `action`, `role_requis`, `delai_max_jours`, `conditions`, `workflow_id`) VALUES (13, 2, 'Vérification', 'VALIDATION', 'directeur_technique', 5, '{}', 4);
INSERT INTO `projets_workflow_etape` (`id`, `ordre`, `nom`, `action`, `role_requis`, `delai_max_jours`, `conditions`, `workflow_id`) VALUES (14, 3, 'Approbation', 'VALIDATION', 'directeur_general', 3, '{}', 4);
