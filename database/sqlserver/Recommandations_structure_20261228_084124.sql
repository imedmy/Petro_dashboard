-- ============================================
-- Table Structure: Recommandations
-- Exported: 2026-12-28 08:41:50
-- ============================================

IF OBJECT_ID('Recommandations', 'U') IS NOT NULL DROP TABLE [Recommandations];
CREATE TABLE [Recommandations] (
    [cod_art] NVARCHAR(10) NOT NULL,
    [date_p] NVARCHAR(16) NOT NULL,
    [message_txt] NVARCHAR(255) NULL,
    [nbre_com] NVARCHAR(5) NULL
);
