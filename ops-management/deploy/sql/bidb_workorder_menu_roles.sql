-- ============================================================
-- 运营管理系统 - 现场服务工单 菜单与角色初始化
-- 目标库：bidb
-- 依赖：bidb_menu_permission.sql（ops_menu / ops_role / ops_role_menu 已存在）
-- 执行方式：可重复执行（INSERT ... SELECT WHERE NOT EXISTS）
-- ============================================================

-- ------------------------------------------------------------
-- 1. 新增菜单（菜单编码 = 前端路由 path）
-- ------------------------------------------------------------
INSERT INTO bidb.ops_menu
  (menu_code, menu_name, menu_name_en, path, icon, group_code, group_name, group_name_en, group_sort, sort_no, status, created_time, updated_time)
SELECT t.mc, t.mn, t.mne, t.p, t.ic, t.gc, t.gn, t.gne, t.gs, t.so, 1, NOW(), NOW()
FROM (
  SELECT '/wo/apply'   AS mc, '我的申请'   AS mn, 'My Applications' AS mne, '/wo/apply'   AS p, 'Document'  AS ic, 'wo-group' AS gc, '现场服务工单' AS gn, 'Field Service' AS gne, 80 AS gs, 1 AS so
  UNION ALL SELECT '/wo/monitor', '派工监控台', 'Dispatch Monitor', '/wo/monitor', 'DataBoard', 'wo-group', '现场服务工单', 'Field Service', 80, 2
  UNION ALL SELECT '/wo/tasks',   '我的任务',   'My Tasks',        '/wo/tasks',   'Tools',     'wo-group', '现场服务工单', 'Field Service', 80, 3
  UNION ALL SELECT '/wo/detail',  '工单详情',   'Work Order Detail','/wo/detail/:id', 'Tickets', 'wo-group', '现场服务工单', 'Field Service', 80, 4
) t
WHERE NOT EXISTS (SELECT 1 FROM bidb.ops_menu m WHERE m.menu_code = t.mc);

-- ------------------------------------------------------------
-- 2. 新增角色
-- ------------------------------------------------------------
INSERT INTO bidb.ops_role (role_code, role_name, role_name_en, remark, is_admin, status, created_time, updated_time)
SELECT 'WO_DISPATCHER', '派工管理员', 'Work Order Dispatcher', '现场服务工单派工 / 改派 / 关单 / 退回', 0, 1, NOW(), NOW()
WHERE NOT EXISTS (SELECT 1 FROM bidb.ops_role r WHERE r.role_code = 'WO_DISPATCHER');

INSERT INTO bidb.ops_role (role_code, role_name, role_name_en, remark, is_admin, status, created_time, updated_time)
SELECT 'WO_TECHNICIAN', '改造师傅', 'Field Technician', '现场服务工单执行人（内部编码保留 Technician 语义）', 0, 1, NOW(), NOW()
WHERE NOT EXISTS (SELECT 1 FROM bidb.ops_role r WHERE r.role_code = 'WO_TECHNICIAN');

-- 兼容：若基础脚本未初始化 STAFF，这里补建
INSERT INTO bidb.ops_role (role_code, role_name, role_name_en, remark, is_admin, status, created_time, updated_time)
SELECT 'STAFF', '普通员工', 'Staff', '基础角色，具体菜单按需授权', 0, 1, NOW(), NOW()
WHERE NOT EXISTS (SELECT 1 FROM bidb.ops_role r WHERE r.role_code = 'STAFF');

-- ------------------------------------------------------------
-- 3. 角色-菜单授权
-- ------------------------------------------------------------
-- 派工管理员：全部 4 个菜单
INSERT INTO bidb.ops_role_menu (role_code, menu_code, created_time)
SELECT 'WO_DISPATCHER', m.menu_code, NOW()
FROM bidb.ops_menu m
WHERE m.menu_code IN ('/wo/apply', '/wo/monitor', '/wo/tasks', '/wo/detail')
  AND NOT EXISTS (
    SELECT 1 FROM bidb.ops_role_menu rm
    WHERE rm.role_code = 'WO_DISPATCHER' AND rm.menu_code = m.menu_code
  );

-- 改造师傅：申请 / 我的任务 / 详情
INSERT INTO bidb.ops_role_menu (role_code, menu_code, created_time)
SELECT 'WO_TECHNICIAN', m.menu_code, NOW()
FROM bidb.ops_menu m
WHERE m.menu_code IN ('/wo/apply', '/wo/tasks', '/wo/detail')
  AND NOT EXISTS (
    SELECT 1 FROM bidb.ops_role_menu rm
    WHERE rm.role_code = 'WO_TECHNICIAN' AND rm.menu_code = m.menu_code
  );

-- 普通员工：申请 / 详情
INSERT INTO bidb.ops_role_menu (role_code, menu_code, created_time)
SELECT 'STAFF', m.menu_code, NOW()
FROM bidb.ops_menu m
WHERE m.menu_code IN ('/wo/apply', '/wo/detail')
  AND NOT EXISTS (
    SELECT 1 FROM bidb.ops_role_menu rm
    WHERE rm.role_code = 'STAFF' AND rm.menu_code = m.menu_code
  );

-- 超级管理员：新增菜单全部授权
INSERT INTO bidb.ops_role_menu (role_code, menu_code, created_time)
SELECT 'ADMIN', m.menu_code, NOW()
FROM bidb.ops_menu m
WHERE m.menu_code IN ('/wo/apply', '/wo/monitor', '/wo/tasks', '/wo/detail')
  AND NOT EXISTS (
    SELECT 1 FROM bidb.ops_role_menu rm
    WHERE rm.role_code = 'ADMIN' AND rm.menu_code = m.menu_code
  );

-- ------------------------------------------------------------
-- 4. 验证
-- ------------------------------------------------------------
-- SELECT menu_code, menu_name FROM bidb.ops_menu WHERE group_code = 'wo-group' ORDER BY sort_no;
-- SELECT role_code, role_name FROM bidb.ops_role WHERE role_code LIKE 'WO_%';
-- SELECT role_code, menu_code FROM bidb.ops_role_menu WHERE menu_code LIKE '/wo/%' ORDER BY role_code, menu_code;
