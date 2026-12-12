-- ============================================================
-- 空运跟踪：业务表 + 空运查询日志表
-- 目标库：bidb（DBA / 用户手工执行，幂等，可重复执行）
--
-- 说明：
--   1. transit_air_shipments：空运跟踪票台账（「物流跟踪 → 空运跟踪」页面，允许录入/编辑/删除）。
--      字段按飞驼空运返回结构（summary）设计：运单号 / 航司 / 货物件数重量体积 / 状态 / 直达 /
--      起运地目的地 / 预计起飞·到达 / 实际到达 / 当前状态 / 详情链接 / 备注；
--      审计字段沿用海运：creator / createtime / modifier / modifytime / dbsplitcode / flag。
--   2. bidb.ops_air_query_log：「空运单查询」每次检索的审计日志（与海运 ops_container_query_log 对称）。
--   3. 两表均 CREATE TABLE IF NOT EXISTS，可重复执行。
--   4. 需用 bidb 库执行权限手工执行。
-- ============================================================

-- 1) 空运跟踪业务表
CREATE TABLE IF NOT EXISTS transit_air_shipments (
  id              BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
  sn              INT          NULL                 COMMENT '序号(系统维护)',
  business_number VARCHAR(64)  NOT NULL             COMMENT '运单号(AWB)',
  carrier_code    VARCHAR(32)  NOT NULL DEFAULT ''  COMMENT '航司代码',
  carrier_name    VARCHAR(128) NOT NULL DEFAULT ''  COMMENT '航司名称',
  cargo_pieces    INT          NULL                 COMMENT '件数',
  cargo_weight    DECIMAL(12,2) NULL                COMMENT '重量(kg)',
  cargo_volume    DECIMAL(12,3) NULL                COMMENT '体积(m³)',
  status          VARCHAR(32)  NOT NULL DEFAULT ''  COMMENT '状态: COMPLETE已完成 / PROCESS进行中',
  is_direct       TINYINT      NULL                 COMMENT '是否直达: 1直达 0中转',
  origin_code     VARCHAR(16)  NOT NULL DEFAULT ''  COMMENT '起运地代码',
  origin_name     VARCHAR(128) NOT NULL DEFAULT ''  COMMENT '起运地名称',
  dest_code       VARCHAR(16)  NOT NULL DEFAULT ''  COMMENT '目的地代码',
  dest_name       VARCHAR(128) NOT NULL DEFAULT ''  COMMENT '目的地名称',
  etd             DATE         NULL                 COMMENT '预计起飞',
  eta             DATE         NULL                 COMMENT '预计到达',
  ata             DATE         NULL                 COMMENT '实际到达',
  current_status  VARCHAR(255) NOT NULL DEFAULT ''  COMMENT '当前状态描述',
  url             VARCHAR(500) NOT NULL DEFAULT ''  COMMENT '飞驼详情链接',
  remark          VARCHAR(500) NOT NULL DEFAULT ''  COMMENT '备注',
  flag            INT          NOT NULL DEFAULT 0   COMMENT '完成标志: 100=已完成',
  creator         VARCHAR(64)  NOT NULL DEFAULT ''  COMMENT '创建人(usercode)',
  createtime      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  modifier        VARCHAR(64)  NOT NULL DEFAULT ''  COMMENT '更新人(usercode)',
  modifytime      DATETIME     NULL                 COMMENT '更新时间',
  dbsplitcode     VARCHAR(8)   NOT NULL DEFAULT '1' COMMENT '数据分割码',
  PRIMARY KEY (id),
  UNIQUE KEY uk_air_business_number (business_number),
  KEY idx_air_creator (creator),
  KEY idx_air_eta (eta),
  KEY idx_air_carrier (carrier_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='空运跟踪票(允许录入)';

-- 2) 空运查询日志表（记录「空运单查询」页每次检索）
CREATE TABLE IF NOT EXISTS bidb.ops_air_query_log (
  id              BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
  operator        VARCHAR(64)  NOT NULL DEFAULT ''  COMMENT '查询人账号(usercode)',
  operator_name   VARCHAR(128) NOT NULL DEFAULT ''  COMMENT '查询人姓名',
  ip              VARCHAR(64)  NOT NULL DEFAULT ''  COMMENT '请求IP',
  user_agent      VARCHAR(300) NOT NULL DEFAULT ''  COMMENT '浏览器UA',
  business_number VARCHAR(64)  NOT NULL DEFAULT ''  COMMENT '运单号(AWB,检索条件)',
  request_json    TEXT                              COMMENT '请求参数JSON {business_number}',
  mode            VARCHAR(20)  NOT NULL DEFAULT ''  COMMENT '方式: air',
  success         TINYINT      NOT NULL DEFAULT 0   COMMENT '是否查到: 1是 0否',
  message         VARCHAR(500) NOT NULL DEFAULT ''  COMMENT '结果信息',
  result_json     TEXT                              COMMENT '结果摘要JSON',
  created_time    DATETIME     NOT NULL             COMMENT '查询时间',
  PRIMARY KEY (id),
  KEY idx_aql_operator (operator),
  KEY idx_aql_created (created_time),
  KEY idx_aql_bn (business_number)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='空运查询日志(谁在何时查了什么运单)';

-- 验证：
-- SHOW COLUMNS FROM transit_air_shipments;
-- SHOW COLUMNS FROM bidb.ops_air_query_log;
