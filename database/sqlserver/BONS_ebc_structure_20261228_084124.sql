-- ============================================
-- Table Structure: BONS_ebc
-- Exported: 2026-12-28 08:41:26
-- ============================================

IF OBJECT_ID('BONS_ebc', 'U') IS NOT NULL DROP TABLE [BONS_ebc];
CREATE TABLE [BONS_ebc] (
    [NATURE_BON] NVARCHAR(2) NOT NULL,
    [NUMERO_BON] NVARCHAR(10) NOT NULL,
    [DATE_B] NVARCHAR(23) NOT NULL,
    [CLASS_COUT] NVARCHAR(4) NOT NULL,
    [REF_DOC] NVARCHAR(2147483647) NULL,
    [VALIDE] NVARCHAR(1) NOT NULL
);
