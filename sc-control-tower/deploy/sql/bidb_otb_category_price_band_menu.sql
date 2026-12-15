-- ============================================================
-- MMS 2027 OTB · 基本设定组新增菜单「类别价格带设定」
-- 目标库：bidb（脚本内已带库名，可整段执行，可重复执行 / 幂等）
--
-- 说明：
--   在「基本设定」(otb-basic-group) 组内新增菜单
--   「类别价格带设定」/system 路径 /otb/otb_category_price_band，
--   并给 ADMIN 角色授权。group_sort 复制同组既有值，sort_no 取同组最大值+1（排在组末尾）。
-- ============================================================

-- 1) 菜单
INSERT INTO bidb.ops_menu
  (menu_code, menu_name, menu_name_en, path, icon, group_code, group_name,
   group_name_en, group_sort, sort_no, status, created_time, updated_time)
SELECT '/otb/otb_category_price_band', '类别价格带设定', 'Category Price Band',
       '/otb/otb_category_price_band', 'PriceTag', 'otb-basic-group', '基本设定', 'Basic Settings',
       (SELECT gs FROM (SELECT group_sort AS gs FROM bidb.ops_menu WHERE group_code = 'otb-basic-group' LIMIT 1) x),
       (SELECT sn FROM (SELECT COALESCE(MAX(sort_no), 0) + 1 AS sn FROM bidb.ops_menu WHERE group_code = 'otb-basic-group') y),
       1, NOW(), NOW()
FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM bidb.ops_menu WHERE menu_code = '/otb/otb_category_price_band');

-- 2) 重复执行时同步名称 / 分组 / 状态
UPDATE bidb.ops_menu
SET menu_name = '类别价格带设定',
    menu_name_en = 'Category Price Band',
    group_code = 'otb-basic-group',
    group_name = '基本设定',
    group_name_en = 'Basic Settings',
    path = '/otb/otb_category_price_band',
    icon = 'PriceTag',
    status = 1,
    updated_time = NOW()
WHERE menu_code = '/otb/otb_category_price_band';

-- 3) ADMIN 角色授权
INSERT INTO bidb.ops_role_menu (role_code, menu_code, created_time)
SELECT 'ADMIN', '/otb/otb_category_price_band', NOW() FROM DUAL
WHERE NOT EXISTS (
  SELECT 1 FROM bidb.ops_role_menu
  WHERE role_code = 'ADMIN' AND menu_code = '/otb/otb_category_price_band'
);

-- 4) 验证
-- SELECT group_sort, sort_no, menu_code, menu_name, icon, status
--   FROM bidb.ops_menu WHERE group_code = 'otb-basic-group' ORDER BY sort_no, id;
