-- ============================================================
-- 附件管理菜单（系统管理 → 附件管理）
-- 目标库：bidb（脚本内已带库名，可整段执行，可重复执行）
--
-- 说明：
--   1. 系统管理组新增菜单「附件管理」/system/attachments（仅 ADMIN 可见）
--   2. ADMIN 角色授权该菜单
--   3. 页面基于 MinIO 对象存储（xc-attach 私有 / xc-public 公共）上传、预签名下载、删除
--
-- 执行方式：由 DBA/运维使用 bidb 库权限手工执行（幂等）
-- ============================================================

-- ------------------------------------------------------------
-- 1) 菜单：系统管理 → 附件管理
-- ------------------------------------------------------------
INSERT INTO bidb.ops_menu
  (menu_code, menu_name, menu_name_en, path, icon, group_code, group_name,
   group_name_en, group_sort, sort_no, status, created_time, updated_time)
SELECT '/system/attachments', '附件管理', 'Attachments',
       '/system/attachments', 'Folder', 'system-group', '系统管理', 'System',
       110, 14, 1, NOW(), NOW()
FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM bidb.ops_menu WHERE menu_code = '/system/attachments');

UPDATE bidb.ops_menu
SET menu_name = '附件管理',
    menu_name_en = 'Attachments',
    group_code = 'system-group',
    group_name = '系统管理',
    group_name_en = 'System',
    group_sort = 110,
    sort_no = 14,
    status = 1,
    updated_time = NOW()
WHERE menu_code = '/system/attachments';

-- ------------------------------------------------------------
-- 2) ADMIN 角色授权
-- ------------------------------------------------------------
INSERT INTO bidb.ops_role_menu (role_code, menu_code, created_time)
SELECT 'ADMIN', '/system/attachments', NOW() FROM DUAL
WHERE NOT EXISTS (
  SELECT 1 FROM bidb.ops_role_menu
  WHERE role_code = 'ADMIN' AND menu_code = '/system/attachments'
);

-- ------------------------------------------------------------
-- 验证
-- ------------------------------------------------------------
-- SELECT group_sort, sort_no, menu_code, menu_name, icon, status FROM bidb.ops_menu
--  WHERE group_code='system-group' ORDER BY sort_no, id;
