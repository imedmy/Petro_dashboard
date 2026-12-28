-- ============================================
-- Table Structure: RESERVATION
-- Exported: 2026-12-28 08:41:50
-- ============================================

IF OBJECT_ID('RESERVATION', 'U') IS NOT NULL DROP TABLE [RESERVATION];
CREATE TABLE [RESERVATION] (
    [COD_ART] NVARCHAR(10) NOT NULL,
    [CENTR_COUT] NVARCHAR(6) NOT NULL,
    [QTE_RESERVE] NVARCHAR(24) NULL
);
