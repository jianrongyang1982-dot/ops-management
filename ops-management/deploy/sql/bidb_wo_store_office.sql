-- ============================================================
-- 现场服务工单：门店店号 + 办公室 字段增量脚本
-- 目标库：bidb
-- 背景：
--   1. 申请单需录入门店店号，系统自动带出门店名称、地址、联系人、电话；
--   2. 除服务门店外，还需支持选择办公室；办公室名称 / 地址手工录入；
--   3. 原 service_address / contact_name / contact_phone 三个必填字段口径不变，
--      只是填充来源不同：门店=系统带出（只读），办公室=手工录入。
-- 执行方式：用 bidb 库执行权限手工执行（可重复执行，幂等）
-- 对应文档：deploy/现场服务工单与运输管理_数据库文档.md
-- ============================================================

-- ------------------------------------------------------------
-- 幂等新增列（OceanBase / MySQL 均适用）
-- ------------------------------------------------------------
SET @tbl = 'ops_wo_order';

-- 1. site_type：服务地点类型
SET @col_exists = (
  SELECT COUNT(*) FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA = 'bidb' AND TABLE_NAME = @tbl AND COLUMN_NAME = 'site_type'
);
SET @ddl = IF(@col_exists = 0,
  'ALTER TABLE bidb.ops_wo_order ADD COLUMN site_type TINYINT NOT NULL DEFAULT 1 COMMENT ''服务地点类型：1=门店 2=办公室'' AFTER brand_id',
  'SELECT ''site_type 已存在，跳过'' AS msg');
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- 2. store_no：门店店号
SET @col_exists = (
  SELECT COUNT(*) FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA = 'bidb' AND TABLE_NAME = @tbl AND COLUMN_NAME = 'store_no'
);
SET @ddl = IF(@col_exists = 0,
  'ALTER TABLE bidb.ops_wo_order ADD COLUMN store_no VARCHAR(50) NOT NULL DEFAULT '''' COMMENT ''门店店号（site_type=1 必填）'' AFTER site_type',
  'SELECT ''store_no 已存在，跳过'' AS msg');
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- 3. store_name：门店名称（按店号自动带出，冗余）
SET @col_exists = (
  SELECT COUNT(*) FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA = 'bidb' AND TABLE_NAME = @tbl AND COLUMN_NAME = 'store_name'
);
SET @ddl = IF(@col_exists = 0,
  'ALTER TABLE bidb.ops_wo_order ADD COLUMN store_name VARCHAR(200) NOT NULL DEFAULT '''' COMMENT ''门店名称，按店号自动带出'' AFTER store_no',
  'SELECT ''store_name 已存在，跳过'' AS msg');
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- 4. office_name：办公室名称（手工录入）
SET @col_exists = (
  SELECT COUNT(*) FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA = 'bidb' AND TABLE_NAME = @tbl AND COLUMN_NAME = 'office_name'
);
SET @ddl = IF(@col_exists = 0,
  'ALTER TABLE bidb.ops_wo_order ADD COLUMN office_name VARCHAR(200) NOT NULL DEFAULT '''' COMMENT ''办公室名称（site_type=2 手工录入）'' AFTER store_name',
  'SELECT ''office_name 已存在，跳过'' AS msg');
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- 5. office_address：办公室地址（手工录入）
SET @col_exists = (
  SELECT COUNT(*) FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA = 'bidb' AND TABLE_NAME = @tbl AND COLUMN_NAME = 'office_address'
);
SET @ddl = IF(@col_exists = 0,
  'ALTER TABLE bidb.ops_wo_order ADD COLUMN office_address VARCHAR(300) NOT NULL DEFAULT '''' COMMENT ''办公室地址（site_type=2 手工录入）'' AFTER office_name',
  'SELECT ''office_address 已存在，跳过'' AS msg');
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- 6. 索引：按门店店号查询
SET @idx_exists = (
  SELECT COUNT(*) FROM information_schema.STATISTICS
  WHERE TABLE_SCHEMA = 'bidb' AND TABLE_NAME = @tbl AND INDEX_NAME = 'idx_store_no'
);
SET @ddl = IF(@idx_exists = 0,
  'ALTER TABLE bidb.ops_wo_order ADD KEY idx_store_no (store_no)',
  'SELECT ''idx_store_no 已存在，跳过'' AS msg');
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- ------------------------------------------------------------
-- 校验：
--   SHOW COLUMNS FROM bidb.ops_wo_order LIKE '%store%';
--   SHOW COLUMNS FROM bidb.ops_wo_order LIKE '%office%';
-- ------------------------------------------------------------
