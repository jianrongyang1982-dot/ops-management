-- ============================================================
-- 运营管理系统 - 库存模块菜单迁移脚本
-- 目标库：bidb
-- 说明：
--   1. 新增一级菜单分组「库存」（inventory-group），排序 55（位于绩效 50 与报表 60 之间）。
--   2. 将原「报表」分组下的 5 个库存类菜单整体迁移到「库存」分组：
--        库存查询 / 在途库存查询 / 库存三级账查询 / 呆滞库存查询 / 品类库存查询
--   3. 菜单路径由 /report/xxx 改为 /inventory/xxx。
--      注意：前端 ReportQuery 用「路径第二段」推断报表编码，
--            因此 /inventory/inventory 的第二段 inventory 正好等于报表 code（库存查询）。
--   4. 权限表 ops_role_menu 中引用旧 menu_code 的授权同步改写，避免迁移后用户看不到菜单。
--      旧路径 /report/xxx 在前端路由中保留 redirect，收藏夹与历史链接不会失效。
-- 执行方式：用 bidb 库执行权限手工执行本脚本（幂等，可重复执行）
-- ============================================================

-- ------------------------------------------------------------------
-- 1) 新增「库存」分组下的 5 个菜单项
-- ------------------------------------------------------------------
INSERT INTO bidb.ops_menu
  (menu_code, menu_name, menu_name_en, path, icon, group_code, group_name, group_name_en, group_sort, sort_no, status, created_time, updated_time)
SELECT * FROM (
  SELECT '/inventory/inventory' AS mc, '库存查询' AS mn, 'Inventory Query' AS mne,
         '/inventory/inventory' AS p, 'Box' AS ic,
         'inventory-group' AS gc, '库存' AS gn, 'Inventory' AS gne,
         55 AS gs, 1 AS so, 1 AS st, NOW() AS ct, NOW() AS ut
  UNION ALL
  SELECT '/inventory/in-transit', '在途库存查询', 'In-Transit Inventory',
         '/inventory/in-transit', 'Van',
         'inventory-group', '库存', 'Inventory', 55, 2, 1, NOW(), NOW()
  UNION ALL
  SELECT '/inventory/inventory-ledger', '库存三级账查询', 'Inventory Ledger',
         '/inventory/inventory-ledger', 'Tickets',
         'inventory-group', '库存', 'Inventory', 55, 3, 1, NOW(), NOW()
  UNION ALL
  SELECT '/inventory/slow-moving', '呆滞库存查询', 'Slow-moving Inventory',
         '/inventory/slow-moving', 'Timer',
         'inventory-group', '库存', 'Inventory', 55, 4, 1, NOW(), NOW()
  UNION ALL
  SELECT '/inventory/category-inventory', '品类库存查询', 'Category Inventory',
         '/inventory/category-inventory', 'Grid',
         'inventory-group', '库存', 'Inventory', 55, 5, 1, NOW(), NOW()
) t
WHERE NOT EXISTS (SELECT 1 FROM bidb.ops_menu m WHERE m.menu_code = t.mc);

-- ------------------------------------------------------------------
-- 2) 迁移权限：把旧 /report/xxx 的授权改写到新 /inventory/xxx
--    （若新授权已存在则删除旧记录，避免主键/唯一冲突与重复）
-- ------------------------------------------------------------------
DELETE rm FROM bidb.ops_role_menu rm
JOIN bidb.ops_role_menu nr
  ON nr.role_code = rm.role_code
 AND nr.menu_code = REPLACE(rm.menu_code, '/report/', '/inventory/')
WHERE rm.menu_code IN (
  '/report/inventory',
  '/report/in-transit',
  '/report/inventory-ledger',
  '/report/slow-moving',
  '/report/category-inventory'
);

UPDATE bidb.ops_role_menu
SET menu_code = REPLACE(menu_code, '/report/', '/inventory/')
WHERE menu_code IN (
  '/report/inventory',
  '/report/in-transit',
  '/report/inventory-ledger',
  '/report/slow-moving',
  '/report/category-inventory'
);

-- ------------------------------------------------------------------
-- 3) 删除「报表」分组下的旧库存菜单项
-- ------------------------------------------------------------------
DELETE FROM bidb.ops_menu
WHERE menu_code IN (
  '/report/inventory',
  '/report/in-transit',
  '/report/inventory-ledger',
  '/report/slow-moving',
  '/report/category-inventory'
);

-- ------------------------------------------------------------------
-- 4) 「报表」分组其余菜单排序前移，保持连续（1..7）
-- ------------------------------------------------------------------
UPDATE bidb.ops_menu SET sort_no = 1 WHERE menu_code = '/report/purchase-order';
UPDATE bidb.ops_menu SET sort_no = 2 WHERE menu_code = '/report/container-acceptance';
UPDATE bidb.ops_menu SET sort_no = 3 WHERE menu_code = '/report/shipping-notice';
UPDATE bidb.ops_menu SET sort_no = 4 WHERE menu_code = '/report/delivery-note';
UPDATE bidb.ops_menu SET sort_no = 5 WHERE menu_code = '/report/return-notice';
UPDATE bidb.ops_menu SET sort_no = 6 WHERE menu_code = '/report/return-tracking';
UPDATE bidb.ops_menu SET sort_no = 7 WHERE menu_code = '/report/product-tracking';

-- ------------------------------------------------------------------
-- 5) 超级管理员授权库存菜单（幂等，保证 ADMIN 一定能看到）
-- ------------------------------------------------------------------
INSERT INTO bidb.ops_role_menu (role_code, menu_code, created_time)
SELECT 'ADMIN', m.menu_code, NOW()
FROM bidb.ops_menu m
WHERE m.group_code = 'inventory-group'
  AND NOT EXISTS (
    SELECT 1 FROM bidb.ops_role_menu rm
    WHERE rm.role_code = 'ADMIN' AND rm.menu_code = m.menu_code
  );

-- 验证：
-- SELECT group_code, menu_code, menu_name, group_sort, sort_no FROM bidb.ops_menu
--  WHERE group_code IN ('inventory-group','report-group') ORDER BY group_sort, sort_no;
-- SELECT role_code, menu_code FROM bidb.ops_role_menu WHERE menu_code LIKE '/inventory/%';
