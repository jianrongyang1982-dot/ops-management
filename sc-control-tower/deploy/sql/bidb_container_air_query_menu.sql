-- ============================================================
-- 新增「空运查询」菜单（只读查询页，位于「集装箱」分组下）
-- 目标库：bidb
--
-- 说明：
--   1. 本脚本仅向 bidb.ops_menu 增加 1 条菜单，并向现有角色授权；
--   2. 不建表、不改表、不修改任何业务数据表；
--   3. 采用 WHERE NOT EXISTS 写法，可重复执行（幂等）。
--   4. 「空运查询」页面为实时查询飞驼空运轨迹（输入航司运单号 AWB），
--      内部走「空运订阅 + 查询」两步式接口，只查询、不落库。
-- 执行方式：用 bidb 库的执行权限手工执行本脚本（由 DBA/用户执行）。
-- ============================================================

-- 1) 菜单（挂在 container-group 集装箱分组下，排在同组末尾）
INSERT INTO bidb.ops_menu
  (menu_code, menu_name, menu_name_en, path, icon, group_code, group_name, group_name_en, group_sort, sort_no, status, created_time, updated_time)
SELECT '/container/air-query', '空运查询', 'Air Freight Query', '/container/air-query', 'Promotion',
       'container-group', '集装箱', 'Containers', 30, 3, 1, NOW(), NOW()
FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM bidb.ops_menu WHERE menu_code = '/container/air-query');

-- 2) 授权给现有全部角色
--    超级管理员（is_admin=1）本就拥有全部菜单；这里对所有角色统一写入，重复执行不会重复插入。
INSERT INTO bidb.ops_role_menu (role_code, menu_code, created_time)
SELECT r.role_code, '/container/air-query', NOW()
FROM bidb.ops_role r
WHERE NOT EXISTS (
  SELECT 1 FROM bidb.ops_role_menu rm
  WHERE rm.role_code = r.role_code AND rm.menu_code = '/container/air-query'
);
