-- ============================================================
-- 供应链控制塔 - 「物流跟踪」菜单改造 + 飞驼查询日志拆分
-- 目标库：bidb（DBA / 用户手工执行，幂等，可重复执行）
--
-- 改造内容：
--   1. 分组「集装箱(container-group)」更名为「物流跟踪(Logistics Tracking)」；
--   2. 组内顺序：1 集装箱跟踪 → 2 空运单跟踪(新) → 3 集装箱看板 → 4 集装箱查询 → 5 空运单查询；
--      新增菜单 /container/air-list（空运单跟踪，允许录入）；
--      /container/air-query 名称由「空运查询」改为「空运单查询」；
--   3. 「飞驼查询日志」拆分为「海运查询日志」+「空运查询日志」两个菜单（系统管理组），
--      原单一菜单 /system/feituo-query-log 停用（status=0，不删除，保留回滚）。
--
-- 说明：只新增/更新菜单与授权行，不建表、不改业务表。全部使用幂等写法。
-- ============================================================

-- ------------------------------------------------------------
-- 一、分组更名：集装箱 -> 物流跟踪
-- ------------------------------------------------------------
UPDATE bidb.ops_menu
SET group_name = '物流跟踪',
    group_name_en = 'Logistics Tracking',
    updated_time = NOW()
WHERE group_code = 'container-group';

-- ------------------------------------------------------------
-- 二、新增「空运单跟踪」菜单（允许录入，路径 /container/air-list）
-- ------------------------------------------------------------
INSERT INTO bidb.ops_menu
  (menu_code, menu_name, menu_name_en, path, icon, group_code, group_name, group_name_en,
   group_sort, sort_no, status, created_time, updated_time)
SELECT '/container/air-list', '空运单跟踪', 'Air Waybill Tracking', '/container/air-list', 'Promotion',
       'container-group', '物流跟踪', 'Logistics Tracking', 30, 2, 1, NOW(), NOW()
FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM bidb.ops_menu WHERE menu_code = '/container/air-list');

-- 已存在时纠正属性
UPDATE bidb.ops_menu
SET menu_name = '空运单跟踪', menu_name_en = 'Air Waybill Tracking', path = '/container/air-list',
    icon = 'Promotion', group_code = 'container-group', group_name = '物流跟踪',
    group_name_en = 'Logistics Tracking', group_sort = 30, sort_no = 2, status = 1, updated_time = NOW()
WHERE menu_code = '/container/air-list';

-- ------------------------------------------------------------
-- 三、物流跟踪组内顺序与名称（1-5）
-- ------------------------------------------------------------
UPDATE bidb.ops_menu SET menu_name = '集装箱跟踪', menu_name_en = 'Container Tracking',  group_code = 'container-group', group_name = '物流跟踪', group_name_en = 'Logistics Tracking', group_sort = 30, sort_no = 1, status = 1, updated_time = NOW() WHERE menu_code = '/container/list';
UPDATE bidb.ops_menu SET menu_name = '空运单跟踪', menu_name_en = 'Air Waybill Tracking', group_code = 'container-group', group_name = '物流跟踪', group_name_en = 'Logistics Tracking', group_sort = 30, sort_no = 2, status = 1, updated_time = NOW() WHERE menu_code = '/container/air-list';
UPDATE bidb.ops_menu SET menu_name = '集装箱看板', menu_name_en = 'Container Dashboard', group_code = 'container-group', group_name = '物流跟踪', group_name_en = 'Logistics Tracking', group_sort = 30, sort_no = 3, status = 1, updated_time = NOW() WHERE menu_code = '/container/dashboard';
UPDATE bidb.ops_menu SET menu_name = '集装箱查询', menu_name_en = 'Container Query',     group_code = 'container-group', group_name = '物流跟踪', group_name_en = 'Logistics Tracking', group_sort = 30, sort_no = 4, status = 1, updated_time = NOW() WHERE menu_code = '/container/query';
UPDATE bidb.ops_menu SET menu_name = '空运单查询', menu_name_en = 'Air Freight Query',   group_code = 'container-group', group_name = '物流跟踪', group_name_en = 'Logistics Tracking', group_sort = 30, sort_no = 5, status = 1, updated_time = NOW() WHERE menu_code = '/container/air-query';

-- ------------------------------------------------------------
-- 四、飞驼查询日志拆分：海运查询日志 + 空运查询日志（系统管理组）
-- ------------------------------------------------------------
INSERT INTO bidb.ops_menu
  (menu_code, menu_name, menu_name_en, path, icon, group_code, group_name, group_name_en,
   group_sort, sort_no, status, created_time, updated_time)
SELECT '/system/ocean-query-log', '海运查询日志', 'Ocean Query Log', '/system/ocean-query-log', 'Document',
       'system-group', '系统管理', 'System', 110, 10, 1, NOW(), NOW()
FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM bidb.ops_menu WHERE menu_code = '/system/ocean-query-log');

INSERT INTO bidb.ops_menu
  (menu_code, menu_name, menu_name_en, path, icon, group_code, group_name, group_name_en,
   group_sort, sort_no, status, created_time, updated_time)
SELECT '/system/air-query-log', '空运查询日志', 'Air Query Log', '/system/air-query-log', 'Document',
       'system-group', '系统管理', 'System', 110, 11, 1, NOW(), NOW()
FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM bidb.ops_menu WHERE menu_code = '/system/air-query-log');

UPDATE bidb.ops_menu SET menu_name = '海运查询日志', menu_name_en = 'Ocean Query Log', group_code = 'system-group', group_name = '系统管理', group_name_en = 'System', group_sort = 110, sort_no = 10, status = 1, updated_time = NOW() WHERE menu_code = '/system/ocean-query-log';
UPDATE bidb.ops_menu SET menu_name = '空运查询日志', menu_name_en = 'Air Query Log',   group_code = 'system-group', group_name = '系统管理', group_name_en = 'System', group_sort = 110, sort_no = 11, status = 1, updated_time = NOW() WHERE menu_code = '/system/air-query-log';

-- 停用旧的单一「飞驼查询日志」菜单（保留行，便于回滚）
UPDATE bidb.ops_menu SET status = 0, updated_time = NOW() WHERE menu_code = '/system/feituo-query-log';

-- ------------------------------------------------------------
-- 五、授权：新增菜单授予现有全部角色 + ADMIN
-- ------------------------------------------------------------
INSERT INTO bidb.ops_role_menu (role_code, menu_code, created_time)
SELECT r.role_code, m.menu_code, NOW()
FROM bidb.ops_role r
CROSS JOIN (
  SELECT '/container/air-list' AS menu_code
  UNION ALL SELECT '/system/ocean-query-log'
  UNION ALL SELECT '/system/air-query-log'
) m
WHERE NOT EXISTS (
  SELECT 1 FROM bidb.ops_role_menu rm
  WHERE rm.role_code = r.role_code AND rm.menu_code = m.menu_code
);

-- ------------------------------------------------------------
-- 验证：
-- SELECT group_sort, group_code, group_name, sort_no, menu_code, menu_name, status
--   FROM bidb.ops_menu WHERE group_code = 'container-group' ORDER BY sort_no, id;
-- SELECT sort_no, menu_code, menu_name, status
--   FROM bidb.ops_menu WHERE group_code = 'system-group' ORDER BY sort_no, id;
-- ------------------------------------------------------------
