/* =============================================================================
   optimisation_indexes.sql  —  À EXÉCUTER PAR LE DBA DE LA BASE ERP (SQL Server)

   Le compte applicatif "Consulte" est en lecture seule : le script d'upgrade
   n'exécute RIEN sur SQL Server. Ces index sont des RECOMMANDATIONS optionnelles
   qui accélèrent encore "Statistiques & Historiques" et "Articles commandés".

   - Chaque index est protégé par IF NOT EXISTS (script rejouable).
   - Etat_b1..Etat_b4 semblent être des VUES : indexer leurs tables sources
     (celles qui portent date_b / cod_art / numero_bon). Adaptez les noms
     ci-dessous si votre schéma diffère, et testez d'abord sur une copie.
   - Mesurez avant/après avec SET STATISTICS TIME ON.
   ============================================================================= */

-- 1) Lignes de commande : jointure par N° de commande + article
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'IX_LIGNECOM_NUMERO_COM_COD_ART' AND object_id = OBJECT_ID('LIGNECOM'))
    CREATE NONCLUSTERED INDEX IX_LIGNECOM_NUMERO_COM_COD_ART
        ON LIGNECOM (NUMERO_COM, COD_ART) INCLUDE (type_item, QTE, PRIX_UNIT, LIB_ART, UNITE_MES);
GO

-- 2) Commandes : filtre par période (+ fournisseur)
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'IX_COMMANDE_DAT_COM' AND object_id = OBJECT_ID('COMMANDE'))
    CREATE NONCLUSTERED INDEX IX_COMMANDE_DAT_COM
        ON COMMANDE (DAT_COM) INCLUDE (NUMERO_COM, CODE_FOURN, FLAG_ANNUL);
GO
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'IX_COMMANDE_CODE_FOURN' AND object_id = OBJECT_ID('COMMANDE'))
    CREATE NONCLUSTERED INDEX IX_COMMANDE_CODE_FOURN
        ON COMMANDE (CODE_FOURN, DAT_COM);
GO

-- 3) fiche_ebc : retrouver le centre de coût d'un bon (late lookup par num)
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'IX_fiche_ebc_num' AND object_id = OBJECT_ID('fiche_ebc'))
    CREATE NONCLUSTERED INDEX IX_fiche_ebc_num
        ON fiche_ebc (num) INCLUDE (centr_cout);
GO

-- 4) STOCK : PUMP par article / valeur article
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'IX_STOCK_COD_ART_VAL_ART' AND object_id = OBJECT_ID('STOCK'))
    CREATE NONCLUSTERED INDEX IX_STOCK_COD_ART_VAL_ART
        ON STOCK (COD_ART, VAL_ART) INCLUDE (PUMP);
GO

-- 5) Mouvements : exemple pour les tables sources des états (à adapter)
--    Cible idéale : (date_b) avec INCLUDE (cod_art, numero_bon, qte_mvt, nat_stock, class_cout, centr_cout)
-- CREATE NONCLUSTERED INDEX IX_<table_source_b2>_date_b
--     ON <table_source_b2> (date_b) INCLUDE (cod_art, numero_bon, qte_mvt, nat_stock, class_cout, centr_cout, val_art);

-- 6) Statistiques à jour (aide l'optimiseur sur les gros volumes)
-- UPDATE STATISTICS LIGNECOM WITH FULLSCAN;
-- UPDATE STATISTICS COMMANDE WITH FULLSCAN;
