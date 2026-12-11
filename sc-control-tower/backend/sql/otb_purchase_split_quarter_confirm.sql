-- ============================================================
-- MMS 2027 OTB 编制系统 · 采购分解「按季确认」增量脚本
-- 目标库：bidb（与既有 OTB 模块一致，代码中以 bidb.表名 全限定访问）
-- 用途：已建 OTB_purchase_split 的库，为其增量添加 q1_status ~ q4_status，
--       用于「每季度独立确认」：某季确认后，采购分解该季度才可进入品类分解（分配）。
--       未建表时直接执行更新后的 otb_planning_schema.sql 即可，无需本脚本。
-- 执行方式：用 bidb 库执行权限由项目方手工执行（可重复执行，幂等）
-- 对应文档：docs/MMS2027_OTB_十菜单系统开发文档.md（§3.3 / §4 / §11.3 / §11.6）
-- 说明：默认 'draft'（未确认）；确认后置 'confirmed'。
--       本脚本只加字段，不改写任何已有采购分解数据（历史记录默认视为未确认）。
-- ============================================================

-- 1. q1_status：Q1 确认状态
SET @ddl := (
  SELECT IF(COUNT(*) = 0,
    'ALTER TABLE bidb.OTB_purchase_split ADD COLUMN q1_status VARCHAR(16) NOT NULL DEFAULT ''draft'' COMMENT ''Q1确认状态：draft/confirmed'' AFTER status',
    'SELECT 1')
  FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA = 'bidb'
    AND TABLE_NAME = 'OTB_purchase_split'
    AND COLUMN_NAME = 'q1_status'
);
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- 2. q2_status：Q2 确认状态
SET @ddl := (
  SELECT IF(COUNT(*) = 0,
    'ALTER TABLE bidb.OTB_purchase_split ADD COLUMN q2_status VARCHAR(16) NOT NULL DEFAULT ''draft'' COMMENT ''Q2确认状态：draft/confirmed'' AFTER q1_status',
    'SELECT 1')
  FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA = 'bidb'
    AND TABLE_NAME = 'OTB_purchase_split'
    AND COLUMN_NAME = 'q2_status'
);
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- 3. q3_status：Q3 确认状态
SET @ddl := (
  SELECT IF(COUNT(*) = 0,
    'ALTER TABLE bidb.OTB_purchase_split ADD COLUMN q3_status VARCHAR(16) NOT NULL DEFAULT ''draft'' COMMENT ''Q3确认状态：draft/confirmed'' AFTER q2_status',
    'SELECT 1')
  FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA = 'bidb'
    AND TABLE_NAME = 'OTB_purchase_split'
    AND COLUMN_NAME = 'q3_status'
);
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- 4. q4_status：Q4 确认状态
SET @ddl := (
  SELECT IF(COUNT(*) = 0,
    'ALTER TABLE bidb.OTB_purchase_split ADD COLUMN q4_status VARCHAR(16) NOT NULL DEFAULT ''draft'' COMMENT ''Q4确认状态：draft/confirmed'' AFTER q3_status',
    'SELECT 1')
  FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA = 'bidb'
    AND TABLE_NAME = 'OTB_purchase_split'
    AND COLUMN_NAME = 'q4_status'
);
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- 说明：
-- 1. 本脚本只加 4 个状态列，不改写任何已有采购分解数据；
-- 2. 历史采购分解记录默认 q1_status~q4_status = 'draft'（未确认），需业务方逐季重新确认；
-- 3. 四季全部确认后，主表 status 自动同步为 'confirmed'（由后端按季确认接口维护）；
-- 4. 脚本必须在后端升级前执行，否则涉及采购季度确认的接口会因缺列报 1054。
