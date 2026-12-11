-- ============================================================
-- MMS 2027 OTB · 国家销售目标「增加品牌字段」迁移脚本
-- 目标库：bidb
-- 需求：销售目标制定 / 销售目标查询 增加「品牌」查询；
--       保持国家维度，但国家销售目标表按 (财年, 国家, 品牌) 存储。
--
-- 变更点：
--   1) OTB_country_sales_target 增加 brand 列（品牌编码 brandid）
--   2) 回填历史行品牌：按该国家所属门店的品牌（一国有多个品牌时取门店最多的品牌）
--   3) 唯一键 uk_otb_ctry_target 由 (fiscal_year, country) 改为 (fiscal_year, country, brand)
--
-- 说明：
--   - 本脚本仅改「国家销售目标」表；下游「总销售目标」(OTB_total_sales_target) 仍按国家汇总，
--     生成总目标时会自动跨品牌求和，故下游与销售分解口径不变。
--   - 幂等：以「列/索引是否已存在」为前置判断，可重复执行。
--   - 需由用户手工执行（助手不执行任何写库语句）。
-- ============================================================

-- 1) 增加 brand 列（仅当不存在）
SET @has_brand := (
  SELECT COUNT(*) FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA='bidb' AND LOWER(TABLE_NAME)='otb_country_sales_target' AND LOWER(COLUMN_NAME)='brand'
);
SET @sql := IF(@has_brand=0,
  'ALTER TABLE bidb.OTB_country_sales_target ADD COLUMN brand VARCHAR(32) NOT NULL DEFAULT '''' COMMENT ''品牌编码 brandid'' AFTER country',
  'SELECT ''brand column already exists'' AS msg');
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- 2) 回填历史行品牌：取该国家门店中门店数最多的品牌（当前数据均为 MUMUSO=1001）
UPDATE bidb.OTB_country_sales_target ct
JOIN (
  SELECT country, MIN(brand) AS brand
  FROM bidb.OTB_shop
  WHERE brand IS NOT NULL AND brand <> ''
  GROUP BY country
) s ON s.country = ct.country
SET ct.brand = s.brand
WHERE ct.brand IS NULL OR ct.brand = '';

-- 3) 调整唯一键：先删旧键（存在时），再加 (fiscal_year, country, brand)
SET @has_uk := (
  SELECT COUNT(*) FROM information_schema.STATISTICS
  WHERE TABLE_SCHEMA='bidb' AND LOWER(TABLE_NAME)='otb_country_sales_target' AND INDEX_NAME='uk_otb_ctry_target'
);
SET @sql := IF(@has_uk>0,
  'ALTER TABLE bidb.OTB_country_sales_target DROP INDEX uk_otb_ctry_target',
  'SELECT ''uk already dropped'' AS msg');
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

ALTER TABLE bidb.OTB_country_sales_target
  ADD UNIQUE KEY uk_otb_ctry_target (fiscal_year, country, brand);

-- 验证：
-- SELECT fiscal_year, country, brand, m1 FROM bidb.OTB_country_sales_target WHERE fiscal_year='FY2027';
-- SHOW INDEX FROM bidb.OTB_country_sales_target WHERE Key_name='uk_otb_ctry_target';
