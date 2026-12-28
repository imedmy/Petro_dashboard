-- ============================================
-- Table Structure: DETACHAT
-- Exported: 2026-12-28 08:41:34
-- ============================================

IF OBJECT_ID('DETACHAT', 'U') IS NOT NULL DROP TABLE [DETACHAT];
CREATE TABLE [DETACHAT] (
    [NUM_DRDA] NVARCHAR(4) NOT NULL,
    [ANNEE] NVARCHAR(10) NOT NULL,
    [ITEM] NVARCHAR(3) NOT NULL,
    [TYPE_ITEM] NVARCHAR(1) NOT NULL,
    [RANG] NVARCHAR(10) NOT NULL,
    [COD_ART] NVARCHAR(10) NULL,
    [LIB_ART] NVARCHAR(50) NULL,
    [UNITE_MES] NVARCHAR(2) NULL,
    [QTE_DEM] NVARCHAR(24) NULL
);
