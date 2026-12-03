-- ============================================================
-- 运营管理系统 - 主数据模块菜单初始化脚本
-- 目标库：bidb
-- 说明：
--   1. 本模块全部为只读查询，数据源直读现有主数据表：
--        机构资料 mdmbasedb.shop（左国家/地区树 + 右机构）
--        类别资料 mdmbasedb.category（左类别树 + 右表格）
--        品牌资料 mdmbasedb.brand（表格 + 明细）
--        商品资料 mdmgoodsdb.goods / mdmgoodsdb.barcode（列表 + 条码明细）
--        存货地资料 mdmbasedb.place（仅配送中心机构 SHOPTYPE='22'）
--   2. 后端仅提供 GET 查询接口（/api/master-data/*），无任何写操作。
--   3. 不创建/修改任何业务表，本脚本仅插入菜单与授权。
-- 执行方式：用 bidb 库执行权限手工执行本脚本（幂等，可重复执行）
-- ============================================================

INSERT INTO bidb.ops_menu
  (menu_code, menu_name, menu_name_en, path, icon, group_code, group_name, group_name_en, group_sort, sort_no, status, created_time, updated_time)
SELECT * FROM (
  SELECT '/master/shop' AS mc, '机构资料' AS mn, 'Organization Master' AS mne, '/master/shop' AS p, 'Location' AS ic, 'master-group' AS gc, '主数据' AS gn, 'Master Data' AS gne, 10 AS gs, 1 AS so
  UNION ALL SELECT '/master/category', '类别资料', 'Category Master', '/master/category', 'Folder', 'master-group', '主数据', 'Master Data', 10, 2
  UNION ALL SELECT '/master/brand', '品牌资料', 'Brand Master', '/master/brand', 'PriceTag', 'master-group', '主数据', 'Master Data', 10, 3
  UNION ALL SELECT '/master/goods', '商品资料', 'Goods Master', '/master/goods', 'Goods', 'master-group', '主数据', 'Master Data', 10, 4
  UNION ALL SELECT '/master/place', '存货地资料', 'Storage Location Master', '/master/place', 'Location', 'master-group', '主数据', 'Master Data', 10, 5
) t
WHERE NOT EXISTS (SELECT 1 FROM bidb.ops_menu m WHERE m.menu_code = t.mc);

-- 超级管理员授权主数据菜单（幂等）
INSERT INTO bidb.ops_role_menu (role_code, menu_code, created_time)
SELECT 'ADMIN', m.menu_code, NOW()
FROM bidb.ops_menu m
WHERE m.group_code = 'master-group'
  AND NOT EXISTS (
    SELECT 1 FROM bidb.ops_role_menu rm
    WHERE rm.role_code = 'ADMIN' AND rm.menu_code = m.menu_code
  );

-- 验证：
-- SELECT group_code, menu_code, menu_name, sort_no FROM bidb.ops_menu WHERE group_code='master-group' ORDER BY sort_no;
