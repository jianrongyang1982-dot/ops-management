-- ============================================================
-- 供应链控制塔 - 主数据菜单重命名脚本：门店资料 → 机构资料
-- 目标库：bidb
-- 说明：
--   1. 仅修改菜单显示名称（中文 / 英文），路由与菜单编码保持不变：
--        menu_code / path = '/master/shop'
--      前端路由文件 frontend/src/router/index.js 与组件
--        frontend/src/views/master/MasterShop.vue 均无需改动。
--   2. bidb_master_data.sql 中的初始化 INSERT 已同步改为新名称，
--      但旧库已有该菜单记录（INSERT ... WHERE NOT EXISTS 不会覆盖），
--      因此需要用本脚本对存量库做一次 UPDATE。
--   3. 幂等，可重复执行。
-- 执行方式：用 bidb 库执行权限手工执行本脚本。
-- ============================================================

UPDATE bidb.ops_menu
SET menu_name    = '机构资料',
    menu_name_en = 'Organization Master',
    updated_time = NOW()
WHERE menu_code = '/master/shop';

-- 验证：
-- SELECT menu_code, menu_name, menu_name_en, path
-- FROM bidb.ops_menu WHERE menu_code = '/master/shop';
