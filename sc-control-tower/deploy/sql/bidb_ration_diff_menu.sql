-- ============================================================
-- 供应链控制塔 - 配送差异单查询（特殊） 菜单初始化脚本
-- 目标库：bidb
-- 说明：
--   1. 在「订单管理」组（order-group）下新增二级菜单「配送差异单查询（特殊）」。
--   2. 排序 sort_no = 3（紧随「配送检查」）。
--   3. 菜单编码 = 前端路由 path：/order/ration-diff
--   4. 功能：查询入库数量为 0 的配送差异（临时用），并可将 ipcmdb.rationdiff.locname
--      打上「已处理」标记（可撤销）。
-- 执行方式：用 bidb 库执行权限手工执行（幂等，可重复执行）
-- ============================================================

INSERT INTO bidb.ops_menu
  (menu_code, menu_name, menu_name_en, path, icon, group_code, group_name, group_name_en, group_sort, sort_no, status, created_time, updated_time)
SELECT t.mc, t.mn, t.mne, t.p, t.ic, t.gc, t.gn, t.gne, t.gs, t.so, 1, NOW(), NOW()
FROM (
  SELECT '/order/ration-diff' AS mc, '配送差异单查询（特殊）' AS mn, 'Ration Diff Query' AS mne,
         '/order/ration-diff' AS p, 'Document' AS ic,
         'order-group' AS gc, '订单管理' AS gn, 'Order Management' AS gne,
         20 AS gs, 3 AS so
) t
WHERE NOT EXISTS (SELECT 1 FROM bidb.ops_menu m WHERE m.menu_code = t.mc);

-- 超级管理员授权（幂等）
INSERT INTO bidb.ops_role_menu (role_code, menu_code, created_time)
SELECT 'ADMIN', m.menu_code, NOW()
FROM bidb.ops_menu m
WHERE m.menu_code = '/order/ration-diff'
  AND NOT EXISTS (
    SELECT 1 FROM bidb.ops_role_menu rm
    WHERE rm.role_code = 'ADMIN' AND rm.menu_code = m.menu_code
  );

-- 验证：
-- SELECT menu_code, menu_name, group_code, group_sort, sort_no FROM bidb.ops_menu WHERE group_code='order-group' ORDER BY sort_no;
