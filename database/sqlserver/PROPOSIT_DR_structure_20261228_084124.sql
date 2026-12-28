-- ============================================
-- Table Structure: PROPOSIT_DR
-- Exported: 2026-12-28 08:41:50
-- ============================================

IF OBJECT_ID('PROPOSIT_DR', 'U') IS NOT NULL DROP TABLE [PROPOSIT_DR];
CREATE TABLE [PROPOSIT_DR] (
    [cod_art] NVARCHAR(10) NOT NULL,
    [qte_commande] NVARCHAR(10) NOT NULL,
    [class_cout] NVARCHAR(4) NOT NULL,
    [centr_resp] NVARCHAR(3) NOT NULL,
    [date_edit] NVARCHAR(16) NOT NULL,
    [nat_art] NVARCHAR(5) NOT NULL,
    [urgence] NVARCHAR(5) NOT NULL,
    [code_trait] NVARCHAR(5) NULL
);
