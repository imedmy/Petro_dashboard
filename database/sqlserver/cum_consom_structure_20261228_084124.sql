-- ============================================
-- Table Structure: cum_consom
-- Exported: 2026-12-28 08:41:51
-- ============================================

IF OBJECT_ID('cum_consom', 'U') IS NOT NULL DROP TABLE [cum_consom];
CREATE TABLE [cum_consom] (
    [cod_art] NVARCHAR(10) NOT NULL,
    [cum_qte] NVARCHAR(24) NULL
);
