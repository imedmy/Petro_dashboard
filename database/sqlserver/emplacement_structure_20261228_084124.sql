-- ============================================
-- Table Structure: emplacement
-- Exported: 2026-12-28 08:41:51
-- ============================================

IF OBJECT_ID('emplacement', 'U') IS NOT NULL DROP TABLE [emplacement];
CREATE TABLE [emplacement] (
    [EMPL] NVARCHAR(5) NOT NULL,
    [Localisation] NVARCHAR(50) NULL
);
