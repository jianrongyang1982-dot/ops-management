-- ============================================================
-- 运营管理系统 - 请求日志（记录所有 API 请求，含 GET）建表脚本
-- 目标库：bidb
-- 执行方式：用 bidb 库的执行权限手工执行本脚本（可重复执行）
-- 说明：与既有 ops_operation_log（仅写操作审计）并存，本表记录全部请求。
-- ============================================================

CREATE TABLE IF NOT EXISTS bidb.ops_request_log (
  id            BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
  operator      VARCHAR(64)  NOT NULL DEFAULT ''     COMMENT '操作人账号',
  operator_name VARCHAR(128) NOT NULL DEFAULT ''     COMMENT '操作人姓名',
  module        VARCHAR(64)  NOT NULL DEFAULT ''     COMMENT '请求模块',
  path          VARCHAR(500) NOT NULL DEFAULT ''     COMMENT '请求路径(不含query)',
  method        VARCHAR(10)  NOT NULL DEFAULT ''     COMMENT '请求方法',
  query_string  VARCHAR(1000) NOT NULL DEFAULT ''    COMMENT '查询串(脱敏)',
  ip            VARCHAR(64)  NOT NULL DEFAULT ''     COMMENT '请求IP',
  user_agent    VARCHAR(300) NOT NULL DEFAULT ''     COMMENT '浏览器UA',
  status_code   INT          NOT NULL DEFAULT 0      COMMENT 'HTTP状态码',
  success       TINYINT      NOT NULL DEFAULT 0      COMMENT '是否成功：1成功 0失败',
  duration_ms   INT          NOT NULL DEFAULT 0      COMMENT '处理耗时(ms)',
  description   VARCHAR(500) NOT NULL DEFAULT ''     COMMENT '描述(模块+方法)',
  error_msg     VARCHAR(500) NOT NULL DEFAULT ''     COMMENT '错误信息',
  created_time  DATETIME     NOT NULL                COMMENT '请求时间',
  PRIMARY KEY (id),
  KEY idx_req_ip (ip),
  KEY idx_req_created (created_time),
  KEY idx_req_module (module)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='请求日志(所有API请求)';

-- ------------------------------------------------------------
-- 初始化菜单：系统管理 -> 日志管理（幂等）
-- ------------------------------------------------------------
INSERT INTO bidb.ops_menu
  (menu_code, menu_name, menu_name_en, path, icon, group_code, group_name, group_name_en, group_sort, sort_no, status, created_time, updated_time)
SELECT * FROM (
  SELECT '/system/log-manage' AS mc, '日志管理' AS mn, 'Log Management' AS mne,
         '/system/log-manage' AS p, 'Document' AS ic, 'system-group' AS gc,
         '系统管理' AS gn, 'System' AS gne, 110 AS gs, 5 AS so
) t
WHERE NOT EXISTS (SELECT 1 FROM bidb.ops_menu m WHERE m.menu_code = t.mc);

-- 超级管理员授权新菜单（幂等）
INSERT INTO bidb.ops_role_menu (role_code, menu_code, created_time)
SELECT 'ADMIN', '/system/log-manage', NOW()
WHERE NOT EXISTS (
  SELECT 1 FROM bidb.ops_role_menu rm
  WHERE rm.role_code = 'ADMIN' AND rm.menu_code = '/system/log-manage'
);
