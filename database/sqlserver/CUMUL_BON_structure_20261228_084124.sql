-- ============================================
-- Table Structure: CUMUL_BON
-- Exported: 2026-12-28 08:41:33
-- ============================================

IF OBJECT_ID('CUMUL_BON', 'U') IS NOT NULL DROP TABLE [CUMUL_BON];
CREATE TABLE [CUMUL_BON] (
    [COD_ART] NVARCHAR(10) NOT NULL,
    [NATURE_BON] NVARCHAR(2) NOT NULL,
    [CUM_QTE] NVARCHAR(24) NULL,
    [CUM_VAL] NVARCHAR(24) NULL
);
