-- ============================================================
-- 岗位查询菜单（系统管理 → 岗位查询）
-- 目标库：bidb（脚本内已带库名，可整段执行，可重复执行）
--
-- 说明：
--   1. 系统管理组新增菜单「岗位查询」/system/positions（仅 ADMIN 可见）
--   2. ADMIN 角色授权该菜单
--   3. 页面只读 ucsdb.ent_post（统一过滤 dbsplitcode='1'），不可新增/删除/修改
--
-- 执行方式：由 DBA/运维使用 bidb 库权限手工执行（幂等）
-- ============================================================

-- ------------------------------------------------------------
-- 1) 菜单：系统管理 → 岗位查询
-- ------------------------------------------------------------
INSERT INTO bidb.ops_menu
  (menu_code, menu_name, menu_name_en, path, icon, group_code, group_name,
   group_name_en, group_sort, sort_no, status, created_time, updated_time)
SELECT '/system/positions', '岗位查询', 'Position Query',
       '/system/positions', 'Grid', 'system-group', '系统管理', 'System',
       110, 13, 1, NOW(), NOW()
FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM bidb.ops_menu WHERE menu_code = '/system/positions');

UPDATE bidb.ops_menu
SET menu_name = '岗位查询',
    menu_name_en = 'Position Query',
    group_code = 'system-group',
    group_name = '系统管理',
    group_name_en = 'System',
    group_sort = 110,
    sort_no = 13,
    status = 1,
    updated_time = NOW()
WHERE menu_code = '/system/positions';

-- ------------------------------------------------------------
-- 2) ADMIN 角色授权
-- ------------------------------------------------------------
INSERT INTO bidb.ops_role_menu (role_code, menu_code, created_time)
SELECT 'ADMIN', '/system/positions', NOW() FROM DUAL
WHERE NOT EXISTS (
  SELECT 1 FROM bidb.ops_role_menu
  WHERE role_code = 'ADMIN' AND menu_code = '/system/positions'
);

-- ------------------------------------------------------------
-- 验证
-- ------------------------------------------------------------
-- SELECT group_sort, sort_no, menu_code, menu_name, icon, status FROM bidb.ops_menu
--  WHERE group_code='system-group' ORDER BY sort_no, id;
