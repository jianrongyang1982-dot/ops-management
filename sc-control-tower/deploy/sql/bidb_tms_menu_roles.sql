-- ============================================================
-- 供应链控制塔 - 运输管理 菜单与角色初始化
-- 目标库：bidb
-- 依赖：bidb_menu_permission.sql（ops_menu / ops_role / ops_role_menu 已存在）
-- 执行方式：可重复执行（INSERT ... SELECT WHERE NOT EXISTS）
-- ============================================================

-- ------------------------------------------------------------
-- 1. 新增菜单
-- ------------------------------------------------------------
INSERT INTO bidb.ops_menu
  (menu_code, menu_name, menu_name_en, path, icon, group_code, group_name, group_name_en, group_sort, sort_no, status, created_time, updated_time)
SELECT t.mc, t.mn, t.mne, t.p, t.ic, t.gc, t.gn, t.gne, t.gs, t.so, 1, NOW(), NOW()
FROM (
  SELECT '/tms/vehicle'         AS mc, '车辆资料'   AS mn, 'Vehicles'        AS mne, '/tms/vehicle'         AS p, 'Truck'    AS ic, 'tms-group' AS gc, '运输管理' AS gn, 'Transportation' AS gne, 70 AS gs, 1 AS so
  UNION ALL SELECT '/tms/vehicle/insurance', '车辆保险', 'Insurance', '/tms/vehicle/insurance', 'Document', 'tms-group', '运输管理', 'Transportation', 70, 2
  UNION ALL SELECT '/tms/vehicle/repair',    '车辆维修', 'Repairs',   '/tms/vehicle/repair',    'Tool',     'tms-group', '运输管理', 'Transportation', 70, 3
  UNION ALL SELECT '/tms/route',   '配送线路',   'Routes',          '/tms/route',    'Guide',     'tms-group', '运输管理', 'Transportation', 70, 4
  UNION ALL SELECT '/tms/driver',  '司机管理',   'Drivers',         '/tms/driver',   'User',      'tms-group', '运输管理', 'Transportation', 70, 5
  UNION ALL SELECT '/tms/plan',    '配送计划',   'Delivery Plans',  '/tms/plan',     'Upload',    'tms-group', '运输管理', 'Transportation', 70, 6
  UNION ALL SELECT '/tms/dispatch','车辆调度',   'Scheduling',      '/tms/dispatch', 'Guide',     'tms-group', '运输管理', 'Transportation', 70, 7
  UNION ALL SELECT '/tms/execution','车辆执行',  'Execution',       '/tms/execution','Video',     'tms-group', '运输管理', 'Transportation', 70, 8
  UNION ALL SELECT '/tms/monitor', '调度监控',   'Monitor',         '/tms/monitor',  'Monitor',   'tms-group', '运输管理', 'Transportation', 70, 9
  UNION ALL SELECT '/tms/trip',    '调度单详情', 'Schedule Detail', '/tms/trip/:id', 'Tickets',   'tms-group', '运输管理', 'Transportation', 70, 10
  UNION ALL SELECT '/tms/deliveries', '配送单查询', 'Delivery Search', '/tms/deliveries', 'List',   'tms-group', '运输管理', 'Transportation', 70, 11
  UNION ALL SELECT '/tms/delivery',  '配送单详情', 'Delivery Detail', '/tms/delivery/:sheetid', 'Document', 'tms-group', '运输管理', 'Transportation', 70, 12
) t
WHERE NOT EXISTS (SELECT 1 FROM bidb.ops_menu m WHERE m.menu_code = t.mc);

-- ------------------------------------------------------------
-- 2. 新增角色
-- ------------------------------------------------------------
INSERT INTO bidb.ops_role (role_code, role_name, role_name_en, remark, is_admin, status, created_time, updated_time)
SELECT 'TMS_DISPATCHER', '调度员', 'Transport Dispatcher', '运输管理车辆资料 / 配送线路 / 配送计划 / 车辆调度 / 车辆执行 / 调度监控 / 异常处置', 0, 1, NOW(), NOW()
WHERE NOT EXISTS (SELECT 1 FROM bidb.ops_role r WHERE r.role_code = 'TMS_DISPATCHER');

INSERT INTO bidb.ops_role (role_code, role_name, role_name_en, remark, is_admin, status, created_time, updated_time)
SELECT 'TMS_DRIVER', '司机', 'Driver', '运输管理司机端角色，使用 FastApp 移动端，无 PC 菜单', 0, 1, NOW(), NOW()
WHERE NOT EXISTS (SELECT 1 FROM bidb.ops_role r WHERE r.role_code = 'TMS_DRIVER');

-- ------------------------------------------------------------
-- 3. 角色-菜单授权
-- ------------------------------------------------------------
-- 调度员：7 个业务模块 + 支撑页（12 个菜单）
INSERT INTO bidb.ops_role_menu (role_code, menu_code, created_time)
SELECT 'TMS_DISPATCHER', m.menu_code, NOW()
FROM bidb.ops_menu m
WHERE m.menu_code IN (
  '/tms/vehicle', '/tms/vehicle/insurance', '/tms/vehicle/repair', '/tms/route',
  '/tms/driver', '/tms/plan', '/tms/dispatch', '/tms/execution', '/tms/monitor',
  '/tms/trip', '/tms/deliveries', '/tms/delivery'
)
  AND NOT EXISTS (
    SELECT 1 FROM bidb.ops_role_menu rm
    WHERE rm.role_code = 'TMS_DISPATCHER' AND rm.menu_code = m.menu_code
  );

-- 超级管理员：新增菜单全部授权
INSERT INTO bidb.ops_role_menu (role_code, menu_code, created_time)
SELECT 'ADMIN', m.menu_code, NOW()
FROM bidb.ops_menu m
WHERE m.menu_code IN (
  '/tms/vehicle', '/tms/vehicle/insurance', '/tms/vehicle/repair', '/tms/route',
  '/tms/driver', '/tms/plan', '/tms/dispatch', '/tms/execution', '/tms/monitor',
  '/tms/trip', '/tms/deliveries', '/tms/delivery'
)
  AND NOT EXISTS (
    SELECT 1 FROM bidb.ops_role_menu rm
    WHERE rm.role_code = 'ADMIN' AND rm.menu_code = m.menu_code
  );

-- 司机角色不授予 PC 菜单：司机通过 FastApp App 包操作，App 无派车 / 车辆调度入口。
-- 若确需司机在 PC 查看调度单，可单独授予 /tms/trip，但后端必须强制只看本人数据。

-- ------------------------------------------------------------
-- 4. 验证
-- ------------------------------------------------------------
-- SELECT menu_code, menu_name FROM bidb.ops_menu WHERE group_code = 'tms-group' ORDER BY sort_no;
-- SELECT role_code, role_name FROM bidb.ops_role WHERE role_code LIKE 'TMS_%';
-- SELECT role_code, menu_code FROM bidb.ops_role_menu WHERE menu_code LIKE '/tms/%' ORDER BY role_code, menu_code;
