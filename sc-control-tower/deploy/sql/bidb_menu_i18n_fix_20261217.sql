-- =====================================================================
-- 菜单中英文名称规范化（2026-12-17）
-- 目的：依据当前「中文菜单名称」，修正与中文语义不符 / 中英混排 / 英文重名 的
--       menu_name / menu_name_en / group_name / group_name_en。
-- 说明：
--   * 仅改「显示名」，不动 menu_code / path / group_code，角色授权（按 menu_code）不受影响；
--   * 用 path 定位（注意：nmg-basic / nmg-apply / nmg-warehouse / nmg-dashboard / /home
--     的 menu_code 与 path 不同，这里统一按 path 命中，避免歧义）；
--   * 分组名在 ops_menu 中逐行冗余，按 group_code 批量更新整组。
-- 执行：由用户手工执行本脚本（DDL/DML 一律由用户执行）。
-- =====================================================================
START TRANSACTION;

-- ---- 1. 单个菜单名（menu_code = path 的行，按 path 命中）----

-- 品类Sale Mix（中英混排）→ 品类销售组合 / Category Sales Mix
UPDATE bidb.ops_menu
   SET menu_name = '品类销售组合', menu_name_en = 'Category Sales Mix', updated_time = NOW()
 WHERE path = '/otb/category';

-- 品类人员：人员 → Personnel（owner=负责人，语义不准）
UPDATE bidb.ops_menu
   SET menu_name_en = 'Category Personnel', updated_time = NOW()
 WHERE path = '/otb/otb_category_owner';

-- 价格带设定：补“设定(Setting)”，去掉多余的 Category
UPDATE bidb.ops_menu
   SET menu_name_en = 'Price Band Setting', updated_time = NOW()
 WHERE path = '/otb/otb_category_price_band';

-- 季度价格带：英文误为 Quarterly Category Setup（价格带=Price Band）
UPDATE bidb.ops_menu
   SET menu_name_en = 'Quarterly Price Band', updated_time = NOW()
 WHERE path = '/otb/otb_merchandise_plan';

-- 参数维护：Setting → Maintenance，去掉多余的 OTB
UPDATE bidb.ops_menu
   SET menu_name_en = 'Parameter Maintenance', updated_time = NOW()
 WHERE path = '/otb/otb_param_setting';

-- 销售目标制定：补“制定(Setting)”
UPDATE bidb.ops_menu
   SET menu_name_en = 'Sales Target Setting', updated_time = NOW()
 WHERE path = '/otb/otb_sales_target';

-- 商品订货补货：补“订货(Ordering)”
UPDATE bidb.ops_menu
   SET menu_name_en = 'Item Ordering & Replenishment', updated_time = NOW()
 WHERE path = '/otb/replenishment';

-- 配送差异单查询（特殊）：Ration（口粮）→ Delivery Difference
UPDATE bidb.ops_menu
   SET menu_name_en = 'Delivery Difference Query (Special)', updated_time = NOW()
 WHERE path = '/order/ration-diff';

-- 空运单查询：Air Freight → Air Waybill（与“空运单跟踪/Air Waybill Tracking”一致）
UPDATE bidb.ops_menu
   SET menu_name_en = 'Air Waybill Query', updated_time = NOW()
 WHERE path = '/container/air-query';

-- 订货通知单查询：与“订货单查询”英文重名 → 区分订货通知单(Purchase Order Notice)
UPDATE bidb.ops_menu
   SET menu_name_en = 'Purchase Order Notice Query', updated_time = NOW()
 WHERE path = '/report/purchase-order';

-- 管理看板：Dashboard → Management Dashboard（补“管理”）
UPDATE bidb.ops_menu
   SET menu_name_en = 'Management Dashboard', updated_time = NOW()
 WHERE path = '/nmg/dashboard';

-- 空运查询日志：Air Query Log → Air Freight Query Log
UPDATE bidb.ops_menu
   SET menu_name_en = 'Air Freight Query Log', updated_time = NOW()
 WHERE path = '/system/air-query-log';

-- ---- 2. 分组名（按 group_code 批量）----

-- 商品补货：中文“商品补货”，英文 Replenishment，阿语 إعادة التوريد（三语一致）
UPDATE bidb.ops_menu
   SET group_name = '商品补货', group_name_en = 'Replenishment', updated_time = NOW()
 WHERE group_code = 'otb-group';

-- 系统管理：英文 System → System Management
UPDATE bidb.ops_menu
   SET group_name_en = 'System Management', updated_time = NOW()
 WHERE group_code = 'system-group';

COMMIT;

-- ---- 3. 校验（执行后核对结果）----
SELECT path, menu_name, menu_name_en
  FROM bidb.ops_menu
 WHERE path IN ('/otb/category','/otb/otb_category_owner','/otb/otb_category_price_band',
                '/otb/otb_merchandise_plan','/otb/otb_param_setting','/otb/otb_sales_target',
                '/otb/replenishment','/order/ration-diff','/container/air-query',
                '/report/purchase-order','/nmg/dashboard','/system/air-query-log')
 ORDER BY path;

SELECT DISTINCT group_code, group_name, group_name_en
  FROM bidb.ops_menu
 WHERE group_code IN ('otb-group','system-group');
