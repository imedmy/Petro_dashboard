-- ============================================
-- Table Structure: Gest_auto
-- Exported: 2026-12-28 08:41:37
-- ============================================

IF OBJECT_ID('Gest_auto', 'U') IS NOT NULL DROP TABLE [Gest_auto];
CREATE TABLE [Gest_auto] (
    [cod_art] NVARCHAR(10) NOT NULL,
    [class_cout] NVARCHAR(4) NULL,
    [cons_ann] NVARCHAR(10) NULL,
    [Origine] NVARCHAR(1) NULL,
    [Niv_cde] NVARCHAR(10) NULL,
    [Qte_a_cder] NVARCHAR(10) NULL,
    [mode_gestion] NVARCHAR(2) NULL
);
