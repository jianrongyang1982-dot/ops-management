-- ============================================================
-- 供应链控制塔 - 运输管理调度流程增量脚本
-- 目标库：bidb
-- 用途：旧库已执行 bidb_tms.sql 时，把「派车单」流程升级为「调度单 + 司机扫码绑定配送单」流程
-- 执行方式：可重复执行；只新增缺失字段 / 菜单 / 授权，不删除数据
-- 对应文档：deploy/现场服务工单与运输管理模块方案.md（v1.7）
--           deploy/运输管理模块方案.md（v0.9）
-- ============================================================

-- ------------------------------------------------------------
-- 1. 调度单新增接单 / 绑定字段
-- ------------------------------------------------------------
SET @ddl := (
  SELECT IF(COUNT(*) = 0,
    'ALTER TABLE bidb.ops_tms_trip ADD COLUMN accept_time DATETIME DEFAULT NULL COMMENT ''司机接单时间'' AFTER completed_stops',
    'SELECT 1')
  FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA = 'bidb' AND TABLE_NAME = 'ops_tms_trip' AND COLUMN_NAME = 'accept_time'
);
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @ddl := (
  SELECT IF(COUNT(*) = 0,
    'ALTER TABLE bidb.ops_tms_trip ADD COLUMN accept_by VARCHAR(50) NOT NULL DEFAULT '''' COMMENT ''接单人 usercode'' AFTER accept_time',
    'SELECT 1')
  FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA = 'bidb' AND TABLE_NAME = 'ops_tms_trip' AND COLUMN_NAME = 'accept_by'
);
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @ddl := (
  SELECT IF(COUNT(*) = 0,
    'ALTER TABLE bidb.ops_tms_trip ADD COLUMN bind_time DATETIME DEFAULT NULL COMMENT ''扫码绑定配送单完成时间'' AFTER accept_by',
    'SELECT 1')
  FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA = 'bidb' AND TABLE_NAME = 'ops_tms_trip' AND COLUMN_NAME = 'bind_time'
);
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- ------------------------------------------------------------
-- 2. 配送单新增绑定字段
-- ------------------------------------------------------------
SET @ddl := (
  SELECT IF(COUNT(*) = 0,
    'ALTER TABLE bidb.ops_tms_order ADD COLUMN bind_time DATETIME DEFAULT NULL COMMENT ''司机扫码绑定时间'' AFTER status',
    'SELECT 1')
  FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA = 'bidb' AND TABLE_NAME = 'ops_tms_order' AND COLUMN_NAME = 'bind_time'
);
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @ddl := (
  SELECT IF(COUNT(*) = 0,
    'ALTER TABLE bidb.ops_tms_order ADD COLUMN bind_by VARCHAR(50) NOT NULL DEFAULT '''' COMMENT ''绑定人 usercode'' AFTER bind_time',
    'SELECT 1')
  FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA = 'bidb' AND TABLE_NAME = 'ops_tms_order' AND COLUMN_NAME = 'bind_by'
);
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- ------------------------------------------------------------
-- 3. 同步状态字段注释（仅注释变化，不改数据类型）
-- ------------------------------------------------------------
SET @ddl := (
  SELECT IF(MAX(COLUMN_COMMENT) = '状态：10待出车 20在途 30待关单 40已关单 50异常/取消',
    'ALTER TABLE bidb.ops_tms_trip MODIFY COLUMN status TINYINT NOT NULL DEFAULT 10 COMMENT ''状态：10待接单 20已接单待绑定 30已绑定待出车 40出车在途 50待关单 60已关单 90异常/取消''',
    'SELECT 1')
  FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA = 'bidb' AND TABLE_NAME = 'ops_tms_trip' AND COLUMN_NAME = 'status'
);
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @ddl := (
  SELECT IF(MAX(COLUMN_COMMENT) = '状态：10待调度 20待送达 30已送达 40已签收 50异常 51已完结',
    'ALTER TABLE bidb.ops_tms_order MODIFY COLUMN status TINYINT NOT NULL DEFAULT 10 COMMENT ''状态：10待绑定 20已绑定待出车 30在途 40已送达 50异常 51已完结''',
    'SELECT 1')
  FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA = 'bidb' AND TABLE_NAME = 'ops_tms_order' AND COLUMN_NAME = 'status'
);
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- ------------------------------------------------------------
-- 4. 新增 PC 菜单：配送线路 / 车辆执行 / 调度监控
-- ------------------------------------------------------------
INSERT INTO bidb.ops_menu
  (menu_code, menu_name, menu_name_en, path, icon, group_code, group_name, group_name_en, group_sort, sort_no, status, created_time, updated_time)
