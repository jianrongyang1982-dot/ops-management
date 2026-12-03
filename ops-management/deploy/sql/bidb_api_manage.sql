-- ============================================================
-- 运营管理系统 - 接口管理建表脚本
-- 目标库：bidb
-- 执行方式：用 bidb 库的执行权限手工执行本脚本（可重复执行）
-- 说明：接口清单从 FastAPI /openapi.json 同步；支持启用/停用、备注维护。
-- ============================================================

CREATE TABLE IF NOT EXISTS bidb.ops_api (
  id            BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
  api_key       VARCHAR(200) NOT NULL                COMMENT '接口唯一键=METHOD path',
  api_name      VARCHAR(200) NOT NULL DEFAULT ''     COMMENT '接口名称/摘要',
  method        VARCHAR(10)  NOT NULL DEFAULT ''     COMMENT '请求方法',
  path          VARCHAR(300) NOT NULL                COMMENT '接口路径',
  module        VARCHAR(100) NOT NULL DEFAULT ''     COMMENT '所属模块(OpenAPI tag)',
  description   VARCHAR(500) NOT NULL DEFAULT ''     COMMENT '接口说明',
  status        TINYINT      NOT NULL DEFAULT 1      COMMENT '状态：1启用 0停用',
  remark        VARCHAR(500) NOT NULL DEFAULT ''     COMMENT '备注',
  created_time  DATETIME     NOT NULL                COMMENT '创建时间',
  updated_time  DATETIME     NOT NULL                COMMENT '更新时间',
  PRIMARY KEY (id),
  UNIQUE KEY uk_api_key (api_key),
  KEY idx_api_module (module),
  KEY idx_api_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='接口管理';

-- 初始化菜单：系统管理 -> 接口管理（幂等）
INSERT INTO bidb.ops_menu
  (menu_code, menu_name, menu_name_en, path, icon, group_code, group_name, group_name_en, group_sort, sort_no, status, created_time, updated_time)
SELECT * FROM (
  SELECT '/system/api-manage' AS mc, '接口管理' AS mn, 'API Management' AS mne,
         '/system/api-manage' AS p, 'Connection' AS ic, 'system-group' AS gc,
         '系统管理' AS gn, 'System' AS gne, 110 AS gs, 7 AS so
) t
WHERE NOT EXISTS (SELECT 1 FROM bidb.ops_menu m WHERE m.menu_code = t.mc);

INSERT INTO bidb.ops_role_menu (role_code, menu_code, created_time)
SELECT 'ADMIN', '/system/api-manage', NOW()
WHERE NOT EXISTS (
  SELECT 1 FROM bidb.ops_role_menu rm
  WHERE rm.role_code = 'ADMIN' AND rm.menu_code = '/system/api-manage'
);
