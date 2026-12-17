-- ============================================================================
-- 1) 「在线人员」转入「日志管理」文件夹下（system-log-folder）
-- 2) 删除「接口管理」菜单（/system/api-manage）
-- ----------------------------------------------------------------------------
-- 只读核查（2026-12-17 15:15）：
--   * system-log-folder（id=161, 日志管理）已存在，现有子项：登录日志(1)、海运查询日志(2)、空运查询日志(3)
--   * /system/online-users（id=19, 在线人员）：parent_code='' menu_level=2 sort_no=3 → 改为挂在日志管理下，sort 4
--   * /system/api-manage（id=22, 接口管理）：仅 ADMIN 持有；无收藏记录
--
-- 执行方式：由用户手动执行。执行前建议备份 ops_menu / ops_role_menu / ops_user_favorite。
-- ============================================================================

-- 1) 在线人员 转入「日志管理」文件夹
UPDATE bidb.ops_menu
   SET parent_code = 'system-log-folder',
       menu_level  = 3,
       sort_no     = 4,
       updated_time = NOW()
 WHERE menu_code = '/system/online-users'
   AND group_code = 'system-group';

-- 2) 删除接口管理：角色授权 / 收藏 / 菜单本体
DELETE FROM bidb.ops_role_menu
 WHERE menu_code = '/system/api-manage';

DELETE FROM bidb.ops_user_favorite
 WHERE menu_code = '/system/api-manage';

DELETE FROM bidb.ops_menu
 WHERE menu_code = '/system/api-manage'
   AND group_code = 'system-group';
