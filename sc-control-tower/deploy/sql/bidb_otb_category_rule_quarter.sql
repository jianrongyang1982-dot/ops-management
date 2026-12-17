-- ============================================================
-- 品类规则 · 季度维度（OTB_category_rule）
--   - 新增 fiscal_quarter 列（Q1~Q4）：品类规则数据按「财年 × 季度」隔离
--     （Q1 引入过商品企划、Q2 未引入，则切到 Q2 数据为空）
--   - 唯一键改为包含 fiscal_quarter，避免同小类/价格带在不同季度冲突
--
-- 目标库：bidb（脚本自带库名）
-- 执行说明（OceanBase / MySQL）：
--   - 用 information_schema 守卫 + prepared statement，可重复执行。
--   - 既有数据默认归属 Q1（新增列 DEFAULT 'Q1'，历史行会回填为 Q1）。
-- ============================================================

-- 1) 新增 fiscal_quarter 列
SET @has_q := (
  SELECT COUNT(*) FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA='bidb' AND LOWER(TABLE_NAME)=LOWER('OTB_category_rule')
    AND LOWER(COLUMN_NAME)=LOWER('fiscal_quarter')
);
SET @sql_q := IF(@has_q=0,
  'ALTER TABLE bidb.`OTB_category_rule` ADD COLUMN fiscal_quarter VARCHAR(8) NOT NULL DEFAULT ''Q1'' COMMENT ''季度 Q1~Q4'' AFTER fiscal_year',
  'SELECT 1');
PREPARE stmt_q FROM @sql_q; EXECUTE stmt_q; DEALLOCATE PREPARE stmt_q;

-- 2) 重建唯一键（含 fiscal_quarter）
SET @has_uk := (
  SELECT COUNT(*) FROM information_schema.STATISTICS
  WHERE TABLE_SCHEMA='bidb' AND LOWER(TABLE_NAME)=LOWER('OTB_category_rule')
    AND INDEX_NAME='uk_otb_category_rule'
);
SET @drop_uk := IF(@has_uk>0, 'ALTER TABLE bidb.`OTB_category_rule` DROP INDEX uk_otb_category_rule', 'SELECT 1');
PREPARE stmt_d FROM @drop_uk; EXECUTE stmt_d; DEALLOCATE PREPARE stmt_d;

ALTER TABLE bidb.`OTB_category_rule`
  ADD UNIQUE KEY uk_otb_category_rule (fiscal_year, fiscal_quarter, bu_code, brand, category_id, row_key);

-- 3) 普通索引（按季度过滤）——幂等
SET @has_idx := (
  SELECT COUNT(*) FROM information_schema.STATISTICS
  WHERE TABLE_SCHEMA='bidb' AND LOWER(TABLE_NAME)=LOWER('OTB_category_rule')
    AND INDEX_NAME='idx_otb_cat_rule_q'
);
SET @add_idx := IF(@has_idx=0,
  'ALTER TABLE bidb.`OTB_category_rule` ADD KEY idx_otb_cat_rule_q (fiscal_year, fiscal_quarter, bu_code, brand, category_id)',
  'SELECT 1');
PREPARE stmt_i FROM @add_idx; EXECUTE stmt_i; DEALLOCATE PREPARE stmt_i;

-- 核对（只读）
-- SHOW COLUMNS FROM bidb.OTB_category_rule;
-- SHOW INDEX FROM bidb.OTB_category_rule;
