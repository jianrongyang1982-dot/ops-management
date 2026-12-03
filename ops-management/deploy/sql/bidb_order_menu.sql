-- ============================================================
-- 运营管理系统 - 订单管理模块菜单初始化脚本
-- 目标库：bidb
-- 说明：
--   1. 新增一级菜单分组「订单管理」（order-group），排序 15（紧随主数据之后）。
--   2. 新增二级菜单「订货单查询」。
--   3. 本模块为只读查询，数据源为 ipcmdb 采购/验收/箱单/凭证相关表。
-- 执行方式：用 bidb 库执行权限手工执行本脚本（幂等，可重复执行）
-- ============================================================

INSERT INTO bidb.ops_menu
  (menu_code, menu_name, menu_name_en, path, icon, group_code, group_name, group_name_en, group_sort, sort_no, status, created_time, updated_time)
SELECT * FROM (
  SELECT '/order/purchase-query' AS mc, '订货单查询' AS mn, 'Purchase Order Query' AS mne,
         '/order/purchase-query' AS p, 'Tickets' AS ic,
         'order-group' AS gc, '订单管理' AS gn, 'Order Management' AS gne,
         15 AS gs, 1 AS so
) t
WHERE NOT EXISTS (SELECT 1 FROM bidb.ops_menu m WHERE m.menu_code = t.mc);

-- 超级管理员授权订单管理菜单（幂等）
INSERT INTO bidb.ops_role_menu (role_code, menu_code, created_time)
SELECT 'ADMIN', m.menu_code, NOW()
FROM bidb.ops_menu m
WHERE m.group_code = 'order-group'
  AND NOT EXISTS (
    SELECT 1 FROM bidb.ops_role_menu rm
    WHERE rm.role_code = 'ADMIN' AND rm.menu_code = m.menu_code
  );

-- 验证：
-- SELECT group_code, menu_code, menu_name, group_sort, sort_no FROM bidb.ops_menu WHERE group_code='order-group';
