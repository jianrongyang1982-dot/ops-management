-- ============================================================
-- MMS 2027 OTB 编制系统 · 新增「OTB参数维护」菜单
-- 目标库：bidb
-- 分组：otb-basic-group 基本设定，sort_no=11（排现有 10 项之后）
-- 幂等，可重复执行。path 必须与前端 VIEW_MAP key 完全一致。
-- ============================================================

-- 1) 新增菜单（新环境首次执行）
INSERT INTO bidb.ops_menu
  (menu_code, menu_name, menu_name_en, path, icon, group_code, group_name,
   group_name_en, group_sort, sort_no, status, created_time, updated_time)
SELECT '/otb/otb_param_setting', 'OTB参数维护', 'OTB Parameter Setting',
       '/otb/otb_param_setting', 'Setting', 'otb-basic-group', '基本设定', 'Basic Settings',
       1, 11, 1, NOW(), NOW()
FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM bidb.ops_menu m WHERE m.menu_code = '/otb/otb_param_setting');

-- 2) 归位（已存在则统一名称/分组/排序）
UPDATE bidb.ops_menu
SET menu_name = 'OTB参数维护',
    menu_name_en = 'OTB Parameter Setting',
    path = '/otb/otb_param_setting',
    icon = 'Setting',
    group_code = 'otb-basic-group',
    group_name = '基本设定',
    group_name_en = 'Basic Settings',
    group_sort = 1,
    sort_no = 11,
    status = 1,
    updated_time = NOW()
WHERE menu_code = '/otb/otb_param_setting';

-- 3) 授权 ADMIN
INSERT INTO bidb.ops_role_menu (role_code, menu_code, created_time)
SELECT 'ADMIN', '/otb/otb_param_setting', NOW()
FROM DUAL
WHERE NOT EXISTS (
  SELECT 1 FROM bidb.ops_role_menu rm
  WHERE rm.role_code = 'ADMIN' AND rm.menu_code = '/otb/otb_param_setting'
);

-- 验证：
-- SELECT group_sort, group_name, sort_no, menu_name, menu_code FROM bidb.ops_menu
--  WHERE group_code = 'otb-basic-group' ORDER BY sort_no;
