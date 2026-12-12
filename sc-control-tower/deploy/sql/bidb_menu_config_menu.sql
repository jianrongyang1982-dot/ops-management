-- ============================================================
-- 供应链控制塔 - 新增「菜单配置」菜单（幂等，可由用户手工执行）
-- 目标库：bidb
--
-- 变更内容：
--   1) 系统管理组新增菜单「菜单配置」/system/menu-config（仅管理员可见可用）；
--   2) 系统管理组内顺序重排：1 登录日志 → 2 在线人员 → 3 修改密码
--      → 4 权限配置 → 5 数据权限 → 6 菜单配置 → 7 操作日志
--      → 8 日志管理 → 9 接口管理 → 10 公告管理
--      → 11 海运查询日志 → 12 空运查询日志；
--   3) 仅授予超级管理员角色(is_admin=1)。
--
-- 说明：只新增/更新菜单与授权行，不建表、不改业务表。全部幂等写法。
-- ============================================================

-- 1) 新增菜单
INSERT INTO bidb.ops_menu
  (menu_code, menu_name, menu_name_en, path, icon, group_code, group_name, group_name_en,
   group_sort, sort_no, status, created_time, updated_time)
SELECT '/system/menu-config', '菜单配置', 'Menu Config', '/system/menu-config', 'Menu',
       'system-group', '系统管理', 'System', 110, 6, 1, NOW(), NOW()
FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM bidb.ops_menu WHERE menu_code = '/system/menu-config');

UPDATE bidb.ops_menu
SET menu_name = '菜单配置', menu_name_en = 'Menu Config', path = '/system/menu-config',
    icon = 'Menu', group_code = 'system-group', group_name = '系统管理', group_name_en = 'System',
    group_sort = 110, sort_no = 6, status = 1, updated_time = NOW()
WHERE menu_code = '/system/menu-config';

-- 2) 系统管理组内顺序重排
UPDATE bidb.ops_menu SET sort_no = 1  WHERE menu_code = '/system/login-log';
UPDATE bidb.ops_menu SET sort_no = 2  WHERE menu_code = '/system/online-users';
UPDATE bidb.ops_menu SET sort_no = 3  WHERE menu_code = '/system/change-password';
UPDATE bidb.ops_menu SET sort_no = 4  WHERE menu_code = '/system/permission';
UPDATE bidb.ops_menu SET sort_no = 5  WHERE menu_code = '/system/data-permission';
UPDATE bidb.ops_menu SET sort_no = 6  WHERE menu_code = '/system/menu-config';
UPDATE bidb.ops_menu SET sort_no = 7  WHERE menu_code = '/system/operation-log';
UPDATE bidb.ops_menu SET sort_no = 8  WHERE menu_code = '/system/log-manage';
UPDATE bidb.ops_menu SET sort_no = 9  WHERE menu_code = '/system/api-manage';
UPDATE bidb.ops_menu SET sort_no = 10 WHERE menu_code = '/system/announcement';
UPDATE bidb.ops_menu SET sort_no = 11 WHERE menu_code = '/system/ocean-query-log';
UPDATE bidb.ops_menu SET sort_no = 12 WHERE menu_code = '/system/air-query-log';

-- 3) 仅授予超级管理员角色
INSERT INTO bidb.ops_role_menu (role_code, menu_code, created_time)
SELECT r.role_code, '/system/menu-config', NOW()
FROM bidb.ops_role r
WHERE r.is_admin = 1
  AND NOT EXISTS (
    SELECT 1 FROM bidb.ops_role_menu rm
    WHERE rm.role_code = r.role_code AND rm.menu_code = '/system/menu-config'
  );

-- 验证
SELECT sort_no, menu_code, menu_name, status
  FROM bidb.ops_menu WHERE group_code = 'system-group' ORDER BY sort_no, id;
