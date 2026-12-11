-- ============================================================
-- MMS 2027 OTB 编制系统 · 菜单与分组
-- 目标库：bidb
-- 分组：
--   otb-basic-group   基本设定   group_sort=1（10 项）
--   otb-target-group  目标制定   group_sort=2（4 项）
--   otb-split-group   目标分解   group_sort=3（3 项）
--   三段置于侧边栏最前（1/2/3），既有分组从 10 开始，互不冲突
-- 幂等，可重复执行。path 必须与前端 VIEW_MAP key 完全一致。
--
-- 【2026-12-11 变更】「品类人员」菜单已迁出本模块：
--   改为 系统管理 → 数据权限管理（/system/data-permission），按人员配置品类与品牌，
--   授权全局生效。菜单与数据表由 deploy/sql/bidb_data_permission.sql 创建。
--   本脚本不再维护 /otb/otb_category_owner（旧菜单由上述脚本置为停用）。
-- ============================================================

-- 1) 补齐本模块新增的 12 个菜单（新环境首次执行）
INSERT INTO bidb.ops_menu
  (menu_code, menu_name, menu_name_en, path, icon, group_code, group_name,
   group_name_en, group_sort, sort_no, status, created_time, updated_time)
SELECT t.mc, t.mn, t.mne, t.p, t.ic, t.gc, t.gn, t.gne, t.gs, t.so, 1, NOW(), NOW()
FROM (
  -- 基本设定（BU定义 / BU-品牌关系 / 品牌-品类关系 / 月度销售曲线 为既有菜单，见第 2 段）
  SELECT '/otb/otb_business_fiscal_year' AS mc, '业务财年' AS mn, 'Business Fiscal Year' AS mne,
         '/otb/otb_business_fiscal_year' AS p, 'Calendar' AS ic,
         'otb-basic-group' AS gc, '基本设定' AS gn, 'Basic Settings' AS gne, 1 AS gs, 2 AS so
  UNION ALL SELECT '/otb/otb_shop', 'OTB门店', 'OTB Shop', '/otb/otb_shop', 'Shop',
         'otb-basic-group', '基本设定', 'Basic Settings', 1, 6
  UNION ALL SELECT '/otb/otb_currencyExchangeRate', '币种转换', 'Currency Exchange Rate', '/otb/otb_currencyExchangeRate', 'Money',
         'otb-basic-group', '基本设定', 'Basic Settings', 1, 7
  UNION ALL SELECT '/otb/otb_country_tax', '国家税率', 'Country Tax Rate', '/otb/otb_country_tax', 'Tickets',
         'otb-basic-group', '基本设定', 'Basic Settings', 1, 8
  UNION ALL SELECT '/otb/otb_merchandise_plan', '商品企划', 'Merchandise Plan', '/otb/otb_merchandise_plan', 'Goods',
         'otb-basic-group', '基本设定', 'Basic Settings', 1, 9
  -- 目标制定（门店销售查询紧随门店销售目标）
  UNION ALL SELECT '/otb/otb_shop_target', '门店销售目标', 'Shop Sales Target', '/otb/otb_shop_target', 'OfficeBuilding',
         'otb-target-group', '目标制定', 'Target Setting', 2, 1
  UNION ALL SELECT '/otb/otb_shop_sales_query', '门店销售查询', 'Shop Sales Query', '/otb/otb_shop_sales_query', 'DataAnalysis',
         'otb-target-group', '目标制定', 'Target Setting', 2, 2
  UNION ALL SELECT '/otb/otb_sales_target', '销售目标制定', 'Sales Target', '/otb/otb_sales_target', 'TrendCharts',
         'otb-target-group', '目标制定', 'Target Setting', 2, 3
  UNION ALL SELECT '/otb/otb_sales_target_query', '销售目标查询', 'Sales Target Query', '/otb/otb_sales_target_query', 'Search',
         'otb-target-group', '目标制定', 'Target Setting', 2, 4
  -- 目标分解
  UNION ALL SELECT '/otb/otb_sales_target_split', '销售分解', 'Sales Split', '/otb/otb_sales_target_split', 'PieChart',
         'otb-split-group', '目标分解', 'Target Split', 3, 1
  UNION ALL SELECT '/otb/otb_purchase_target_split', '采购分解', 'Purchase Split', '/otb/otb_purchase_target_split', 'ShoppingCart',
         'otb-split-group', '目标分解', 'Target Split', 3, 2
  UNION ALL SELECT '/otb/otb_category_plan', '品类分解', 'Category Split', '/otb/otb_category_plan', 'Grid',
         'otb-split-group', '目标分解', 'Target Split', 3, 3
) t
WHERE NOT EXISTS (SELECT 1 FROM bidb.ops_menu m WHERE m.menu_code = t.mc);

