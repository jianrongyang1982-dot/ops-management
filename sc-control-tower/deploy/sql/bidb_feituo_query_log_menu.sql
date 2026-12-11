-- ============================================================
-- 供应链控制塔 - 「飞驼查询日志」菜单脚本
-- 目标库：bidb（DBA / 用户手工执行，幂等，可重复执行）
--
-- 说明：
--   将「集装箱查询」页的飞驼查询日志独立为一个菜单，放在「系统管理」组下面。
--   - 仅新增 1 条菜单 + ADMIN 授权，不改动任何业务表；
--   - 采用 INSERT ... WHERE NOT EXISTS 幂等；重复执行仅纠正分组/名称/排序，不产生重复。
-- ============================================================

-- 1) 菜单：系统管理 → 飞驼查询日志（sort_no=10，排在系统管理组末尾）
INSERT INTO bidb.ops_menu
  (menu_code, menu_name, menu_name_en, path, icon, group_code, group_name,
   group_name_en, group_sort, sort_no, status, created_time, updated_time)
SELECT '/system/feituo-query-log', '飞驼查询日志', 'Freightower Query Log',
       '/system/feituo-query-log', 'Document', 'system-group', '系统管理', 'System',
       110, 10, 1, NOW(), NOW()
FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM bidb.ops_menu WHERE menu_code = '/system/feituo-query-log');

-- 2) 已存在时只纠正分组/名称/排序/状态，避免重复执行后位置漂移
UPDATE bidb.ops_menu
SET menu_name = '飞驼查询日志',
    menu_name_en = 'Freightower Query Log',
    path = '/system/feituo-query-log',
    icon = 'Document',
    group_code = 'system-group',
    group_name = '系统管理',
    group_name_en = 'System',
    group_sort = 110,
    sort_no = 10,
    status = 1,
    updated_time = NOW()
WHERE menu_code = '/system/feituo-query-log';

-- 3) 授权 ADMIN（与系统管理组其他菜单一致）
INSERT INTO bidb.ops_role_menu (role_code, menu_code, created_time)
SELECT 'ADMIN', '/system/feituo-query-log', NOW()
FROM DUAL
WHERE NOT EXISTS (
  SELECT 1 FROM bidb.ops_role_menu
  WHERE role_code = 'ADMIN' AND menu_code = '/system/feituo-query-log'
);

-- 验证：
-- SELECT group_sort, group_code, group_name, sort_no, menu_code, menu_name, status
--   FROM bidb.ops_menu WHERE group_code = 'system-group' ORDER BY sort_no, id;
