-- =====================================================================
-- 角色「按钮 / 功能」权限表（2026-12-17）
-- 现有 ops_role_menu 只控制「菜单可见/不可见」；本表在其上增加「动作级」权限，
-- 例如某角色能看「商品发货」菜单，但只能「查询」不能「导出/新增/删除」。
-- 动作编码：view(查看) query(查询) export(导出) create(新增) edit(编辑) delete(删除) import(导入)
-- 说明：仅角色级配置；ADMIN(is_admin=1) 与「未分配角色」用户默认拥有全部动作。
-- 执行：由用户手工执行本脚本。
-- =====================================================================
CREATE TABLE IF NOT EXISTS bidb.ops_role_menu_action (
  id BIGINT NOT NULL AUTO_INCREMENT COMMENT '主键',
  role_code  VARCHAR(50)  NOT NULL COMMENT '角色编码',
  menu_code  VARCHAR(100) NOT NULL COMMENT '菜单编码',
  action_code VARCHAR(30) NOT NULL COMMENT '动作编码: view/query/export/create/edit/delete/import',
  created_time DATETIME DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_role_menu_action (role_code, menu_code, action_code),
  KEY idx_rma_role (role_code),
  KEY idx_rma_menu (menu_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='角色按钮(功能)权限：角色-菜单-动作';

-- ---------------------------------------------------------------------
-- 可选：上线引导（默认禁止策略下，非管理员角色必须配置动作后才可用）
-- 默认策略为「未配置=全部禁止」。若担心上线后老用户立刻失去所有按钮，
-- 可先为所有「非管理员角色」在其已授权菜单上批量授予全部动作，之后再逐项收紧。
-- 下面的语句默认注释，确认需要时再取消注释执行：
-- ---------------------------------------------------------------------
-- INSERT IGNORE INTO bidb.ops_role_menu_action (role_code, menu_code, action_code, created_time)
-- SELECT rm.role_code, rm.menu_code, a.action_code, NOW()
--   FROM bidb.ops_role_menu rm
--   JOIN bidb.ops_role r ON r.role_code = rm.role_code AND r.is_admin = 0
--   CROSS JOIN (SELECT 'view' action_code UNION ALL SELECT 'query' UNION ALL SELECT 'export'
--               UNION ALL SELECT 'create' UNION ALL SELECT 'edit' UNION ALL SELECT 'delete' UNION ALL SELECT 'import') a;
