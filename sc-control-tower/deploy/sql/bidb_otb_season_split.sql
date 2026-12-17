-- ============================================================
-- 季节化目标分解（销售 / 采购）· 规范化明细表
--   背景：分解改为「按品牌季节设定」的动态季节列（任意 N 季，季节内按日期区间覆盖的实际月份拆月）。
--   旧的 q1~q4 物理列（OTB_sales_split_line / OTB_purchase_split_line）保留不动，作为历史与兼容；
--   新的季节化数据全部落在下面 4 张表，旧表可回读。
--
--   1) OTB_sales_split_season        销售分解 · 季节主表（每个 split 下每季一行，含确认状态）
--   2) OTB_sales_split_line_season   销售分解 · 品类×季节明细（占比 share / 金额 amount / 月值 months_json）
--   3) OTB_purchase_split_season     采购分解 · 季节主表（含整体/新品/老品确认状态）
--   4) OTB_purchase_split_line_season采购分解 · 品类×表A/B/C×季节明细（比例 ratio / 总值 total / 月值 months_json / 差值 diff）
--
--   目标库：bidb；CREATE TABLE IF NOT EXISTS 幂等。
--   months 字段存该季覆盖的月份序号（1-12，逗号分隔），如 Q1 -> '1,2,3'；
--   months_json 存该季按上述月份顺序的金额数组 JSON，如 [12.3,15.0,9.8]。
-- ============================================================

CREATE TABLE IF NOT EXISTS bidb.`OTB_sales_split_season` (
  id          BIGINT NOT NULL AUTO_INCREMENT,
  split_id    BIGINT NOT NULL,
  season_code VARCHAR(40) NOT NULL DEFAULT '' COMMENT '季节标注值(Q1/S1/S2…)',
  season_year VARCHAR(60) NOT NULL DEFAULT '' COMMENT '年季(如 2027Q1)',
  seq         INT NOT NULL DEFAULT 0 COMMENT '季节顺序(0起)',
  start_date  DATE NULL COMMENT '开始日期',
  end_date    DATE NULL COMMENT '结束日期',
  months      VARCHAR(60) NOT NULL DEFAULT '' COMMENT '覆盖月份序号(1-12,逗号分隔)',
  status      VARCHAR(16) NOT NULL DEFAULT 'draft' COMMENT '确认状态：draft/confirmed',
  creator     VARCHAR(64) DEFAULT '',
  createtime  DATETIME DEFAULT CURRENT_TIMESTAMP,
  modifier    VARCHAR(64) DEFAULT '',
  modifytime  DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_otb_sales_season (split_id, season_code),
  KEY idx_otb_sales_season_split (split_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='OTB销售分解·季节主表';

CREATE TABLE IF NOT EXISTS bidb.`OTB_sales_split_line_season` (
  id          BIGINT NOT NULL AUTO_INCREMENT,
  split_id    BIGINT NOT NULL,
  line_id     BIGINT NOT NULL,
  season_code VARCHAR(40) NOT NULL DEFAULT '',
  share       DECIMAL(6,2)  DEFAULT 0 COMMENT '该季品类占比%',
  amount      DECIMAL(18,2) DEFAULT 0 COMMENT '该季该品类销售金额',
  months_json LONGTEXT COMMENT '按季节月份顺序的金额数组JSON',
  PRIMARY KEY (id),
  UNIQUE KEY uk_otb_sales_line_season (line_id, season_code),
  KEY idx_otb_sales_ls_split (split_id, season_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='OTB销售分解·品类×季节明细';

CREATE TABLE IF NOT EXISTS bidb.`OTB_purchase_split_season` (
  id          BIGINT NOT NULL AUTO_INCREMENT,
  split_id    BIGINT NOT NULL,
  season_code VARCHAR(40) NOT NULL DEFAULT '',
  seq         INT NOT NULL DEFAULT 0,
  status      VARCHAR(16) NOT NULL DEFAULT 'draft' COMMENT '该季聚合状态',
  new_status  VARCHAR(16) NOT NULL DEFAULT 'draft' COMMENT '新品确认状态',
  old_status  VARCHAR(16) NOT NULL DEFAULT 'draft' COMMENT '老品确认状态',
  creator     VARCHAR(64) DEFAULT '',
  createtime  DATETIME DEFAULT CURRENT_TIMESTAMP,
  modifier    VARCHAR(64) DEFAULT '',
  modifytime  DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_otb_purchase_season (split_id, season_code),
  KEY idx_otb_purchase_season_split (split_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='OTB采购分解·季节主表';

CREATE TABLE IF NOT EXISTS bidb.`OTB_purchase_split_line_season` (
  id          BIGINT NOT NULL AUTO_INCREMENT,
  split_id    BIGINT NOT NULL,
  line_id     BIGINT NOT NULL,
  table_code  VARCHAR(4) NOT NULL DEFAULT '' COMMENT 'A新品/B老品/C汇总',
  season_code VARCHAR(40) NOT NULL DEFAULT '',
  ratio       DECIMAL(6,2)  DEFAULT 0 COMMENT '新/老品比例%',
  total       DECIMAL(18,2) DEFAULT 0 COMMENT '该季采购总值',
  months_json LONGTEXT COMMENT '按季节月份顺序的金额数组JSON',
  diff        DECIMAL(18,2) DEFAULT 0 COMMENT '季节差值',
  PRIMARY KEY (id),
  UNIQUE KEY uk_otb_purchase_line_season (line_id, table_code, season_code),
  KEY idx_otb_purchase_ls_split (split_id, season_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='OTB采购分解·品类×表A/B/C×季节明细';

-- 核对（只读）
-- SHOW TABLES FROM bidb LIKE 'OTB_%_split%season%';
