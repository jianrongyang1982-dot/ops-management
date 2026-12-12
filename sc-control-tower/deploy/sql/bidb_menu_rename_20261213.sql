-- ============================================================
-- 供应链控制塔 - 菜单改名（幂等，可由用户手工执行）
-- 目标库：bidb
--
-- 变更内容：
--   1) /system/permission       菜单「菜单权限配置」→「权限配置」
--   2) /system/data-permission  菜单「数据权限管理」→「数据权限」
--   3) /container/air-list      菜单「空运跟踪」→「空运单跟踪」
--
-- 说明：仅更新 bidb.ops_menu 的名称字段，不改路径(path/menu_code)、不改授权。
--       菜单名称对前端即时生效（/menu/my-menus 无缓存），无需重启服务。
-- ============================================================

UPDATE bidb.ops_menu
SET menu_name = '权限配置',
    menu_name_en = 'Permission Config',
    updated_time = NOW()
WHERE menu_code = '/system/permission';

UPDATE bidb.ops_menu
SET menu_name = '数据权限',
    menu_name_en = 'Data Permission',
    updated_time = NOW()
WHERE menu_code = '/system/data-permission';

UPDATE bidb.ops_menu
SET menu_name = '空运单跟踪',
    menu_name_en = 'Air Waybill Tracking',
    updated_time = NOW()
WHERE menu_code = '/container/air-list';

-- 校验
SELECT menu_code, menu_name, menu_name_en FROM bidb.ops_menu
WHERE menu_code IN ('/system/permission', '/system/data-permission', '/container/air-list');
