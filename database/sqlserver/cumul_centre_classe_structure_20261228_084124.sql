-- ============================================
-- Table Structure: cumul_centre_classe
-- Exported: 2026-12-28 08:41:51
-- ============================================

IF OBJECT_ID('cumul_centre_classe', 'U') IS NOT NULL DROP TABLE [cumul_centre_classe];
CREATE TABLE [cumul_centre_classe] (
    [nature_bon] NVARCHAR(2) NOT NULL,
    [centr_cout] NVARCHAR(6) NOT NULL,
    [class_cout] NVARCHAR(4) NOT NULL,
    [cumul_valeur] NVARCHAR(18) NULL
);
