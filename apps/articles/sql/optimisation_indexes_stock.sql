/* =============================================================================
   [UPGRADE-STOCK]  Index suggérés pour l'écran  /articles/  ->  onglet « Statistiques »
   À exécuter par le DBA sur la base SQL Server « stocks » (le compte "Consulte" est en lecture seule,
   l'application ne crée AUCUN index elle-même).

   Repérez d'abord les requêtes réellement lentes dans  logs/slow_sql.log  (créé par l'application),
   puis créez uniquement les index utiles. Chaque index est protégé par IF NOT EXISTS.
   Adaptez la liste INCLUDE si une colonne n'existe pas dans votre schéma.
   ============================================================================= */

-- 1) Grand-livre / signature / mouvements d'un article (fiche_ebc filtrée sur cod_art puis date_b)
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'IX_fiche_ebc_cod_art_date_b')
    CREATE NONCLUSTERED INDEX IX_fiche_ebc_cod_art_date_b
        ON dbo.fiche_ebc (cod_art, date_b)
        INCLUDE (qte_mvt, nature_bon, class_cout, num, val_art, nat_stock, centr_cout);
GO

-- 2) Onglets Achat / Consommation / Retours / Prestations (tables Etat_b1..b4)
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'IX_Etat_b1_cod_art_date_b')
    CREATE NONCLUSTERED INDEX IX_Etat_b1_cod_art_date_b ON dbo.Etat_b1 (cod_art, date_b)
        INCLUDE (numero_bon, qte_mvt, nat_stock, class_cout, valeur_tot);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'IX_Etat_b2_cod_art_date_b')
    CREATE NONCLUSTERED INDEX IX_Etat_b2_cod_art_date_b ON dbo.Etat_b2 (cod_art, date_b)
        INCLUDE (numero_bon, qte_mvt, nat_stock, val_art, class_cout, centr_cout, lib_art);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'IX_Etat_b3_cod_art_date_b')
    CREATE NONCLUSTERED INDEX IX_Etat_b3_cod_art_date_b ON dbo.Etat_b3 (cod_art, date_b)
        INCLUDE (numero_bon, qte_mvt, nat_stock, val_art, class_cout, centr_cout, lib_art);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'IX_Etat_b4_cod_art_date_b')
    CREATE NONCLUSTERED INDEX IX_Etat_b4_cod_art_date_b ON dbo.Etat_b4 (cod_art, date_b)
        INCLUDE (numero_bon, qte_mvt, nat_stock, val_art, class_cout, centr_cout, lib_art);
GO

-- 3) Stock actuel par article
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'IX_STOCK_COD_ART')
    CREATE NONCLUSTERED INDEX IX_STOCK_COD_ART ON dbo.STOCK (COD_ART)
        INCLUDE (VAL_ART, NAT_STOCK, QTE_SURSTK, PUMP);
GO
