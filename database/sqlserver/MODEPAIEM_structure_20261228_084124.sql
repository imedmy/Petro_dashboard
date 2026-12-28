-- ============================================
-- Table Structure: MODEPAIEM
-- Exported: 2026-12-28 08:41:50
-- ============================================

IF OBJECT_ID('MODEPAIEM', 'U') IS NOT NULL DROP TABLE [MODEPAIEM];
CREATE TABLE [MODEPAIEM] (
    [CODE_PAIEM] NVARCHAR(5) NOT NULL,
    [MODE_PAIEM] NVARCHAR(20) NOT NULL
);
