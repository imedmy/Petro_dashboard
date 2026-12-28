-- ============================================
-- Table Structure: ACHETEUR
-- Exported: 2026-12-28 08:41:24
-- ============================================

IF OBJECT_ID('ACHETEUR', 'U') IS NOT NULL DROP TABLE [ACHETEUR];
CREATE TABLE [ACHETEUR] (
    [CODE_ACHET] NVARCHAR(2) NOT NULL,
    [NOM_PRENOM] NVARCHAR(30) NOT NULL
);
