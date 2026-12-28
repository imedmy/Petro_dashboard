-- ============================================
-- Table Structure: DEVISE
-- Exported: 2026-12-28 08:41:36
-- ============================================

IF OBJECT_ID('DEVISE', 'U') IS NOT NULL DROP TABLE [DEVISE];
CREATE TABLE [DEVISE] (
    [COD_DEVISE] NVARCHAR(2) NOT NULL,
    [LIB_DEVISE] NVARCHAR(20) NOT NULL,
    [LIB_S_DEVISE] NVARCHAR(10) NULL,
    [NB_DECIMALES] NVARCHAR(5) NULL,
    [ABREVIATION] NVARCHAR(3) NULL
);
