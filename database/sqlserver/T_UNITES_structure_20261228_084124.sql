-- ============================================
-- Table Structure: T_UNITES
-- Exported: 2026-12-28 08:41:51
-- ============================================

IF OBJECT_ID('T_UNITES', 'U') IS NOT NULL DROP TABLE [T_UNITES];
CREATE TABLE [T_UNITES] (
    [UNITE_MES] NVARCHAR(2) NOT NULL,
    [LIB_UM] NVARCHAR(10) NOT NULL
);
