-- ============================================================
-- 小类编码（subsub_id）· 增量列
--   1) OTB_merchandise_plan   （季度价格带 / 商品企划）新增 subsub_id
--   2) OTB_category_rule      （品类规划 / 品类规则）新增 subsub_id
--
-- 背景：
--   - OTB_category_price_band（价格带设定）此前已具备 subsub_id 列，无需变更。
--   - 本次要求「季度价格带」「价格带设定」「品类规划」三页均在后端保存/返回小类编码，
--     前端不展示，仅用于按 9 位小类编码精确匹配（避免同名歧义）。
--   - 小类编码真实口径：mdmbasedb.category 中 deptlevelid=5 共 3051 条，全部 9 位
--     （例如 101010101 / 200111164）；价格带表 subsub_id 亦为 9 位。
--
-- 说明：
--   - 仅做结构变更，不预置业务数据；存量行 subsub_id 为 NULL，后续在「引入企划」/
--     「初始化」时按小类名回填，或由用户手工维护。
--   - 后端写入均带 store.column_exists 守卫，未执行本脚本也不会报 1054。
--
-- 目标库：bidb（脚本自带库名）
-- 执行说明（OceanBase / MySQL）：
--   - OceanBase 不支持 ADD COLUMN IF NOT EXISTS；此处用 information_schema 守卫 +
--     prepared statement，可重复执行不报错。
-- ============================================================

-- 1) OTB_merchandise_plan.subsub_id
SET @has := (SELECT COUNT(*) FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA='bidb' AND LOWER(TABLE_NAME)=LOWER('OTB_merchandise_plan') AND LOWER(COLUMN_NAME)=LOWER('subsub_id'));
SET @sql := IF(@has=0,
  'ALTER TABLE bidb.`OTB_merchandise_plan` ADD COLUMN subsub_id VARCHAR(32) DEFAULT NULL COMMENT ''小类编码(9位，后端匹配用)''',
  'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

-- 2) OTB_category_rule.subsub_id
SET @has := (SELECT COUNT(*) FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA='bidb' AND LOWER(TABLE_NAME)=LOWER('OTB_category_rule') AND LOWER(COLUMN_NAME)=LOWER('subsub_id'));
SET @sql := IF(@has=0,
  'ALTER TABLE bidb.`OTB_category_rule` ADD COLUMN subsub_id VARCHAR(32) DEFAULT NULL COMMENT ''小类编码(9位，后端匹配用)''',
  'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

-- 核对（只读）
-- SHOW COLUMNS FROM bidb.OTB_merchandise_plan;
-- SHOW COLUMNS FROM bidb.OTB_category_rule;
