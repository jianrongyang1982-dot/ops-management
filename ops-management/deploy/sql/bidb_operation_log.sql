-- ============================================================
-- 操作日志审计表（全局写操作自动记录）
-- 库：bidb    执行人：手工执行（幂等，可重复运行）
-- ============================================================

CREATE TABLE IF NOT EXISTS bidb.ops_operation_log (
  id            BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
  operator      VARCHAR(64)  NOT NULL DEFAULT ''     COMMENT '操作人账号',
  operator_name VARCHAR(128) NOT NULL DEFAULT ''     COMMENT '操作人姓名',
  module        VARCHAR(64)  NOT NULL DEFAULT ''     COMMENT '操作模块（按URL归类）',
  action        VARCHAR(16)  NOT NULL DEFAULT ''     COMMENT '操作类型：POST/PUT/DELETE',
  method        VARCHAR(10)  NOT NULL DEFAULT ''     COMMENT 'HTTP方法',
  url           VARCHAR(500) NOT NULL DEFAULT ''     COMMENT '请求地址（含query）',
  params        TEXT                                 COMMENT '请求参数JSON（已脱敏）',
  ip            VARCHAR(64)  NOT NULL DEFAULT ''     COMMENT '客户端IP',
  user_agent    VARCHAR(300) NOT NULL DEFAULT ''     COMMENT '浏览器标识',
  status_code   INT          NOT NULL DEFAULT 0      COMMENT '响应状态码',
  success       TINYINT(1)   NOT NULL DEFAULT 0      COMMENT '是否成功：1成功 0失败',
  error_msg     VARCHAR(500) NOT NULL DEFAULT ''     COMMENT '错误信息（失败时）',
  duration_ms   INT          NOT NULL DEFAULT 0      COMMENT '耗时毫秒',
  created_time  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '操作时间',
  PRIMARY KEY (id),
  KEY idx_oplog_operator (operator),
  KEY idx_oplog_module (module),
  KEY idx_oplog_created (created_time),
  KEY idx_oplog_success (success)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='操作日志审计';

-- 菜单：系统管理 → 操作日志审计
INSERT INTO bidb.ops_menu
  (menu_code, menu_name, menu_name_en, path, icon, group_code, group_name, group_name_en, group_sort, sort_no, status, created_time, updated_time)
SELECT * FROM (
  SELECT '/system/operation-log' AS mc, '操作日志审计' AS mn, 'Operation Audit Log' AS mne,
         '/system/operation-log' AS p, 'Document' AS ic, 'system-group' AS gc,
         '系统管理' AS gn, 'System' AS gne, 110 AS gs, 5 AS so
) t
WHERE NOT EXISTS (SELECT 1 FROM bidb.ops_menu m WHERE m.menu_code = t.mc);

-- 超级管理员自动授权新菜单
INSERT INTO bidb.ops_role_menu (role_code, menu_code, created_time)
SELECT 'ADMIN', m.menu_code, NOW() FROM bidb.ops_menu m
WHERE m.menu_code = '/system/operation-log'
  AND NOT EXISTS (
    SELECT 1 FROM bidb.ops_role_menu rm
    WHERE rm.role_code = 'ADMIN' AND rm.menu_code = m.menu_code
  );

-- 验证：SELECT COUNT(*) FROM bidb.ops_operation_log;
