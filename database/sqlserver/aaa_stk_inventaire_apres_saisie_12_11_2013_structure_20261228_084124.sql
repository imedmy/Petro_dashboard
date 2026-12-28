-- ============================================
-- Table Structure: aaa_stk_inventaire_apres_saisie_12_11_2013
-- Exported: 2026-12-28 08:41:51
-- ============================================

IF OBJECT_ID('aaa_stk_inventaire_apres_saisie_12_11_2013', 'U') IS NOT NULL DROP TABLE [aaa_stk_inventaire_apres_saisie_12_11_2013];
CREATE TABLE [aaa_stk_inventaire_apres_saisie_12_11_2013] (
    [COD_ART] NVARCHAR(10) NULL,
    [VAL_ART] NVARCHAR(5) NULL,
    [QTE_PHY] NVARCHAR(24) NULL,
    [DAT_INVENT] NVARCHAR(23) NULL
);
