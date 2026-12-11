-- ============================================================
-- 集装箱查询日志表（记录「集装箱查询」页每次检索行为）
-- 目标库：bidb
--
-- 用途：追溯「谁、在什么时间、用什么条件（BL/箱号/起运港/船公司）查询了集装箱轨迹，
--       是否查到结果」。每次点击「查询」由后端写入一条，仅供审计/追踪，不改动任何业务数据。
--
-- 说明：
--   1. 仅新建 1 张日志表，不建业务表、不改业务表；
--   2. 表使用 CREATE TABLE IF NOT EXISTS，可重复执行；
--   3. 需用 bidb 库的执行权限手工执行（由 DBA/用户执行）。
-- ============================================================

CREATE TABLE IF NOT EXISTS bidb.ops_container_query_log (
  id            BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
  operator      VARCHAR(64)  NOT NULL DEFAULT ''  COMMENT '查询人账号(usercode)',
  operator_name VARCHAR(128) NOT NULL DEFAULT ''  COMMENT '查询人姓名',
  ip            VARCHAR(64)  NOT NULL DEFAULT ''  COMMENT '请求IP',
  user_agent    VARCHAR(300) NOT NULL DEFAULT ''  COMMENT '浏览器UA',
  bl            VARCHAR(100) NOT NULL DEFAULT ''  COMMENT '提单号(检索条件)',
  container_no  VARCHAR(50)  NOT NULL DEFAULT ''  COMMENT '集装箱号(检索条件)',
  pol           VARCHAR(50)  NOT NULL DEFAULT ''  COMMENT '起运港(检索条件,港区代码)',
  ship_co       VARCHAR(64)  NOT NULL DEFAULT ''  COMMENT '船公司(检索条件,carrierCode)',
  request_json  TEXT                              COMMENT '请求参数JSON {bl,container_no,pol,ship_co}',
  mode          VARCHAR(20)  NOT NULL DEFAULT ''  COMMENT '命中方式: billNo / containerNo',
  success       TINYINT      NOT NULL DEFAULT 0   COMMENT '是否查到轨迹: 1是 0否',
  message       VARCHAR(500) NOT NULL DEFAULT ''  COMMENT '结果信息(成功/未查询到等)',
  result_json   TEXT                              COMMENT '结果摘要JSON(起运港/目的港/中转港/船名航次/箱号/事件数)',
  created_time  DATETIME     NOT NULL             COMMENT '查询时间',
  PRIMARY KEY (id),
  KEY idx_cql_operator (operator),
  KEY idx_cql_created (created_time),
  KEY idx_cql_bl (bl),
  KEY idx_cql_container (container_no)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='集装箱查询日志(谁在何时用什么条件查询)';
