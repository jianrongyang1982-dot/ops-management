-- ============================================================
-- MMS 2027 OTB 编制系统 · 采购分解「新老品分开确认」增量脚本
-- 目标库：bidb（与既有 OTB 模块一致，代码中以 bidb.表名 全限定访问）
-- 用途：已建 OTB_purchase_split 的库，为其增量添加
--       q1..q4_new_status（新品确认）/ q1..q4_old_status（老品确认）共 8 列。
--       同一季度「新品」与「老品」均确认后，该季才可「分配」进入品类规划。
--       原有 q1_status~q4_status 保留为「该季聚合状态」（新品&老品均确认=confirmed）。
-- 执行方式：用 bidb 库执行权限由项目方手工执行（可重复执行，幂等）
-- 对应文档：docs/MMS2027_OTB_十菜单系统开发文档.md（§3.3 / §4 / §11.3 / §11.6）
-- 说明：默认 'draft'（未确认）；确认后置 'confirmed'。
--       本脚本只加字段，不改写任何已有采购分解数据（历史记录默认视为未确认）。
-- 前置：须先执行 otb_purchase_split_quarter_confirm.sql（q1_status~q4_status 已存在）。
-- ============================================================

-- 1. q1_new_status：Q1 新品确认状态
SET @ddl := (
  SELECT IF(COUNT(*) = 0,
    'ALTER TABLE bidb.OTB_purchase_split ADD COLUMN q1_new_status VARCHAR(16) NOT NULL DEFAULT ''draft'' COMMENT ''Q1新品确认状态：draft/confirmed'' AFTER q4_status',
    'SELECT 1')
  FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA = 'bidb'
    AND TABLE_NAME = 'OTB_purchase_split'
    AND COLUMN_NAME = 'q1_new_status'
);
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- 2. q1_old_status：Q1 老品确认状态
SET @ddl := (
  SELECT IF(COUNT(*) = 0,
    'ALTER TABLE bidb.OTB_purchase_split ADD COLUMN q1_old_status VARCHAR(16) NOT NULL DEFAULT ''draft'' COMMENT ''Q1老品确认状态：draft/confirmed'' AFTER q1_new_status',
    'SELECT 1')
  FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA = 'bidb'
    AND TABLE_NAME = 'OTB_purchase_split'
    AND COLUMN_NAME = 'q1_old_status'
);
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- 3. q2_new_status：Q2 新品确认状态
SET @ddl := (
  SELECT IF(COUNT(*) = 0,
    'ALTER TABLE bidb.OTB_purchase_split ADD COLUMN q2_new_status VARCHAR(16) NOT NULL DEFAULT ''draft'' COMMENT ''Q2新品确认状态：draft/confirmed'' AFTER q1_old_status',
    'SELECT 1')
  FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA = 'bidb'
    AND TABLE_NAME = 'OTB_purchase_split'
    AND COLUMN_NAME = 'q2_new_status'
);
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- 4. q2_old_status：Q2 老品确认状态
SET @ddl := (
  SELECT IF(COUNT(*) = 0,
    'ALTER TABLE bidb.OTB_purchase_split ADD COLUMN q2_old_status VARCHAR(16) NOT NULL DEFAULT ''draft'' COMMENT ''Q2老品确认状态：draft/confirmed'' AFTER q2_new_status',
    'SELECT 1')
  FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA = 'bidb'
    AND TABLE_NAME = 'OTB_purchase_split'
    AND COLUMN_NAME = 'q2_old_status'
);
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- 5. q3_new_status：Q3 新品确认状态
SET @ddl := (
  SELECT IF(COUNT(*) = 0,
    'ALTER TABLE bidb.OTB_purchase_split ADD COLUMN q3_new_status VARCHAR(16) NOT NULL DEFAULT ''draft'' COMMENT ''Q3新品确认状态：draft/confirmed'' AFTER q2_old_status',
    'SELECT 1')
  FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA = 'bidb'
    AND TABLE_NAME = 'OTB_purchase_split'
    AND COLUMN_NAME = 'q3_new_status'
);
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- 6. q3_old_status：Q3 老品确认状态
SET @ddl := (
  SELECT IF(COUNT(*) = 0,
    'ALTER TABLE bidb.OTB_purchase_split ADD COLUMN q3_old_status VARCHAR(16) NOT NULL DEFAULT ''draft'' COMMENT ''Q3老品确认状态：draft/confirmed'' AFTER q3_new_status',
    'SELECT 1')
  FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA = 'bidb'
    AND TABLE_NAME = 'OTB_purchase_split'
    AND COLUMN_NAME = 'q3_old_status'
);
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- 7. q4_new_status：Q4 新品确认状态
SET @ddl := (
  SELECT IF(COUNT(*) = 0,
    'ALTER TABLE bidb.OTB_purchase_split ADD COLUMN q4_new_status VARCHAR(16) NOT NULL DEFAULT ''draft'' COMMENT ''Q4新品确认状态：draft/confirmed'' AFTER q3_old_status',
    'SELECT 1')
  FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA = 'bidb'
    AND TABLE_NAME = 'OTB_purchase_split'
    AND COLUMN_NAME = 'q4_new_status'
);
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- 8. q4_old_status：Q4 老品确认状态
SET @ddl := (
  SELECT IF(COUNT(*) = 0,
    'ALTER TABLE bidb.OTB_purchase_split ADD COLUMN q4_old_status VARCHAR(16) NOT NULL DEFAULT ''draft'' COMMENT ''Q4老品确认状态：draft/confirmed'' AFTER q4_new_status',
    'SELECT 1')
  FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA = 'bidb'
    AND TABLE_NAME = 'OTB_purchase_split'
    AND COLUMN_NAME = 'q4_old_status'
);
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- 说明：
-- 1. 本脚本只加 8 个状态列，不改写任何已有采购分解数据；
-- 2. 历史采购分解记录默认 q*_new_status / q*_old_status = 'draft'（未确认），需业务方逐季重新确认；
-- 3. 同一季度新品&老品均确认后，后端自动将 q{n}_status 聚合为 'confirmed'，四季全确认则主表 status='confirmed'；
-- 4. 脚本必须在后端升级前执行，否则涉及新老品确认的接口会因缺列报 1054。
