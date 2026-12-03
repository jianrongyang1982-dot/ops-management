-- ============================================================
-- 运营管理系统 - 菜单分组改名 / 订单管理归位
-- 目标库：bidb
-- 内容：
--   1. 「报表」   -> 「报表管理」  (report-group)
--   2. 「库存」   -> 「库存管理」  (inventory-group)
--   3. 确保「订单管理」(order-group) 分组存在，且「订货单查询」归属其中
--   4. 首页菜单 path 由 /home 同步为 /page（登录后地址栏固定值）
--
-- 说明：
--   - group_name / group_name_en 在 ops_menu 中是「每行冗余存储」，
--     因此按 group_code 批量 UPDATE 即可整组改名。
--   - 本脚本幂等，可重复执行。
-- 执行方式：用 bidb 库执行权限手工执行
-- ============================================================

-- 1) 报表 -> 报表管理
UPDATE bidb.ops_menu
   SET group_name    = '报表管理',
       group_name_en = 'Report Management',
       updated_time  = NOW()
 WHERE group_code = 'report-group';

-- 2) 库存 -> 库存管理
UPDATE bidb.ops_menu
   SET group_name    = '库存管理',
       group_name_en = 'Inventory Management',
       updated_time  = NOW()
 WHERE group_code = 'inventory-group';

-- 3) 订单管理分组：确保「订货单查询」存在且归属 order-group（排序 15，紧随主数据之后）
INSERT INTO bidb.ops_menu
  (menu_code, menu_name, menu_name_en, path, icon, group_code, group_name, group_name_en, group_sort, sort_no, status, created_time, updated_time)
SELECT * FROM (
  SELECT '/order/purchase-query' AS mc, '订货单查询' AS mn, 'Purchase Order Query' AS mne,
         '/order/purchase-query' AS p, 'Tickets' AS ic,
         'order-group' AS gc, '订单管理' AS gn, 'Order Management' AS gne,
         15 AS gs, 1 AS so
) t
WHERE NOT EXISTS (SELECT 1 FROM bidb.ops_menu m WHERE m.menu_code = t.mc);

-- 已存在则校正归属与名称（防止历史数据落在 report-group 下）
UPDATE bidb.ops_menu
   SET group_code    = 'order-group',
       group_name    = '订单管理',
       group_name_en = 'Order Management',
       group_sort    = 15,
       updated_time  = NOW()
 WHERE menu_code = '/order/purchase-query';

-- 超级管理员授权（幂等）
INSERT INTO bidb.ops_role_menu (role_code, menu_code, created_time)
SELECT 'ADMIN', m.menu_code, NOW()
FROM bidb.ops_menu m
WHERE m.group_code = 'order-group'
  AND NOT EXISTS (
    SELECT 1 FROM bidb.ops_role_menu rm
    WHERE rm.role_code = 'ADMIN' AND rm.menu_code = m.menu_code
  );

-- 4) 首页菜单 path 同步（menu_code 保持 /home 不动，避免破坏 role_menu / favorite 引用）
UPDATE bidb.ops_menu
   SET path = '/page', updated_time = NOW()
 WHERE group_code = 'home' AND path = '/home';

-- 验证：
-- SELECT group_sort, group_code, group_name, group_name_en, sort_no, menu_code, menu_name
--   FROM bidb.ops_menu ORDER BY group_sort, sort_no, id;
