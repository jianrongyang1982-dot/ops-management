-- =============================================================================
-- OTB 菜单整理（2026-12-17）
--  1) 将「品类Sale Mix」并入「基本设定」菜单组
--  2) 删除「MMS 2027 OTB 采买目标」菜单（对应前端页面 / 后端接口代码已随版本移除）
--  3) 将「品牌汇总」移入「目标制定」菜单组，并改名为「XB 品类销售目标」
--
-- 说明：
--  * 仅修改菜单表 bidb.ops_menu 及角色菜单关系 bidb.ops_role_menu，不动任何业务数据。
--  * menu_code 与 path 一致；移动/改名不改变 path，故角色授权关系自动跟随。
--  * 删除菜单时同步清除其角色授权，避免残留孤儿授权。
--  * 执行后请在前端 Ctrl+F5 刷新（菜单无缓存，重新登录亦可见）。
--  * 可重复执行（幂等）。
-- =============================================================================

START TRANSACTION;

-- 1. 品类Sale Mix → 基本设定（group_sort=20；排到该组末尾 sort_no=10）
UPDATE bidb.ops_menu
   SET group_code     = 'otb-basic-group',
       group_name     = '基本设定',
       group_name_en  = 'Basic Settings',
       group_sort     = 20,
       sort_no        = 10,
       updated_time   = NOW()
 WHERE path = '/otb/category';

-- 2. 删除 MMS 2027 OTB 采买目标 菜单及其角色授权
DELETE FROM bidb.ops_role_menu WHERE menu_code = '/otb/mms-target';
DELETE FROM bidb.ops_menu       WHERE path      = '/otb/mms-target';

-- 3. 品牌汇总 → 目标制定 + 改名「XB 品类销售目标」（group_sort=30；排到该组末尾 sort_no=5）
UPDATE bidb.ops_menu
   SET group_code    = 'otb-target-group',
       group_name    = '目标制定',
       group_name_en = 'Target Setting',
       group_sort    = 30,
       sort_no       = 5,
       menu_name     = 'XB 品类销售目标',
       menu_name_en  = 'XB Category Sales Target',
       updated_time  = NOW()
 WHERE path = '/otb/brand';

COMMIT;

-- =============================== 执行后校验 ===============================
-- 基本信息：品类Sale Mix 应在 otb-basic-group；品牌汇总 应改名并进入 otb-target-group；mms-target 应已不存在
SELECT id, menu_name, path, group_code, group_name, sort_no
  FROM bidb.ops_menu
 WHERE path IN ('/otb/category', '/otb/brand', '/otb/mms-target')
 ORDER BY group_code, sort_no;

-- 「基本设定」「目标制定」「商品补货」三组当前菜单（确认顺序与归属）
SELECT id, menu_name, path, group_code, group_name, sort_no
  FROM bidb.ops_menu
 WHERE group_code IN ('otb-basic-group', 'otb-target-group', 'otb-group')
 ORDER BY group_sort, sort_no;