-- 2) 统一归位：分组、排序、中英文名称（含原「OTB设定」组并入的 4 个既有菜单）
UPDATE bidb.ops_menu m
JOIN (
  -- 基本设定 1–11（BU定义在前、业务财年次之）
  SELECT '/bu/definition' AS mc, 'BU定义' AS mn, 'BU Definition' AS mne,
         'otb-basic-group' AS gc, '基本设定' AS gn, 'Basic Settings' AS gne, 1 AS gs, 1 AS so
  UNION ALL SELECT '/otb/otb_business_fiscal_year', '业务财年', 'Business Fiscal Year',
         'otb-basic-group', '基本设定', 'Basic Settings', 1, 2
  UNION ALL SELECT '/bu/brand', 'BU-品牌关系', 'BU-Brand Relation', 'otb-basic-group', '基本设定', 'Basic Settings', 1, 3
  UNION ALL SELECT '/otb/brand-category', '品牌-品类关系', 'Brand-Category Relation', 'otb-basic-group', '基本设定', 'Basic Settings', 1, 4
  UNION ALL SELECT '/otb/otb_shop', 'OTB门店', 'OTB Shop', 'otb-basic-group', '基本设定', 'Basic Settings', 1, 6
  UNION ALL SELECT '/otb/otb_currencyExchangeRate', '币种转换', 'Currency Exchange Rate', 'otb-basic-group', '基本设定', 'Basic Settings', 1, 7
  UNION ALL SELECT '/otb/otb_country_tax', '国家税率', 'Country Tax Rate', 'otb-basic-group', '基本设定', 'Basic Settings', 1, 8
  UNION ALL SELECT '/otb/otb_merchandise_plan', '商品企划', 'Merchandise Plan', 'otb-basic-group', '基本设定', 'Basic Settings', 1, 9
  UNION ALL SELECT '/otb/sales-curve', '月度销售曲线', 'Monthly Sales Curve', 'otb-basic-group', '基本设定', 'Basic Settings', 1, 10
  -- 目标制定 1–4（门店销售查询紧随门店销售目标）
  UNION ALL SELECT '/otb/otb_shop_target', '门店销售目标', 'Shop Sales Target', 'otb-target-group', '目标制定', 'Target Setting', 2, 1
  UNION ALL SELECT '/otb/otb_shop_sales_query', '门店销售查询', 'Shop Sales Query', 'otb-target-group', '目标制定', 'Target Setting', 2, 2
  UNION ALL SELECT '/otb/otb_sales_target', '销售目标制定', 'Sales Target', 'otb-target-group', '目标制定', 'Target Setting', 2, 3
  UNION ALL SELECT '/otb/otb_sales_target_query', '销售目标查询', 'Sales Target Query', 'otb-target-group', '目标制定', 'Target Setting', 2, 4
  -- 目标分解 1–3
  UNION ALL SELECT '/otb/otb_sales_target_split', '销售分解', 'Sales Split', 'otb-split-group', '目标分解', 'Target Split', 3, 1
  UNION ALL SELECT '/otb/otb_purchase_target_split', '采购分解', 'Purchase Split', 'otb-split-group', '目标分解', 'Target Split', 3, 2
  UNION ALL SELECT '/otb/otb_category_plan', '品类分解', 'Category Split', 'otb-split-group', '目标分解', 'Target Split', 3, 3
) t ON t.mc = m.menu_code
SET m.menu_name = t.mn,
    m.menu_name_en = t.mne,
    m.group_code = t.gc,
    m.group_name = t.gn,
    m.group_name_en = t.gne,
    m.group_sort = t.gs,
    m.sort_no = t.so,
    m.status = 1,
    m.updated_time = NOW();

-- 3) 授权 ADMIN
INSERT INTO bidb.ops_role_menu (role_code, menu_code, created_time)
SELECT 'ADMIN', t.mc, NOW()
FROM (
  SELECT '/otb/otb_business_fiscal_year' AS mc
  UNION ALL SELECT '/otb/otb_shop' UNION ALL SELECT '/otb/otb_currencyExchangeRate'
  UNION ALL SELECT '/otb/otb_country_tax'
  UNION ALL SELECT '/otb/otb_merchandise_plan' UNION ALL SELECT '/otb/otb_shop_target'
  UNION ALL SELECT '/otb/otb_sales_target' UNION ALL SELECT '/otb/otb_sales_target_query'
  UNION ALL SELECT '/otb/otb_shop_sales_query'
  UNION ALL SELECT '/otb/otb_sales_target_split'
  UNION ALL SELECT '/otb/otb_purchase_target_split' UNION ALL SELECT '/otb/otb_category_plan'
) t
WHERE NOT EXISTS (
  SELECT 1 FROM bidb.ops_role_menu rm WHERE rm.role_code='ADMIN' AND rm.menu_code=t.mc
);

-- 验证：
-- SELECT group_sort, group_name, sort_no, menu_name, menu_code FROM bidb.ops_menu
--  WHERE group_code IN ('otb-basic-group','otb-target-group','otb-split-group')
--  ORDER BY group_sort, sort_no;
