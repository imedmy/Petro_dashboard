-- ============================================
-- Table Structure: CONSOMMATION
-- Exported: 2026-12-28 08:41:33
-- ============================================

IF OBJECT_ID('CONSOMMATION', 'U') IS NOT NULL DROP TABLE [CONSOMMATION];
CREATE TABLE [CONSOMMATION] (
    [COD_ART] NVARCHAR(10) NOT NULL,
    [AN_CONS] NVARCHAR(4) NOT NULL,
    [CONSOM_AN] NVARCHAR(24) NULL
);
