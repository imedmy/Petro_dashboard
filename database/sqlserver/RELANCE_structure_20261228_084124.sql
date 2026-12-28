-- ============================================
-- Table Structure: RELANCE
-- Exported: 2026-12-28 08:41:50
-- ============================================

IF OBJECT_ID('RELANCE', 'U') IS NOT NULL DROP TABLE [RELANCE];
CREATE TABLE [RELANCE] (
    [NUMERO_COM] NVARCHAR(10) NOT NULL,
    [NUM_REL] NVARCHAR(5) NOT NULL,
    [DATE_REL] NVARCHAR(23) NULL,
    [OBSERV] NVARCHAR(50) NULL
);
