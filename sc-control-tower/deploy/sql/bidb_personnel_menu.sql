-- ============================================================
-- 人员查询菜单（系统管理 → 人员查询）
-- 目标库：bidb（脚本内已带库名，可整段执行，可重复执行）
--
-- 说明：
--   1. 系统管理组新增菜单「人员查询」/system/personnel（仅 ADMIN 可见）
--   2. ADMIN 角色授权该菜单
--   3. 页面本身只读 ERP 账号（ucsdb.account），"重置密码"写 ucsdb.account.pwd/salt
--
-- 执行方式：由 DBA/运维使用 bidb 库权限手工执行（幂等）
-- ============================================================

-- ------------------------------------------------------------
-- 1) 菜单：系统管理 → 人员查询
-- ------------------------------------------------------------
INSERT INTO bidb.ops_menu
  (menu_code, menu_name, menu_name_en, path, icon, group_code, group_name,
   group_name_en, group_sort, sort_no, status, created_time, updated_time)
SELECT '/system/personnel', '人员查询', 'Personnel Query',
       '/system/personnel', 'User', 'system-group', '系统管理', 'System',
       110, 12, 1, NOW(), NOW()
FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM bidb.ops_menu WHERE menu_code = '/system/personnel');

-- 已存在时只纠正分组/名称/排序，避免重复执行后位置漂移
UPDATE bidb.ops_menu
SET menu_name = '人员查询',
    menu_name_en = 'Personnel Query',
    group_code = 'system-group',
    group_name = '系统管理',
    group_name_en = 'System',
    group_sort = 110,
    sort_no = 12,
    status = 1,
    updated_time = NOW()
WHERE menu_code = '/system/personnel';

-- ------------------------------------------------------------
-- 2) ADMIN 角色授权
-- ------------------------------------------------------------
INSERT INTO bidb.ops_role_menu (role_code, menu_code, created_time)
SELECT 'ADMIN', '/system/personnel', NOW() FROM DUAL
WHERE NOT EXISTS (
  SELECT 1 FROM bidb.ops_role_menu
  WHERE role_code = 'ADMIN' AND menu_code = '/system/personnel'
);

-- ------------------------------------------------------------
-- 验证
-- ------------------------------------------------------------
-- SELECT group_sort, sort_no, menu_code, menu_name, icon, status FROM bidb.ops_menu
--  WHERE group_code='system-group' ORDER BY sort_no, id;
-- SELECT * FROM bidb.ops_role_menu WHERE menu_code='/system/personnel';
