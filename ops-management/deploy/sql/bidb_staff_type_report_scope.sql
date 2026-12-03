-- ============================================================
-- 员工岗位-类型映射表 报表业务范围字段增量脚本（PC / OP 报表细分）
-- 目标库：bidb
-- 用途：已执行旧版 bidb_staff_type_cfg.sql 的库，为 ops_staff_type_cfg 增量添加
--       report_scope_type / report_scope_value，用于 PC / OP 报表按各自业务范围过滤。
--       未建库时直接执行更新后的 bidb_staff_type_cfg.sql 即可，无需本脚本。
-- 执行方式：用 bidb 库执行权限手工执行（可重复执行，幂等）
-- 对应文档：deploy/现场服务工单与运输管理_数据库文档.md（v1.7）
-- 权威设计：deploy/现场服务工单与运输管理模块方案.md（v1.8）
-- ============================================================

-- 1. report_scope_type：业务范围维度
SET @ddl := (
  SELECT IF(COUNT(*) = 0,
    'ALTER TABLE bidb.ops_staff_type_cfg ADD COLUMN report_scope_type VARCHAR(20) NOT NULL DEFAULT '''' COMMENT ''报表业务范围维度：ALL/BRAND/STORE/LINE；空=未配置(不返回全量)'' AFTER staff_type_name',
    'SELECT 1')
  FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA = 'bidb'
    AND TABLE_NAME = 'ops_staff_type_cfg'
    AND COLUMN_NAME = 'report_scope_type'
);
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- 2. report_scope_value：业务范围值（多个以英文逗号分隔）
SET @ddl := (
  SELECT IF(COUNT(*) = 0,
    'ALTER TABLE bidb.ops_staff_type_cfg ADD COLUMN report_scope_value VARCHAR(1000) NOT NULL DEFAULT '''' COMMENT ''报表业务范围值：品牌编码/门店店号/线路ID，多个以英文逗号分隔'' AFTER report_scope_type',
    'SELECT 1')
  FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA = 'bidb'
    AND TABLE_NAME = 'ops_staff_type_cfg'
    AND COLUMN_NAME = 'report_scope_value'
);
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- 说明：
-- 1. 本脚本只加字段，不改写任何已有岗位配置数据；
-- 2. PC_STAFF / OP_STAFF 的 report_scope_type 默认为空（未配置），需项目方在配置页面
--    按实际业务范围配置为 BRAND / STORE / LINE 并填写 report_scope_value；
--    确需看全量的岗位可显式配置为 ALL；未配置（空值）时报表接口不返回全量数据；
-- 3. LOGI_DRIVER / LOGI_REPAIR 等类型仍按本人数据过滤，不受本字段影响；
-- 4. 菜单权限仍由 ops_role / ops_role_menu 控制，本字段只用于业务数据过滤。
