-- ============================================
-- Table Structure: PARITES
-- Exported: 2026-12-28 08:41:50
-- ============================================

IF OBJECT_ID('PARITES', 'U') IS NOT NULL DROP TABLE [PARITES];
CREATE TABLE [PARITES] (
    [COD_DEVISE] NVARCHAR(2) NOT NULL,
    [DATE_DEB_EFFET] NVARCHAR(23) NOT NULL,
    [DATE_FIN_EFFET] NVARCHAR(23) NOT NULL,
    [NB_UNITES] NVARCHAR(10) NOT NULL,
    [PARITE] NVARCHAR(53) NOT NULL
);
