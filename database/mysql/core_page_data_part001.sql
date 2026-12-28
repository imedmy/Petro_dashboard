-- ============================================
-- Table Data: core_page
-- Part: 1
-- Exported: 2026-12-28 09:04:26
-- ============================================

INSERT INTO `core_page` (`id`, `name_fr`, `name_ar`, `url_name`, `order`, `is_active`, `created_at`, `updated_at`, `module_id`, `icon`, `route_name`, `route_args`, `route_patterns`, `show_in_menu`, `aliases`) VALUES (8, 'Tableau de bord', 'لوحة القيادة', 'dashboard', 101, 1, '2026-12-24 15:54:23', '2026-12-24 15:54:23', 1, 'bi-house-door', 'dashboard:index', '', 'dashboard:*', 1, 'dashboard,accueil');
INSERT INTO `core_page` (`id`, `name_fr`, `name_ar`, `url_name`, `order`, `is_active`, `created_at`, `updated_at`, `module_id`, `icon`, `route_name`, `route_args`, `route_patterns`, `show_in_menu`, `aliases`) VALUES (9, 'Services', 'المصالح', 'services', 201, 1, '2026-12-24 15:54:23', '2026-12-24 15:54:23', 2, 'bi-building', 'core:service_list', '', 'core:service_*', 1, 'service');
INSERT INTO `core_page` (`id`, `name_fr`, `name_ar`, `url_name`, `order`, `is_active`, `created_at`, `updated_at`, `module_id`, `icon`, `route_name`, `route_args`, `route_patterns`, `show_in_menu`, `aliases`) VALUES (10, 'Personnel', 'الموظفون', 'personnel', 202, 1, '2026-12-24 15:54:23', '2026-12-24 15:54:23', 2, 'bi-people', 'core:personnel_list', '', 'core:personnel_*', 1, '');
INSERT INTO `core_page` (`id`, `name_fr`, `name_ar`, `url_name`, `order`, `is_active`, `created_at`, `updated_at`, `module_id`, `icon`, `route_name`, `route_args`, `route_patterns`, `show_in_menu`, `aliases`) VALUES (11, 'Tiers', 'الأطراف', 'tiers', 203, 1, '2026-12-24 15:54:23', '2026-12-24 15:54:23', 2, 'bi-building', 'core:tiers_list', '', 'core:tiers_*', 1, '');
INSERT INTO `core_page` (`id`, `name_fr`, `name_ar`, `url_name`, `order`, `is_active`, `created_at`, `updated_at`, `module_id`, `icon`, `route_name`, `route_args`, `route_patterns`, `show_in_menu`, `aliases`) VALUES (12, 'Types de mouvements', 'أنواع الحركات', 'types_mouvement', 204, 1, '2026-12-24 15:54:23', '2026-12-24 15:54:23', 2, 'bi-arrow-repeat', 'core:types_mouvement', '', 'core:types_mouvement
core:api_*_type_mouvement', 1, '');
INSERT INTO `core_page` (`id`, `name_fr`, `name_ar`, `url_name`, `order`, `is_active`, `created_at`, `updated_at`, `module_id`, `icon`, `route_name`, `route_args`, `route_patterns`, `show_in_menu`, `aliases`) VALUES (13, 'Nature du stock', 'طبيعة المخزون', 'nature_stock', 205, 1, '2026-12-24 15:54:23', '2026-12-24 15:54:23', 2, 'bi-archive', 'core:nature_stock_list', '', 'core:nature_stock_*', 1, '');
INSERT INTO `core_page` (`id`, `name_fr`, `name_ar`, `url_name`, `order`, `is_active`, `created_at`, `updated_at`, `module_id`, `icon`, `route_name`, `route_args`, `route_patterns`, `show_in_menu`, `aliases`) VALUES (14, 'Valeur d''article', 'قيمة المادة', 'valeur_article', 206, 1, '2026-12-24 15:54:23', '2026-12-24 15:54:23', 2, 'bi-percent', 'core:valeur_article_list', '', 'core:valeur_article_*', 1, '');
INSERT INTO `core_page` (`id`, `name_fr`, `name_ar`, `url_name`, `order`, `is_active`, `created_at`, `updated_at`, `module_id`, `icon`, `route_name`, `route_args`, `route_patterns`, `show_in_menu`, `aliases`) VALUES (15, 'Centres de coût', 'مراكز التكلفة', 'centres_cout', 207, 1, '2026-12-24 15:54:23', '2026-12-24 15:54:23', 2, 'bi-diagram-3', 'parametrage:liste', 'centres', 'parametrage:liste?ref=centres
parametrage:api_liste?ref=centres
parametrage:api_detail?ref=centres
parametrage:export?ref=centres', 1, '');
INSERT INTO `core_page` (`id`, `name_fr`, `name_ar`, `url_name`, `order`, `is_active`, `created_at`, `updated_at`, `module_id`, `icon`, `route_name`, `route_args`, `route_patterns`, `show_in_menu`, `aliases`) VALUES (16, 'Classes de coût', 'فئات التكلفة', 'classes_cout', 208, 1, '2026-12-24 15:54:23', '2026-12-24 15:54:23', 2, 'bi-collection', 'parametrage:liste', 'classes', 'parametrage:liste?ref=classes
parametrage:api_liste?ref=classes
parametrage:api_detail?ref=classes
parametrage:export?ref=classes', 1, '');
INSERT INTO `core_page` (`id`, `name_fr`, `name_ar`, `url_name`, `order`, `is_active`, `created_at`, `updated_at`, `module_id`, `icon`, `route_name`, `route_args`, `route_patterns`, `show_in_menu`, `aliases`) VALUES (17, 'Fournisseurs', 'الموردون', 'fournisseurs', 209, 1, '2026-12-24 15:54:23', '2026-12-24 15:54:23', 2, 'bi-truck', 'parametrage:liste', 'fournisseurs', 'parametrage:liste?ref=fournisseurs
parametrage:api_liste?ref=fournisseurs
parametrage:api_detail?ref=fournisseurs
parametrage:export?ref=fournisseurs', 1, '');
INSERT INTO `core_page` (`id`, `name_fr`, `name_ar`, `url_name`, `order`, `is_active`, `created_at`, `updated_at`, `module_id`, `icon`, `route_name`, `route_args`, `route_patterns`, `show_in_menu`, `aliases`) VALUES (18, 'Autres référentiels ERP', 'مراجع ERP أخرى', 'referentiels_erp', 210, 1, '2026-12-24 15:54:23', '2026-12-24 15:54:23', 2, 'bi-grid', 'parametrage:index', '', 'parametrage:*', 1, '');
INSERT INTO `core_page` (`id`, `name_fr`, `name_ar`, `url_name`, `order`, `is_active`, `created_at`, `updated_at`, `module_id`, `icon`, `route_name`, `route_args`, `route_patterns`, `show_in_menu`, `aliases`) VALUES (19, 'Étapes de dossier', 'مراحل الملف', 'etape_dossier', 211, 1, '2026-12-24 15:54:23', '2026-12-24 15:54:23', 2, 'bi-folder-check', 'core:etape_dossier_list', '', 'core:etape_dossier_*', 1, '');
INSERT INTO `core_page` (`id`, `name_fr`, `name_ar`, `url_name`, `order`, `is_active`, `created_at`, `updated_at`, `module_id`, `icon`, `route_name`, `route_args`, `route_patterns`, `show_in_menu`, `aliases`) VALUES (20, 'Articles en stock', 'المواد في المخزون', 'articles_list', 301, 1, '2026-12-24 15:54:23', '2026-12-24 15:54:23', 3, 'bi-inbox', 'articles:list', '', 'articles:list
articles:export_articles_excel', 1, 'articles,article');
INSERT INTO `core_page` (`id`, `name_fr`, `name_ar`, `url_name`, `order`, `is_active`, `created_at`, `updated_at`, `module_id`, `icon`, `route_name`, `route_args`, `route_patterns`, `show_in_menu`, `aliases`) VALUES (21, 'Caractéristiques', 'الخصائص', 'caracteristiques', 302, 1, '2026-12-24 15:54:23', '2026-12-24 15:54:23', 3, 'bi-list-task', 'articles:gestion_caracteristiques', '', 'articles:gestion_caracteristiques', 1, '');
INSERT INTO `core_page` (`id`, `name_fr`, `name_ar`, `url_name`, `order`, `is_active`, `created_at`, `updated_at`, `module_id`, `icon`, `route_name`, `route_args`, `route_patterns`, `show_in_menu`, `aliases`) VALUES (22, 'Codification', 'الترميز', 'codification', 303, 1, '2026-12-24 15:54:23', '2026-12-24 15:54:23', 3, 'bi-upc', 'articles:famille_codification', '', 'articles:famille_codification', 1, '');
INSERT INTO `core_page` (`id`, `name_fr`, `name_ar`, `url_name`, `order`, `is_active`, `created_at`, `updated_at`, `module_id`, `icon`, `route_name`, `route_args`, `route_patterns`, `show_in_menu`, `aliases`) VALUES (23, 'Recherche par caractéristiques', 'بحث بالخصائص', 'recherche_articles', 304, 1, '2026-12-24 15:54:23', '2026-12-24 15:54:23', 3, 'bi-search', 'articles:recherche', '', 'articles:recherche', 1, '');
INSERT INTO `core_page` (`id`, `name_fr`, `name_ar`, `url_name`, `order`, `is_active`, `created_at`, `updated_at`, `module_id`, `icon`, `route_name`, `route_args`, `route_patterns`, `show_in_menu`, `aliases`) VALUES (24, 'Statistiques & Historiques', 'الإحصائيات والسجلات', 'stats_globales', 305, 1, '2026-12-24 15:54:23', '2026-12-24 15:54:23', 3, 'bi-bar-chart', 'articles:statistiques', '', 'articles:statistiques
articles:api_stats_general*', 1, '');
INSERT INTO `core_page` (`id`, `name_fr`, `name_ar`, `url_name`, `order`, `is_active`, `created_at`, `updated_at`, `module_id`, `icon`, `route_name`, `route_args`, `route_patterns`, `show_in_menu`, `aliases`) VALUES (25, 'Bons de commande', 'سندات الطلب', 'bons_commande', 401, 1, '2026-12-24 15:54:23', '2026-12-24 15:54:23', 4, 'bi-file-text', 'core:bons_commande', '', 'core:bons_commande
core:bons_commande_ajax
core:bons_commande_details
core:bc_stats_prix', 1, '');
INSERT INTO `core_page` (`id`, `name_fr`, `name_ar`, `url_name`, `order`, `is_active`, `created_at`, `updated_at`, `module_id`, `icon`, `route_name`, `route_args`, `route_patterns`, `show_in_menu`, `aliases`) VALUES (26, 'Suivi des étapes', 'متابعة المراحل', 'suivi_etapes', 402, 1, '2026-12-24 15:54:23', '2026-12-24 15:54:23', 4, 'bi-signpost-split', 'core:suivi_etapes', '', 'core:suivi_etapes*
core:api_etapes
core:etape_details
core:upload_piece_jointe
core:liste_pieces_jointes', 1, '');
INSERT INTO `core_page` (`id`, `name_fr`, `name_ar`, `url_name`, `order`, `is_active`, `created_at`, `updated_at`, `module_id`, `icon`, `route_name`, `route_args`, `route_patterns`, `show_in_menu`, `aliases`) VALUES (27, 'État B1', 'حالة B1', 'etat_b1', 403, 1, '2026-12-24 15:54:23', '2026-12-24 15:54:23', 4, 'bi-clipboard-data', 'core:etat_b1', '', 'core:etat_b1*', 1, '');
INSERT INTO `core_page` (`id`, `name_fr`, `name_ar`, `url_name`, `order`, `is_active`, `created_at`, `updated_at`, `module_id`, `icon`, `route_name`, `route_args`, `route_patterns`, `show_in_menu`, `aliases`) VALUES (28, 'Commande / Réception', 'الطلب / الاستلام', 'comparaison', 404, 1, '2026-12-24 15:54:23', '2026-12-24 15:54:23', 4, 'bi-arrow-left-right', 'core:comparaison_commande_reception', '', 'core:comparaison_commande_reception', 1, '');
INSERT INTO `core_page` (`id`, `name_fr`, `name_ar`, `url_name`, `order`, `is_active`, `created_at`, `updated_at`, `module_id`, `icon`, `route_name`, `route_args`, `route_patterns`, `show_in_menu`, `aliases`) VALUES (29, 'Avis d''arrivée', 'إشعارات الوصول', 'avis_arrivee', 405, 1, '2026-12-24 15:54:23', '2026-12-24 15:54:23', 4, 'bi-truck', 'core:avis_arrivee_list_page', '', 'core:avis_arrivee_*
core:upload_piece_jointe_avis
core:delete_piece_jointe_avis
core:detail_avis_*', 1, '');
INSERT INTO `core_page` (`id`, `name_fr`, `name_ar`, `url_name`, `order`, `is_active`, `created_at`, `updated_at`, `module_id`, `icon`, `route_name`, `route_args`, `route_patterns`, `show_in_menu`, `aliases`) VALUES (30, 'Tableau de bord projets', 'لوحة المشاريع', 'projets_dashboard', 501, 1, '2026-12-24 15:54:23', '2026-12-24 15:54:23', 5, 'bi-speedometer2', 'projets:dashboard', '', 'projets:dashboard
projets:projet_stats_api
projets:projet_gantt_data
projets:projet_kanban_data', 1, '');
INSERT INTO `core_page` (`id`, `name_fr`, `name_ar`, `url_name`, `order`, `is_active`, `created_at`, `updated_at`, `module_id`, `icon`, `route_name`, `route_args`, `route_patterns`, `show_in_menu`, `aliases`) VALUES (31, 'Liste des projets', 'قائمة المشاريع', 'projets_list', 502, 1, '2026-12-24 15:54:23', '2026-12-24 15:54:23', 5, 'bi-folder2-open', 'projets:projet_list', '', 'projets:*
projets:projet_*
projets:lot_*
projets:ouvrage_*
projets:tache_*
projets:article_create
projets:suspension_create
projets:livrable_create
projets:recherche_globale', 1, 'projets,projet');
INSERT INTO `core_page` (`id`, `name_fr`, `name_ar`, `url_name`, `order`, `is_active`, `created_at`, `updated_at`, `module_id`, `icon`, `route_name`, `route_args`, `route_patterns`, `show_in_menu`, `aliases`) VALUES (32, 'Contrats & décomptes', 'العقود والمستخلصات', 'projets_contrats', 503, 1, '2026-12-24 15:54:23', '2026-12-24 15:54:23', 5, 'bi-file-earmark-ruled', 'projets:decompte_list', '', 'projets:contrat_*
projets:avenant_*
projets:garantie_*
projets:decompte_*
projets:facture_extra_*', 1, '');
INSERT INTO `core_page` (`id`, `name_fr`, `name_ar`, `url_name`, `order`, `is_active`, `created_at`, `updated_at`, `module_id`, `icon`, `route_name`, `route_args`, `route_patterns`, `show_in_menu`, `aliases`) VALUES (33, 'Réunions, courriers & GED', 'الاجتماعات والمراسلات', 'projets_suivi', 504, 1, '2026-12-24 15:54:23', '2026-12-24 15:54:23', 5, 'bi-chat-left-text', 'projets:reunion_list', '', 'projets:reunion_*
projets:correspondance_*
projets:compte_rendu_*
projets:ged_*', 1, '');
INSERT INTO `core_page` (`id`, `name_fr`, `name_ar`, `url_name`, `order`, `is_active`, `created_at`, `updated_at`, `module_id`, `icon`, `route_name`, `route_args`, `route_patterns`, `show_in_menu`, `aliases`) VALUES (34, 'Ressources (RH & matériel)', 'الموارد', 'projets_ressources', 505, 1, '2026-12-24 15:54:23', '2026-12-24 15:54:23', 5, 'bi-people-fill', 'projets:affectation_rh_list', '', 'projets:affectation_rh_*
projets:mobilisation_materiel_*', 1, '');
INSERT INTO `core_page` (`id`, `name_fr`, `name_ar`, `url_name`, `order`, `is_active`, `created_at`, `updated_at`, `module_id`, `icon`, `route_name`, `route_args`, `route_patterns`, `show_in_menu`, `aliases`) VALUES (35, 'Exécution & réalisations', 'التنفيذ والإنجازات', 'projets_execution', 506, 1, '2026-12-24 15:54:23', '2026-12-24 15:54:23', 5, 'bi-clipboard-check', 'projets:realisation_list', '', 'projets:realisation_*
projets:detail_realisation_*
projets:evenement_*
projets:consommation_*
projets:resultat_*
projets:lien_achat_*', 1, '');
INSERT INTO `core_page` (`id`, `name_fr`, `name_ar`, `url_name`, `order`, `is_active`, `created_at`, `updated_at`, `module_id`, `icon`, `route_name`, `route_args`, `route_patterns`, `show_in_menu`, `aliases`) VALUES (36, 'Références & procédures', 'المراجع والإجراءات', 'projets_references', 507, 1, '2026-12-24 15:54:23', '2026-12-24 15:54:23', 5, 'bi-journal-text', 'projets:reference_list', '', 'projets:reference_*', 1, '');
INSERT INTO `core_page` (`id`, `name_fr`, `name_ar`, `url_name`, `order`, `is_active`, `created_at`, `updated_at`, `module_id`, `icon`, `route_name`, `route_args`, `route_patterns`, `show_in_menu`, `aliases`) VALUES (37, 'Planning', 'التخطيط', 'planning', 601, 1, '2026-12-24 15:54:23', '2026-12-24 15:54:23', 6, 'bi-journal-bookmark', 'core:planning_referentiel_list', '', 'core:planning_referentiel_*', 1, '');
INSERT INTO `core_page` (`id`, `name_fr`, `name_ar`, `url_name`, `order`, `is_active`, `created_at`, `updated_at`, `module_id`, `icon`, `route_name`, `route_args`, `route_patterns`, `show_in_menu`, `aliases`) VALUES (38, 'Liste des tâches', 'قائمة المهام', 'taches', 602, 1, '2026-12-24 15:54:23', '2026-12-24 15:54:23', 6, 'bi-list-task', 'core:tache_list', '', 'core:tache_*', 1, 'tache');
INSERT INTO `core_page` (`id`, `name_fr`, `name_ar`, `url_name`, `order`, `is_active`, `created_at`, `updated_at`, `module_id`, `icon`, `route_name`, `route_args`, `route_patterns`, `show_in_menu`, `aliases`) VALUES (39, 'Citernes', 'الخزانات', 'citernes', 701, 1, '2026-12-24 15:54:23', '2026-12-24 15:54:23', 7, 'bi-list', 'core:citerne_list', '', 'core:citerne_*
core:barremage_*', 1, '');
INSERT INTO `core_page` (`id`, `name_fr`, `name_ar`, `url_name`, `order`, `is_active`, `created_at`, `updated_at`, `module_id`, `icon`, `route_name`, `route_args`, `route_patterns`, `show_in_menu`, `aliases`) VALUES (40, 'Engins', 'الآليات', 'engins', 702, 1, '2026-12-24 15:54:23', '2026-12-24 15:54:23', 7, 'bi-truck-flatbed', 'core:engin_list', '', 'core:engin_*', 1, '');
INSERT INTO `core_page` (`id`, `name_fr`, `name_ar`, `url_name`, `order`, `is_active`, `created_at`, `updated_at`, `module_id`, `icon`, `route_name`, `route_args`, `route_patterns`, `show_in_menu`, `aliases`) VALUES (41, 'Équipements', 'التجهيزات', 'equipements', 703, 1, '2026-12-24 15:54:23', '2026-12-24 15:54:23', 7, 'bi-tools', 'core:equipement_list', '', 'core:equipement_*', 1, '');
INSERT INTO `core_page` (`id`, `name_fr`, `name_ar`, `url_name`, `order`, `is_active`, `created_at`, `updated_at`, `module_id`, `icon`, `route_name`, `route_args`, `route_patterns`, `show_in_menu`, `aliases`) VALUES (42, 'Lectures jauge', 'قراءات المقياس', 'lectures_jauge', 704, 1, '2026-12-24 15:54:23', '2026-12-24 15:54:23', 7, 'bi-speedometer', 'core:lecture_jauge_list', '', 'core:lecture_jauge_*', 1, '');
INSERT INTO `core_page` (`id`, `name_fr`, `name_ar`, `url_name`, `order`, `is_active`, `created_at`, `updated_at`, `module_id`, `icon`, `route_name`, `route_args`, `route_patterns`, `show_in_menu`, `aliases`) VALUES (43, 'Lectures index', 'قراءات العداد', 'lectures_index', 705, 1, '2026-12-24 15:54:23', '2026-12-24 15:54:23', 7, 'bi-123', 'core:lecture_index_list', '', 'core:lecture_index_*', 1, '');
INSERT INTO `core_page` (`id`, `name_fr`, `name_ar`, `url_name`, `order`, `is_active`, `created_at`, `updated_at`, `module_id`, `icon`, `route_name`, `route_args`, `route_patterns`, `show_in_menu`, `aliases`) VALUES (44, 'Lectures pompe', 'قراءات المضخة', 'lectures_pompe', 706, 1, '2026-12-24 15:54:23', '2026-12-24 15:54:23', 7, 'bi-droplet', 'core:lecture_pompe_list', '', 'core:lecture_pompe_*', 1, '');
INSERT INTO `core_page` (`id`, `name_fr`, `name_ar`, `url_name`, `order`, `is_active`, `created_at`, `updated_at`, `module_id`, `icon`, `route_name`, `route_args`, `route_patterns`, `show_in_menu`, `aliases`) VALUES (45, 'Consommations', 'الاستهلاكات', 'consommations', 707, 1, '2026-12-24 15:54:23', '2026-12-24 15:54:23', 7, 'bi-fuel-pump-diesel', 'core:consommation_list', '', 'core:consommation_*', 1, '');
INSERT INTO `core_page` (`id`, `name_fr`, `name_ar`, `url_name`, `order`, `is_active`, `created_at`, `updated_at`, `module_id`, `icon`, `route_name`, `route_args`, `route_patterns`, `show_in_menu`, `aliases`) VALUES (46, 'Lectures & consommations', 'القراءات والاستهلاك', 'lectures_consommations', 708, 1, '2026-12-24 15:54:23', '2026-12-24 15:54:23', 7, 'bi-graph-up', 'core:lectures_consommations', '', 'core:lectures_consommations', 1, '');
INSERT INTO `core_page` (`id`, `name_fr`, `name_ar`, `url_name`, `order`, `is_active`, `created_at`, `updated_at`, `module_id`, `icon`, `route_name`, `route_args`, `route_patterns`, `show_in_menu`, `aliases`) VALUES (47, 'Utilisateurs', 'المستخدمون', 'users', 801, 1, '2026-12-24 15:54:23', '2026-12-24 15:54:23', 8, 'bi-person-lines-fill', 'core:user_list', '', 'core:user_*
users:user_*
core:api_pages
users:api_pages', 1, 'users,utilisateurs');
INSERT INTO `core_page` (`id`, `name_fr`, `name_ar`, `url_name`, `order`, `is_active`, `created_at`, `updated_at`, `module_id`, `icon`, `route_name`, `route_args`, `route_patterns`, `show_in_menu`, `aliases`) VALUES (48, 'Permissions', 'الصلاحيات', 'permissions', 802, 1, '2026-12-24 15:54:23', '2026-12-24 15:54:23', 8, 'bi-shield-lock', 'core:permissions', '', 'core:permissions
users:permissions
core:api_save_permission*
core:api_delete_permission
core:api_copy_permissions
users:api_save_permission
users:api_delete_permission', 1, 'permissions');
INSERT INTO `core_page` (`id`, `name_fr`, `name_ar`, `url_name`, `order`, `is_active`, `created_at`, `updated_at`, `module_id`, `icon`, `route_name`, `route_args`, `route_patterns`, `show_in_menu`, `aliases`) VALUES (49, 'Sessions et connexions', 'الجلسات والاتصالات', 'sessions', 901, 1, '2026-12-24 15:54:23', '2026-12-24 15:54:23', 9, 'bi-activity', 'users:sessions', '', 'users:sessions
users:api_*', 1, '');
INSERT INTO `core_page` (`id`, `name_fr`, `name_ar`, `url_name`, `order`, `is_active`, `created_at`, `updated_at`, `module_id`, `icon`, `route_name`, `route_args`, `route_patterns`, `show_in_menu`, `aliases`) VALUES (50, 'Surveillance DB', 'مراقبة قاعدة البيانات', 'db_monitor', 902, 1, '2026-12-24 15:54:23', '2026-12-24 15:54:23', 9, 'bi-server', 'core:db_monitor', '', 'core:db_monitor
core:kill_session', 1, 'db-monitor');
INSERT INTO `core_page` (`id`, `name_fr`, `name_ar`, `url_name`, `order`, `is_active`, `created_at`, `updated_at`, `module_id`, `icon`, `route_name`, `route_args`, `route_patterns`, `show_in_menu`, `aliases`) VALUES (51, 'Assainissement des stocks', 'تطهير المخزون', 'assainissement', 306, 1, '2026-12-27 10:11:56', '2026-12-27 10:11:56', 3, 'bi-recycle', 'assainissement:index', '', 'assainissement:index
assainissement:campagne_*
assainissement:api_*
assainissement:export_*', 1, '');
