-- =====================================================================
-- 删除「附件管理」与「修改密码」菜单（2026-12-17）
-- 说明：
--   1) 附件管理（/system/attachments）：不再使用，删除菜单及授权。
--   2) 修改密码（/system/change-password）：不再作为左侧菜单，仅保留在
--      右上角头像下拉菜单中入口（页面与路由代码保留，不删）。
-- 目标库：bidb。可重复执行（幂等）。
-- 执行：由用户手工执行本脚本；AI 不落库。
-- =====================================================================

-- 1) 先删角色授权，避免外键/悬挂授权
DELETE FROM bidb.ops_role_menu
 WHERE menu_code IN ('/system/attachments', '/system/change-password');

-- 2) 删除菜单本身
DELETE FROM bidb.ops_menu
 WHERE menu_code IN ('/system/attachments', '/system/change-password');

-- 3) 校验（执行后可自行 SELECT 确认已无这两条）
-- SELECT id, menu_code, menu_name, path, sort_no, status
--   FROM bidb.ops_menu WHERE group_code='system-group' ORDER BY sort_no, id;
