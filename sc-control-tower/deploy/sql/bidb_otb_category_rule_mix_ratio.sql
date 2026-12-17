-- ============================================================
-- 品类规则 · 增量列（OTB_category_rule）
--   1) otb_mix       —— OTB Mix%（每个价格带可编辑）
--   2) subsub_ratio  —— 采购分配占比%（小类级，可编辑，各小类合计≈100）
--
-- 目标库：bidb（脚本自带库名）
-- 执行说明（OceanBase / MySQL）：
--   - OceanBase 不支持 ADD COLUMN IF NOT EXISTS；此处用 information_schema 守卫 +
--     prepared statement，可重复执行不报错。
--   - 本脚本只做结构变更，不预置业务数据。执行后刷新「品类规则」页即可编辑并保存。
-- ============================================================

-- 1) otb_mix
SET @has_mix := (
  SELECT COUNT(*) FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA='bidb' AND LOWER(TABLE_NAME)=LOWER('OTB_category_rule')
    AND LOWER(COLUMN_NAME)=LOWER('otb_mix')
);
SET @sql_mix := IF(@has_mix=0,
  'ALTER TABLE bidb.`OTB_category_rule` ADD COLUMN otb_mix DECIMAL(6,2) DEFAULT 0 COMMENT ''OTB Mix%(每价格带可编辑)'' AFTER avg_price',
  'SELECT 1');
PREPARE stmt_mix FROM @sql_mix; EXECUTE stmt_mix; DEALLOCATE PREPARE stmt_mix;

-- 2) subsub_ratio
SET @has_ratio := (
  SELECT COUNT(*) FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA='bidb' AND LOWER(TABLE_NAME)=LOWER('OTB_category_rule')
    AND LOWER(COLUMN_NAME)=LOWER('subsub_ratio')
);
SET @sql_ratio := IF(@has_ratio=0,
  'ALTER TABLE bidb.`OTB_category_rule` ADD COLUMN subsub_ratio DECIMAL(8,4) DEFAULT 0 COMMENT ''采购分配占比%(小类级可编辑)'' AFTER otb_mix',
  'SELECT 1');
PREPARE stmt_ratio FROM @sql_ratio; EXECUTE stmt_ratio; DEALLOCATE PREPARE stmt_ratio;

-- 核对（只读）
-- SHOW COLUMNS FROM bidb.OTB_category_rule;
