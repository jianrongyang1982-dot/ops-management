-- ============================================================
-- 供应链控制塔 · OTB 菜单重组：新增「商品企划」菜单组（终态版）
-- 目标库：bidb（表 bidb.ops_menu，脚本内已带库名，可整段执行，可重复执行 / 幂等）
-- 日期：2026-12-16   v2（在 v1 基础上前移「季度类别设定」并重排本组）
-- ------------------------------------------------------------
-- 终态：
--   使用菜单组「商品企划」(group_code = otb-merchandise-group)，组内 4 项按序：
--     1 季度类别设定  /otb/otb_merchandise_plan   （由原「商品企划」改名而来）
--     2 品牌季节设定  /otb/otb_brand_season
--     3 价格带设定    /otb/otb_category_price_band
--     4 参数维护      /otb/otb_param_setting
--   「基本设定」(otb-basic-group) 保留其余 9 项，序号 1~9 连续。
--
-- 说明：
--   - 菜单组不是独立表行，组由 ops_menu 各行冗余的 group_code/group_name 派生；
--     「新增组」= 把这些行改到同一新 group_code 并统一 group_name。
--   - group_sort=25：落在「基本设定(20)」与「目标制定(30)」之间；同组必须取相同 group_sort。
--   - 菜单号(menu_code) 与 path 均不变 → 角色授权(ops_role_menu)、个人收藏全部保留。
--   - 全部为绝对赋值 UPDATE / 幂等 INSERT，可重复执行（无论 v1 是否已执行）。
--
-- 执行方式：用对 bidb 库有写权限的账号手工执行本脚本。
--
-- 【回滚参考】最初原值（2026-12-16，v1 执行前）：
--   id=63  /otb/otb_merchandise_plan   商品企划 / Merchandise Plan      group=otb-basic-group group_sort=20 sort_no=13
--   id=76  /otb/otb_param_setting      参数维护 / OTB Parameter Setting  group=otb-basic-group group_sort=20 sort_no=11
--   id=141 /otb/otb_category_price_band 价格带设定 / Category Price Band  group=otb-basic-group group_sort=20 sort_no=12
--   id=142 /otb/otb_brand_season       品牌季节设定 / Brand Season        group=otb-basic-group group_sort=1  sort_no=11
-- ============================================================

-- ------------------------------------------------------------
-- 一、季度类别设定：改名 + 迁入「商品企划」组，组内第 1
--     原菜单「商品企划」(/otb/otb_merchandise_plan) → 「季度类别设定」
-- ------------------------------------------------------------
UPDATE bidb.ops_menu
SET menu_name    = '季度类别设定',
    menu_name_en = 'Quarterly Category Setup',
    group_code    = 'otb-merchandise-group',
    group_name    = '商品企划',
    group_name_en = 'Merchandise Planning',
    group_sort    = 25,
    sort_no       = 1,
    updated_time  = NOW()
WHERE menu_code = '/otb/otb_merchandise_plan';

-- ------------------------------------------------------------
-- 二、其余三个设置菜单进「商品企划」组，组内第 2/3/4
-- ------------------------------------------------------------
UPDATE bidb.ops_menu
SET group_code    = 'otb-merchandise-group',
    group_name    = '商品企划',
    group_name_en = 'Merchandise Planning',
    group_sort    = 25,
    sort_no       = 2,
    updated_time  = NOW()
WHERE menu_code = '/otb/otb_brand_season';

UPDATE bidb.ops_menu
SET group_code    = 'otb-merchandise-group',
    group_name    = '商品企划',
    group_name_en = 'Merchandise Planning',
    group_sort    = 25,
    sort_no       = 3,
    updated_time  = NOW()
WHERE menu_code = '/otb/otb_category_price_band';

UPDATE bidb.ops_menu
SET group_code    = 'otb-merchandise-group',
    group_name    = '商品企划',
    group_name_en = 'Merchandise Planning',
    group_sort    = 25,
    sort_no       = 4,
    updated_time  = NOW()
WHERE menu_code = '/otb/otb_param_setting';

-- ------------------------------------------------------------
-- 三、基本设定组剩余 9 项序号重整为 1~9（季度类别设定迁出后无断档）
-- ------------------------------------------------------------
UPDATE bidb.ops_menu SET sort_no = 1, updated_time = NOW() WHERE menu_code = '/bu/definition';
UPDATE bidb.ops_menu SET sort_no = 2, updated_time = NOW() WHERE menu_code = '/otb/otb_business_fiscal_year';
UPDATE bidb.ops_menu SET sort_no = 3, updated_time = NOW() WHERE menu_code = '/bu/brand';
UPDATE bidb.ops_menu SET sort_no = 4, updated_time = NOW() WHERE menu_code = '/otb/brand-category';
UPDATE bidb.ops_menu SET sort_no = 5, updated_time = NOW() WHERE menu_code = '/otb/otb_category_owner';
UPDATE bidb.ops_menu SET sort_no = 6, updated_time = NOW() WHERE menu_code = '/otb/otb_shop';
UPDATE bidb.ops_menu SET sort_no = 7, updated_time = NOW() WHERE menu_code = '/otb/otb_currencyExchangeRate';
UPDATE bidb.ops_menu SET sort_no = 8, updated_time = NOW() WHERE menu_code = '/otb/otb_country_tax';
UPDATE bidb.ops_menu SET sort_no = 9, updated_time = NOW() WHERE menu_code = '/otb/sales-curve';

-- ------------------------------------------------------------
-- 四、兜底：确保 ADMIN 角色可见组内 4 个菜单（幂等；正常情况下授权已在）
-- ------------------------------------------------------------
INSERT INTO bidb.ops_role_menu (role_code, menu_code, created_time)
SELECT 'ADMIN', '/otb/otb_merchandise_plan', NOW() FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM bidb.ops_role_menu WHERE role_code='ADMIN' AND menu_code='/otb/otb_merchandise_plan');

INSERT INTO bidb.ops_role_menu (role_code, menu_code, created_time)
SELECT 'ADMIN', '/otb/otb_brand_season', NOW() FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM bidb.ops_role_menu WHERE role_code='ADMIN' AND menu_code='/otb/otb_brand_season');

INSERT INTO bidb.ops_role_menu (role_code, menu_code, created_time)
SELECT 'ADMIN', '/otb/otb_category_price_band', NOW() FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM bidb.ops_role_menu WHERE role_code='ADMIN' AND menu_code='/otb/otb_category_price_band');

INSERT INTO bidb.ops_role_menu (role_code, menu_code, created_time)
SELECT 'ADMIN', '/otb/otb_param_setting', NOW() FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM bidb.ops_role_menu WHERE role_code='ADMIN' AND menu_code='/otb/otb_param_setting');

-- ------------------------------------------------------------
-- 五、执行后核对（可选）
-- ------------------------------------------------------------
-- SELECT group_sort, group_code, group_name, sort_no, menu_code, menu_name, menu_name_en
--   FROM bidb.ops_menu
--  WHERE group_code IN ('otb-merchandise-group','otb-basic-group')
--  ORDER BY group_sort, sort_no, id;
