-- ============================================================
-- MMS 2027 OTB 采买目标 · 菜单初始化脚本
-- 目标库：bidb
-- 说明：
--   1. 复用既有「OTB 与商品补货」分组 otb-group（group_sort=60）。
--   2. 新增二级菜单「MMS 2027 OTB 采买目标」，path 与前端 VIEW_MAP 完全一致。
--   3. 授权 ADMIN 角色；幂等，可重复执行。
-- ============================================================

INSERT INTO bidb.ops_menu
  (menu_code, menu_name, menu_name_en, path, icon, group_code, group_name,
   group_name_en, group_sort, sort_no, status, created_time, updated_time)
SELECT
  '/otb/mms-target',
  'MMS 2027 OTB 采买目标',
  'MMS 2027 OTB Target',
  '/otb/mms-target',
  'TrendCharts',
  'otb-group',
  'OTB与商品补货',
  'OTB & Replenishment',
  60,
  9,
  1,
  NOW(),
  NOW()
WHERE NOT EXISTS (
  SELECT 1 FROM bidb.ops_menu m WHERE m.menu_code = '/otb/mms-target'
);

INSERT INTO bidb.ops_role_menu (role_code, menu_code, created_time)
SELECT 'ADMIN', '/otb/mms-target', NOW()
WHERE NOT EXISTS (
  SELECT 1 FROM bidb.ops_role_menu rm
  WHERE rm.role_code = 'ADMIN' AND rm.menu_code = '/otb/mms-target'
);

-- 验证：
-- SELECT menu_code, menu_name, path, group_code, sort_no FROM bidb.ops_menu WHERE menu_code='/otb/mms-target';
