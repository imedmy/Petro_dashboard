-- ============================================
-- Table Structure: PAYS
-- Exported: 2026-12-28 08:41:50
-- ============================================

IF OBJECT_ID('PAYS', 'U') IS NOT NULL DROP TABLE [PAYS];
CREATE TABLE [PAYS] (
    [CODE_PAYS] NVARCHAR(2) NOT NULL,
    [LIB_PAYS] NVARCHAR(20) NOT NULL
);
