-- ============================================================
-- 供应链控制塔 - 存货地主数据菜单增量脚本
-- 目标库：bidb
-- 说明：存量环境手工执行后，主数据菜单出现「存货地资料」。
--       幂等，可重复执行。
-- ============================================================

INSERT INTO bidb.ops_menu
  (menu_code, menu_name, menu_name_en, path, icon, group_code, group_name, group_name_en, group_sort, sort_no, status, created_time, updated_time)
SELECT '/master/place', '存货地资料', 'Storage Location Master', '/master/place', 'Location',
       'master-group', '主数据', 'Master Data', 10, 5, 1, NOW(), NOW()
WHERE NOT EXISTS (SELECT 1 FROM bidb.ops_menu m WHERE m.menu_code = '/master/place');

INSERT INTO bidb.ops_role_menu (role_code, menu_code, created_time)
SELECT 'ADMIN', '/master/place', NOW()
WHERE NOT EXISTS (
  SELECT 1 FROM bidb.ops_role_menu rm
  WHERE rm.role_code = 'ADMIN' AND rm.menu_code = '/master/place'
);

-- 验证：
-- SELECT menu_code, menu_name, sort_no FROM bidb.ops_menu WHERE menu_code = '/master/place';
