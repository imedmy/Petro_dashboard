-- ============================================
-- Table Structure: stock_13_05_2008
-- Exported: 2026-12-28 08:41:51
-- ============================================

IF OBJECT_ID('stock_13_05_2008', 'U') IS NOT NULL DROP TABLE [stock_13_05_2008];
CREATE TABLE [stock_13_05_2008] (
    [COD_ART] NVARCHAR(10) NOT NULL,
    [NAT_STOCK] NVARCHAR(5) NOT NULL,
    [VAL_ART] NVARCHAR(10) NOT NULL,
    [QTE_INIT] NVARCHAR(8) NULL,
    [QTE_STOCK] NVARCHAR(8) NULL,
    [QTE_SURSTK] NVARCHAR(8) NULL,
    [PRIX_UN_IN] NVARCHAR(20) NULL,
    [PUMP] NVARCHAR(20) NULL
);
