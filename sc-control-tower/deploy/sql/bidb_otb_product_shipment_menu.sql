-- ============================================================
-- 商品补货 · 新增菜单「商品发货」(/otb/product-shipment)
-- 目标库：bidb（脚本内已带库名，可整段执行、可重复执行 / 幂等）
--
-- 说明：
--   在「商品补货」(otb-group) 组内新增菜单「商品发货」，
--   并给 ADMIN 角色授权。group_sort 复制同组既有值，sort_no 取同组最大值+1。
--   依赖：先执行 deploy/sql/bidb_otb_product_shipment.sql 建业务表。
-- ============================================================

-- 1) 菜单
INSERT INTO bidb.ops_menu
  (menu_code, menu_name, menu_name_en, path, icon, group_code, group_name,
   group_name_en, group_sort, sort_no, status, created_time, updated_time)
SELECT '/otb/product-shipment', '商品发货', 'Product Shipment',
       '/otb/product-shipment', 'Van', 'otb-group', '商品补货', 'OTB & Replenishment',
       (SELECT gs FROM (SELECT group_sort AS gs FROM bidb.ops_menu WHERE group_code = 'otb-group' LIMIT 1) x),
       (SELECT sn FROM (SELECT COALESCE(MAX(sort_no), 0) + 1 AS sn FROM bidb.ops_menu WHERE group_code = 'otb-group') y),
       1, NOW(), NOW()
FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM bidb.ops_menu WHERE menu_code = '/otb/product-shipment');

-- 2) 重复执行时同步名称 / 分组 / 状态
UPDATE bidb.ops_menu
SET menu_name = '商品发货',
    menu_name_en = 'Product Shipment',
    path = '/otb/product-shipment',
    icon = 'Van',
    group_code = 'otb-group',
    group_name = '商品补货',
    group_name_en = 'OTB & Replenishment',
    status = 1,
    updated_time = NOW()
WHERE menu_code = '/otb/product-shipment';

-- 3) ADMIN 角色授权
INSERT INTO bidb.ops_role_menu (role_code, menu_code, created_time)
SELECT 'ADMIN', '/otb/product-shipment', NOW() FROM DUAL
WHERE NOT EXISTS (
  SELECT 1 FROM bidb.ops_role_menu
  WHERE role_code = 'ADMIN' AND menu_code = '/otb/product-shipment'
);

-- 4) 验证
-- SELECT group_sort, sort_no, menu_code, menu_name, icon, status
--   FROM bidb.ops_menu WHERE group_code = 'otb-group' ORDER BY sort_no, id;
