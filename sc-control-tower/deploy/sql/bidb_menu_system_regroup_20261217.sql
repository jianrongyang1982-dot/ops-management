-- =====================================================================
-- 系统管理菜单重组（2026-12-17）
-- 目标库：bidb，可重复执行（幂等）。
-- 内容：
--   1) 新增文件夹「日志管理」，把 登录日志 / 海运查询日志 / 空运查询日志 转入；
--   2) 新增文件夹「权限管理」，把 人员查询 / 菜单配置 / 权限配置 / 数据权限 转入；
--   3) 其余根菜单排序整理。
-- 说明：菜单号(menu_code)不变 → 既有角色授权 ops_role_menu 自动沿用，无需重配。
-- 执行：由用户手工执行；AI 不落库。
-- =====================================================================

-- ---------------------------------------------------------------------
-- 1) 新增「日志管理」文件夹（path 留空，menu_level=2）
-- ---------------------------------------------------------------------
INSERT INTO bidb.ops_menu
  (menu_code, menu_name, menu_name_en, path, icon, group_code, group_name,
   group_name_en, group_sort, sort_no, status, parent_code, menu_level, created_time, updated_time)
SELECT 'system-log-folder', '日志管理', 'Log Management', '', 'Document',
       'system-group', '系统管理', 'System Management', 130, 1, 1, '', 2, NOW(), NOW()
FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM bidb.ops_menu WHERE menu_code = 'system-log-folder');

-- ---------------------------------------------------------------------
-- 2) 新增「权限管理」文件夹
-- ---------------------------------------------------------------------
INSERT INTO bidb.ops_menu
  (menu_code, menu_name, menu_name_en, path, icon, group_code, group_name,
   group_name_en, group_sort, sort_no, status, parent_code, menu_level, created_time, updated_time)
SELECT 'system-perm-folder', '权限管理', 'Permission Management', '', 'Lock',
       'system-group', '系统管理', 'System Management', 130, 2, 1, '', 2, NOW(), NOW()
FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM bidb.ops_menu WHERE menu_code = 'system-perm-folder');

-- ---------------------------------------------------------------------
-- 3) 三个日志菜单转入「日志管理」
-- ---------------------------------------------------------------------
UPDATE bidb.ops_menu
   SET parent_code = 'system-log-folder', menu_level = 3,
       group_code = 'system-group', group_name = '系统管理', group_name_en = 'System Management',
       group_sort = 130, updated_time = NOW()
 WHERE menu_code IN ('/system/login-log', '/system/ocean-query-log', '/system/air-query-log');

UPDATE bidb.ops_menu SET sort_no = 1, updated_time = NOW() WHERE menu_code = '/system/login-log';
UPDATE bidb.ops_menu SET sort_no = 2, updated_time = NOW() WHERE menu_code = '/system/ocean-query-log';
UPDATE bidb.ops_menu SET sort_no = 3, updated_time = NOW() WHERE menu_code = '/system/air-query-log';

-- ---------------------------------------------------------------------
-- 4) 四个权限类菜单转入「权限管理」
-- ---------------------------------------------------------------------
UPDATE bidb.ops_menu
   SET parent_code = 'system-perm-folder', menu_level = 3,
       group_code = 'system-group', group_name = '系统管理', group_name_en = 'System Management',
       group_sort = 130, updated_time = NOW()
 WHERE menu_code IN ('/system/personnel', '/system/menu-config',
                     '/system/permission', '/system/data-permission');

UPDATE bidb.ops_menu SET sort_no = 1, updated_time = NOW() WHERE menu_code = '/system/personnel';
UPDATE bidb.ops_menu SET sort_no = 2, updated_time = NOW() WHERE menu_code = '/system/menu-config';
UPDATE bidb.ops_menu SET sort_no = 3, updated_time = NOW() WHERE menu_code = '/system/permission';
UPDATE bidb.ops_menu SET sort_no = 4, updated_time = NOW() WHERE menu_code = '/system/data-permission';

-- ---------------------------------------------------------------------
-- 5) 其余根菜单排序（在线人员、接口管理）；公告/飞驼日志保持 99/100
-- ---------------------------------------------------------------------
UPDATE bidb.ops_menu SET sort_no = 3, updated_time = NOW() WHERE menu_code = '/system/online-users';
UPDATE bidb.ops_menu SET sort_no = 4, updated_time = NOW() WHERE menu_code = '/system/api-manage';

-- ---------------------------------------------------------------------
-- 6) 两个文件夹授权给 ADMIN（幂等；ADMIN 本已全量，此处保证角色配置界面可见）
-- ---------------------------------------------------------------------
INSERT INTO bidb.ops_role_menu (role_code, menu_code, created_time)
SELECT 'ADMIN', 'system-log-folder', NOW() FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM bidb.ops_role_menu WHERE role_code='ADMIN' AND menu_code='system-log-folder');

INSERT INTO bidb.ops_role_menu (role_code, menu_code, created_time)
SELECT 'ADMIN', 'system-perm-folder', NOW() FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM bidb.ops_role_menu WHERE role_code='ADMIN' AND menu_code='system-perm-folder');

-- ---------------------------------------------------------------------
-- 验证：
-- SELECT menu_code, menu_name, path, sort_no, parent_code, menu_level, status
--   FROM bidb.ops_menu WHERE group_code='system-group' ORDER BY sort_no, parent_code, sort_no;
-- 预期结构：
--   日志管理(文件夹,2级) → 登录日志/海运查询日志/空运查询日志(3级)
--   权限管理(文件夹,2级) → 人员查询/菜单配置/权限配置/数据权限(3级)
--   在线人员、接口管理(2级根)
-- =====================================================================
