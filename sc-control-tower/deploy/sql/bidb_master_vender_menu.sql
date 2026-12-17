-- ============================================================
-- 供应链控制塔 - 供应商资料查询菜单增量脚本
-- 目标库：bidb
-- 说明：存量环境手工执行后，主数据菜单出现「供应商资料查询」。
--       只读查询页，不建表、不改表、不修改任何业务数据。
--       幂等（WHERE NOT EXISTS），可重复执行。
-- 执行方式：由 DBA/用户手工执行（助手不执行任何写库语句）。
-- ============================================================

-- 1) 菜单（挂在 master-group 主数据分组下，排在存货地之后）
INSERT INTO bidb.ops_menu
  (menu_code, menu_name, menu_name_en, path, icon, group_code, group_name, group_name_en, group_sort, sort_no, status, created_time, updated_time)
SELECT '/master/vender', '供应商资料查询', 'Vendor Master Query', '/master/vender', 'User',
       'master-group', '主数据', 'Master Data', 10, 6, 1, NOW(), NOW()
FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM bidb.ops_menu WHERE menu_code = '/master/vender');

-- 2) 授权给现有全部角色
INSERT INTO bidb.ops_role_menu (role_code, menu_code, created_time)
SELECT r.role_code, '/master/vender', NOW()
FROM bidb.ops_role r
WHERE NOT EXISTS (
  SELECT 1 FROM bidb.ops_role_menu rm
  WHERE rm.role_code = r.role_code AND rm.menu_code = '/master/vender'
);

-- 验证：
-- SELECT menu_code, menu_name, sort_no FROM bidb.ops_menu WHERE menu_code = '/master/vender';
-- SELECT role_code FROM bidb.ops_role_menu WHERE menu_code = '/master/vender';
