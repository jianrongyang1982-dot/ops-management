-- ============================================================
-- 品类规则 · 增量列（OTB_category_rule）
--   1) month_coef1/2/3 —— 月份分配系数%（按当前季节的 1/2/3 个月，可编辑）
--   2) new_qty1/2/3    —— 新品数量（按当前季节的 1/2/3 个月，可编辑）
--   3) plan_spu/skc/sku —— Plan SPU/SKC/SKU（可编辑；初值从「季度类别设定」带出）
--   4) dev_req          —— 开发需求（可编辑文本）
--
-- 说明：
--   - 「月份分配金额」不落库，由前端按 采买金额 × 月份分配系数 实时计算。
--   - 「Full Plan SPU/SKC/SKU」不落库，查询时从 OTB_merchandise_plan 按季实时带出（只读）。
--   - month_coef*/new_qty*/plan_* 默认 NULL：NULL 表示“未录入”，前端按 0 展示；
--     plan_* 为 NULL 时查询接口回退显示 Full Plan 值作为初值。
--
-- 目标库：bidb（脚本自带库名）
-- 执行说明（OceanBase / MySQL）：
--   - OceanBase 不支持 ADD COLUMN IF NOT EXISTS；此处用 information_schema 守卫 +
--     prepared statement，可重复执行不报错。
--   - 本脚本只做结构变更，不预置业务数据。执行后刷新「品类规则」页即可编辑并保存。
-- ============================================================

-- 1) month_coef1
SET @has := (SELECT COUNT(*) FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA='bidb' AND LOWER(TABLE_NAME)=LOWER('OTB_category_rule') AND LOWER(COLUMN_NAME)=LOWER('month_coef1'));
SET @sql := IF(@has=0,
  'ALTER TABLE bidb.`OTB_category_rule` ADD COLUMN month_coef1 DECIMAL(8,2) DEFAULT NULL COMMENT ''月份分配系数1(可编辑)''',
  'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

-- 2) month_coef2
SET @has := (SELECT COUNT(*) FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA='bidb' AND LOWER(TABLE_NAME)=LOWER('OTB_category_rule') AND LOWER(COLUMN_NAME)=LOWER('month_coef2'));
SET @sql := IF(@has=0,
  'ALTER TABLE bidb.`OTB_category_rule` ADD COLUMN month_coef2 DECIMAL(8,2) DEFAULT NULL COMMENT ''月份分配系数2(可编辑)''',
  'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

-- 3) month_coef3
SET @has := (SELECT COUNT(*) FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA='bidb' AND LOWER(TABLE_NAME)=LOWER('OTB_category_rule') AND LOWER(COLUMN_NAME)=LOWER('month_coef3'));
SET @sql := IF(@has=0,
  'ALTER TABLE bidb.`OTB_category_rule` ADD COLUMN month_coef3 DECIMAL(8,2) DEFAULT NULL COMMENT ''月份分配系数3(可编辑)''',
  'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

-- 4) new_qty1
SET @has := (SELECT COUNT(*) FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA='bidb' AND LOWER(TABLE_NAME)=LOWER('OTB_category_rule') AND LOWER(COLUMN_NAME)=LOWER('new_qty1'));
SET @sql := IF(@has=0,
  'ALTER TABLE bidb.`OTB_category_rule` ADD COLUMN new_qty1 INT DEFAULT NULL COMMENT ''新品数量1(可编辑)''',
  'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

-- 5) new_qty2
SET @has := (SELECT COUNT(*) FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA='bidb' AND LOWER(TABLE_NAME)=LOWER('OTB_category_rule') AND LOWER(COLUMN_NAME)=LOWER('new_qty2'));
SET @sql := IF(@has=0,
  'ALTER TABLE bidb.`OTB_category_rule` ADD COLUMN new_qty2 INT DEFAULT NULL COMMENT ''新品数量2(可编辑)''',
  'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

-- 6) new_qty3
SET @has := (SELECT COUNT(*) FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA='bidb' AND LOWER(TABLE_NAME)=LOWER('OTB_category_rule') AND LOWER(COLUMN_NAME)=LOWER('new_qty3'));
SET @sql := IF(@has=0,
  'ALTER TABLE bidb.`OTB_category_rule` ADD COLUMN new_qty3 INT DEFAULT NULL COMMENT ''新品数量3(可编辑)''',
  'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

-- 7) plan_spu
SET @has := (SELECT COUNT(*) FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA='bidb' AND LOWER(TABLE_NAME)=LOWER('OTB_category_rule') AND LOWER(COLUMN_NAME)=LOWER('plan_spu'));
SET @sql := IF(@has=0,
  'ALTER TABLE bidb.`OTB_category_rule` ADD COLUMN plan_spu INT DEFAULT NULL COMMENT ''Plan SPU(可编辑)''',
  'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

-- 8) plan_skc
SET @has := (SELECT COUNT(*) FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA='bidb' AND LOWER(TABLE_NAME)=LOWER('OTB_category_rule') AND LOWER(COLUMN_NAME)=LOWER('plan_skc'));
SET @sql := IF(@has=0,
  'ALTER TABLE bidb.`OTB_category_rule` ADD COLUMN plan_skc INT DEFAULT NULL COMMENT ''Plan SKC(可编辑)''',
  'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

-- 9) plan_sku
SET @has := (SELECT COUNT(*) FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA='bidb' AND LOWER(TABLE_NAME)=LOWER('OTB_category_rule') AND LOWER(COLUMN_NAME)=LOWER('plan_sku'));
SET @sql := IF(@has=0,
  'ALTER TABLE bidb.`OTB_category_rule` ADD COLUMN plan_sku INT DEFAULT NULL COMMENT ''Plan SKU(可编辑)''',
  'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

-- 10) dev_req
SET @has := (SELECT COUNT(*) FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA='bidb' AND LOWER(TABLE_NAME)=LOWER('OTB_category_rule') AND LOWER(COLUMN_NAME)=LOWER('dev_req'));
SET @sql := IF(@has=0,
  'ALTER TABLE bidb.`OTB_category_rule` ADD COLUMN dev_req VARCHAR(255) DEFAULT NULL COMMENT ''开发需求(可编辑)''',
  'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

-- 核对（只读）
-- SHOW COLUMNS FROM bidb.OTB_category_rule;