SELECT t.mc, t.mn, t.mne, t.p, t.ic, t.gc, t.gn, t.gne, t.gs, t.so, 1, NOW(), NOW()
FROM (
  SELECT '/tms/route'    AS mc, '配送线路'   AS mn, 'Routes'    AS mne, '/tms/route'    AS p, 'Guide'    AS ic, 'tms-group' AS gc, '运输管理' AS gn, 'Transportation' AS gne, 70 AS gs, 2 AS so
  UNION ALL SELECT '/tms/execution', '车辆执行', 'Execution', '/tms/execution', 'Video',   'tms-group', '运输管理', 'Transportation', 70, 8
  UNION ALL SELECT '/tms/monitor',    '调度监控', 'Monitor',   '/tms/monitor',    'Monitor', 'tms-group', '运输管理', 'Transportation', 70, 9
) t
WHERE NOT EXISTS (SELECT 1 FROM bidb.ops_menu m WHERE m.menu_code = t.mc);

-- 既有菜单改名：语义从派车 / 运单改为调度 / 配送
UPDATE bidb.ops_menu SET menu_name = '车辆资料', menu_name_en = 'Vehicles', updated_time = NOW() WHERE menu_code = '/tms/vehicle' AND menu_name <> '车辆资料';
UPDATE bidb.ops_menu SET menu_name = '车辆调度', menu_name_en = 'Scheduling', updated_time = NOW() WHERE menu_code = '/tms/dispatch' AND menu_name <> '车辆调度';
UPDATE bidb.ops_menu SET menu_name = '调度单详情', menu_name_en = 'Schedule Detail', updated_time = NOW() WHERE menu_code = '/tms/trip' AND menu_name <> '调度单详情';
UPDATE bidb.ops_menu SET menu_name = '配送单中心', menu_name_en = 'Delivery Orders', updated_time = NOW() WHERE menu_code = '/tms/orders' AND menu_name <> '配送单中心';
UPDATE bidb.ops_menu SET menu_name = '配送单详情', menu_name_en = 'Delivery Detail', updated_time = NOW() WHERE menu_code = '/tms/order' AND menu_name <> '配送单详情';

-- 调度员 / 超管授权新增菜单
INSERT INTO bidb.ops_role_menu (role_code, menu_code, created_time)
SELECT r.rc, m.menu_code, NOW()
FROM (SELECT 'TMS_DISPATCHER' AS rc UNION ALL SELECT 'ADMIN') r
JOIN bidb.ops_menu m ON m.menu_code IN ('/tms/route', '/tms/execution', '/tms/monitor')
WHERE NOT EXISTS (
  SELECT 1 FROM bidb.ops_role_menu rm
  WHERE rm.role_code = r.rc AND rm.menu_code = m.menu_code
);

-- ------------------------------------------------------------
-- 5. 验证
-- ------------------------------------------------------------
-- SELECT COLUMN_NAME, COLUMN_COMMENT FROM information_schema.COLUMNS WHERE TABLE_SCHEMA='bidb' AND TABLE_NAME='ops_tms_trip' AND COLUMN_NAME IN ('status','accept_time','accept_by','bind_time');
-- SELECT COLUMN_NAME, COLUMN_COMMENT FROM information_schema.COLUMNS WHERE TABLE_SCHEMA='bidb' AND TABLE_NAME='ops_tms_order' AND COLUMN_NAME IN ('status','bind_time','bind_by');
-- SELECT menu_code, menu_name FROM bidb.ops_menu WHERE group_code = 'tms-group' ORDER BY sort_no;
