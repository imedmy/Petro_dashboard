-- ============================================
-- Table Data: core_module
-- Part: 1
-- Exported: 2026-12-28 09:04:26
-- ============================================

INSERT INTO `core_module` (`id`, `code`, `name_fr`, `name_ar`, `icon`, `order`, `is_active`, `shared_patterns`) VALUES (1, 'dashboard', 'Tableau de bord', 'لوحة القيادة', 'bi-house-door', 10, 1, '');
INSERT INTO `core_module` (`id`, `code`, `name_fr`, `name_ar`, `icon`, `order`, `is_active`, `shared_patterns`) VALUES (2, 'parametrage', 'Paramétrage', 'الإعدادات', 'bi-gear', 20, 1, '');
INSERT INTO `core_module` (`id`, `code`, `name_fr`, `name_ar`, `icon`, `order`, `is_active`, `shared_patterns`) VALUES (3, 'articles', 'Gestion des articles', 'تسيير المواد', 'bi-box-seam', 30, 1, 'articles:*
assainissement:article_*
core:api_search_articles_by_caracts');
INSERT INTO `core_module` (`id`, `code`, `name_fr`, `name_ar`, `icon`, `order`, `is_active`, `shared_patterns`) VALUES (4, 'bc', 'Gestion des BC', 'تسيير طلبات الشراء', 'bi-file-earmark-text', 40, 1, 'core:api_fournisseurs
core:api_commandes
core:api_items
core:api_item_details
core:api_item_qte_um
core:api_ligne_commande_by_item
core:api_unite_libelle
core:bc_api_*');
INSERT INTO `core_module` (`id`, `code`, `name_fr`, `name_ar`, `icon`, `order`, `is_active`, `shared_patterns`) VALUES (5, 'projets', 'Gestion des projets', 'تسيير المشاريع', 'bi-briefcase', 50, 1, '');
INSERT INTO `core_module` (`id`, `code`, `name_fr`, `name_ar`, `icon`, `order`, `is_active`, `shared_patterns`) VALUES (6, 'taches', 'Gestion des tâches', 'تسيير المهام', 'bi-check2-square', 60, 1, '');
INSERT INTO `core_module` (`id`, `code`, `name_fr`, `name_ar`, `icon`, `order`, `is_active`, `shared_patterns`) VALUES (7, 'station', 'Station service', 'محطة الخدمة', 'bi-fuel-pump', 70, 1, '');
INSERT INTO `core_module` (`id`, `code`, `name_fr`, `name_ar`, `icon`, `order`, `is_active`, `shared_patterns`) VALUES (8, 'utilisateurs', 'Utilisateurs & droits', 'المستخدمون والصلاحيات', 'bi-people', 80, 1, '');
INSERT INTO `core_module` (`id`, `code`, `name_fr`, `name_ar`, `icon`, `order`, `is_active`, `shared_patterns`) VALUES (9, 'administration', 'Administration', 'الإدارة', 'bi-shield-check', 90, 1, '');
