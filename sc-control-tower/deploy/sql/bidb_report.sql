-- ============================================================
-- 供应链控制塔 - 报表模块菜单初始化脚本
-- 目标库：bidb
-- 报表清单（用户编号 1-5、7-13，编号 6 跳过）：
--   1 库存查询 / 2 在途库存查询 / 3 库存三级账查询 / 4 呆滞库存查询
--   5 品类库存查询 / 7 订货通知单查询 / 8 集装箱验收查询 / 9 出货通知单查询
--   10 配送单查询 / 11 返配通知单查询 / 12 返配通知单跟踪 / 13 商品跟踪查询
-- 说明：报表查询 SQL 由用户提供后填入后端 report_service.py 的 SQL_MAP
-- 执行方式：用 bidb 库执行权限手工执行本脚本（幂等，可重复执行）
-- ============================================================

INSERT INTO bidb.ops_menu
  (menu_code, menu_name, menu_name_en, path, icon, group_code, group_name, group_name_en, group_sort, sort_no, status, created_time, updated_time)
SELECT * FROM (
  SELECT '/report/inventory' AS mc, '库存查询' AS mn, 'Inventory Query' AS mne, '/report/inventory' AS p, 'Box' AS ic, 'report-group' AS gc, '报表' AS gn, 'Reports' AS gne, 60 AS gs, 1 AS so
  UNION ALL SELECT '/report/in-transit', '在途库存查询', 'In-transit Inventory', '/report/in-transit', 'Truck', 'report-group', '报表', 'Reports', 60, 2
  UNION ALL SELECT '/report/inventory-ledger', '库存三级账查询', 'Inventory Ledger', '/report/inventory-ledger', 'Tickets', 'report-group', '报表', 'Reports', 60, 3
  UNION ALL SELECT '/report/slow-moving', '呆滞库存查询', 'Slow-moving Inventory', '/report/slow-moving', 'Timer', 'report-group', '报表', 'Reports', 60, 4
  UNION ALL SELECT '/report/category-inventory', '品类库存查询', 'Category Inventory', '/report/category-inventory', 'Grid', 'report-group', '报表', 'Reports', 60, 5
  UNION ALL SELECT '/report/purchase-order', '订货通知单查询', 'Purchase Order Query', '/report/purchase-order', 'ShoppingCart', 'report-group', '报表', 'Reports', 60, 6
  UNION ALL SELECT '/report/container-acceptance', '集装箱验收查询', 'Container Acceptance', '/report/container-acceptance', 'Box', 'report-group', '报表', 'Reports', 60, 7
  UNION ALL SELECT '/report/shipping-notice', '出货通知单查询', 'Shipping Notice', '/report/shipping-notice', 'Van', 'report-group', '报表', 'Reports', 60, 8
  UNION ALL SELECT '/report/delivery-note', '配送单查询', 'Delivery Note', '/report/delivery-note', 'Truck', 'report-group', '报表', 'Reports', 60, 9
  UNION ALL SELECT '/report/return-notice', '返配通知单查询', 'Return Notice', '/report/return-notice', 'RefreshLeft', 'report-group', '报表', 'Reports', 60, 10
  UNION ALL SELECT '/report/return-tracking', '返配通知单跟踪', 'Return Tracking', '/report/return-tracking', 'Guide', 'report-group', '报表', 'Reports', 60, 11
  UNION ALL SELECT '/report/product-tracking', '商品跟踪查询', 'Product Tracking', '/report/product-tracking', 'Search', 'report-group', '报表', 'Reports', 60, 12
) t
WHERE NOT EXISTS (SELECT 1 FROM bidb.ops_menu m WHERE m.menu_code = t.mc);

-- 超级管理员授权报表菜单（幂等）
INSERT INTO bidb.ops_role_menu (role_code, menu_code, created_time)
SELECT 'ADMIN', m.menu_code, NOW()
FROM bidb.ops_menu m
WHERE m.group_code = 'report-group'
  AND NOT EXISTS (
    SELECT 1 FROM bidb.ops_role_menu rm
    WHERE rm.role_code = 'ADMIN' AND rm.menu_code = m.menu_code
  );

-- 验证：
-- SELECT group_code, menu_code, menu_name, sort_no FROM bidb.ops_menu WHERE group_code='report-group' ORDER BY sort_no;
