-- ============================================================
-- MMS 2027 OTB 编制系统 · 十菜单业务表
-- 目标库：bidb（与既有 OTB 模块一致，代码中以 bidb.表名 全限定访问）
-- 说明：
--   1. 既有 bidb.otb_header 不改名、不加字段、不使用、不修改。
--   2. 所有新表统一 OTB_ 前缀，源表 mdmbasedb.* 只读同步。
--   3. 可重复执行。
--   4. 本脚本已写死 bidb 前缀，不依赖连接时的默认库。
-- ============================================================

CREATE TABLE IF NOT EXISTS bidb.`OTB_shop` (
  id            BIGINT NOT NULL AUTO_INCREMENT,
  shopid        VARCHAR(64)  NOT NULL COMMENT '门店编号',
  shopname      VARCHAR(128) DEFAULT '' COMMENT '门店简称',
  shoplname     VARCHAR(255) DEFAULT '' COMMENT '门店全称',
  brand         VARCHAR(128) DEFAULT '' COMMENT '品牌',
  openingtime   VARCHAR(32)  DEFAULT '' COMMENT '开业时间',
  shoplevel     VARCHAR(64)  DEFAULT '' COMMENT '门店级别',
  shopclass     VARCHAR(64)  DEFAULT '' COMMENT '门店分类',
  shoptype      VARCHAR(64)  DEFAULT '' COMMENT '门店类型',
  shopstatus    VARCHAR(32)  DEFAULT '' COMMENT '门店状态',
  closetime     VARCHAR(32)  DEFAULT '' COMMENT '闭店时间',
  country       VARCHAR(64)  DEFAULT '' COMMENT '国家',
  city          VARCHAR(64)  DEFAULT '' COMMENT '城市（源表 fax）',
  dbsplitcode   VARCHAR(20)  DEFAULT '1',
  creator       VARCHAR(64)  DEFAULT '',
  createtime    DATETIME     DEFAULT NULL,
  modifier      VARCHAR(64)  DEFAULT '',
  modifytime    DATETIME     DEFAULT NULL,
  sync_time     DATETIME     DEFAULT NULL COMMENT '最近同步时间',
  PRIMARY KEY (id),
  UNIQUE KEY uk_otb_shop_id (shopid),
  KEY idx_otb_shop_country (country),
  KEY idx_otb_shop_brand (brand)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='OTB门店镜像表';

CREATE TABLE IF NOT EXISTS bidb.`OTB_currencyExchangeRate` (
  id            BIGINT NOT NULL AUTO_INCREMENT,
  srccurrency   VARCHAR(20)  NOT NULL COMMENT '原币',
  tarcurrency   VARCHAR(20)  NOT NULL COMMENT '目标币（AED）',
  exrate        DECIMAL(18,6) NOT NULL DEFAULT 1 COMMENT '汇率',
  dbsplitcode   VARCHAR(20)  DEFAULT '1',
  creator       VARCHAR(64)  DEFAULT '',
  createtime    DATETIME     DEFAULT NULL,
  modifier      VARCHAR(64)  DEFAULT '',
  modifytime    DATETIME     DEFAULT NULL,
  sync_time     DATETIME     DEFAULT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uk_otb_fx (srccurrency, tarcurrency)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='OTB币种转换镜像表';

CREATE TABLE IF NOT EXISTS bidb.`OTB_country_tax` (
  id            BIGINT NOT NULL AUTO_INCREMENT,
  country       VARCHAR(64)  NOT NULL,
  currency      VARCHAR(20)  NOT NULL,
  tax_rate      DECIMAL(6,2) NOT NULL DEFAULT 0 COMMENT '税率%',
  status        TINYINT      NOT NULL DEFAULT 1,
  creator       VARCHAR(64)  DEFAULT '',
  createtime    DATETIME     DEFAULT CURRENT_TIMESTAMP,
  modifier      VARCHAR(64)  DEFAULT '',
  modifytime    DATETIME     DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_otb_country_tax (country)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='OTB国家税率配置';

INSERT INTO bidb.`OTB_country_tax` (country, currency, tax_rate, status, creator)
SELECT * FROM (
  SELECT 'UAE' AS c, 'AED' AS cur, CAST(5 AS DECIMAL(6,2)) AS t, 1 AS st, 'system' AS cr
  UNION ALL SELECT 'Bahrain', 'BHD', 10, 1, 'system'
  UNION ALL SELECT 'Oman', 'OMR', 10, 1, 'system'
) s
WHERE NOT EXISTS (SELECT 1 FROM bidb.`OTB_country_tax` t WHERE t.country = s.c);

CREATE TABLE IF NOT EXISTS bidb.`OTB_business_fiscal_year` (
  id            BIGINT NOT NULL AUTO_INCREMENT,
  fiscal_year   VARCHAR(20)  NOT NULL COMMENT '财年，如 FY2027',
  bu_code       VARCHAR(50)  NOT NULL COMMENT 'BU代码',
  status        VARCHAR(16)  NOT NULL DEFAULT 'draft' COMMENT 'draft/enabled/closed',
  creator       VARCHAR(64)  DEFAULT '',
  createtime    DATETIME     DEFAULT CURRENT_TIMESTAMP,
  modifier      VARCHAR(64)  DEFAULT '',
  modifytime    DATETIME     DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_otb_fiscal_bu (fiscal_year, bu_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='OTB业务财年（独立于既有 otb_header）';

CREATE TABLE IF NOT EXISTS bidb.`OTB_category_owner` (
  id            BIGINT NOT NULL AUTO_INCREMENT,
  fiscal_year   VARCHAR(20)  NOT NULL,
  bu_code       VARCHAR(50)  NOT NULL,
  usercode      VARCHAR(64)  NOT NULL,
  accountname   VARCHAR(128) DEFAULT '',
  postcode      VARCHAR(50)  DEFAULT '',
  postname      VARCHAR(128) DEFAULT '',
  categoryid    VARCHAR(10)  NOT NULL,
  category_name VARCHAR(128) DEFAULT '',
  category_name_en VARCHAR(128) DEFAULT '',
  is_primary    TINYINT      DEFAULT 0,
  status        TINYINT      NOT NULL DEFAULT 1,
  creator       VARCHAR(64)  DEFAULT '',
  createtime    DATETIME     DEFAULT CURRENT_TIMESTAMP,
  modifier      VARCHAR(64)  DEFAULT '',
  modifytime    DATETIME     DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_otb_owner (fiscal_year, bu_code, usercode, categoryid),
  KEY idx_otb_owner_user (usercode)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='OTB品类人员配置';

CREATE TABLE IF NOT EXISTS bidb.`OTB_merchandise_plan` (
  id              BIGINT NOT NULL AUTO_INCREMENT,
  fiscal_year     VARCHAR(20)  NOT NULL,
  bu_code         VARCHAR(50)  NOT NULL,
  category_id     VARCHAR(10)  NOT NULL,
  category_name   VARCHAR(128) DEFAULT '' COMMENT '品类中文名',
  category_name_en VARCHAR(128) DEFAULT '' COMMENT '品类英文名',
  group_name      VARCHAR(128) DEFAULT '' COMMENT '大类中文',
  group_name_en   VARCHAR(128) DEFAULT '' COMMENT '大类英文',
  subgroup_name   VARCHAR(128) DEFAULT '' COMMENT '中类中文',
  subgroup_name_en VARCHAR(128) DEFAULT '' COMMENT '中类英文',
  subsub_name     VARCHAR(128) DEFAULT '' COMMENT '小类中文',
  subsub_name_en  VARCHAR(128) DEFAULT '' COMMENT '小类英文',
  band            VARCHAR(64)  DEFAULT '' COMMENT '价格带',
  avg_price       DECIMAL(18,2) DEFAULT 0 COMMENT '均价',
  sku_qty         INT          DEFAULT 0 COMMENT 'SKU数量',
  source          VARCHAR(16)  DEFAULT 'manual' COMMENT 'auto/manual',
  sort_no         INT          DEFAULT 0,
  status          TINYINT      NOT NULL DEFAULT 1,
  creator         VARCHAR(64)  DEFAULT '',
  createtime      DATETIME     DEFAULT CURRENT_TIMESTAMP,
  modifier        VARCHAR(64)  DEFAULT '',
  modifytime      DATETIME     DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_otb_plan_row (fiscal_year, bu_code, category_id, group_name_en, subgroup_name_en, subsub_name_en, band),
  KEY idx_otb_plan_fy (fiscal_year, bu_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='OTB商品企划';

CREATE TABLE IF NOT EXISTS bidb.`OTB_country_sales_target` (
  id            BIGINT NOT NULL AUTO_INCREMENT,
  fiscal_year   VARCHAR(20)  NOT NULL,
  country       VARCHAR(64)  NOT NULL,
  brand         VARCHAR(32)  NOT NULL DEFAULT '' COMMENT '品牌编码 brandid',
  src_currency  VARCHAR(20)  DEFAULT 'AED',
  exrate        DECIMAL(18,6) DEFAULT 1,
  tax_rate      DECIMAL(6,2) DEFAULT 0,
  m1 DECIMAL(18,3) DEFAULT 0, m2 DECIMAL(18,3) DEFAULT 0, m3 DECIMAL(18,3) DEFAULT 0,
  m4 DECIMAL(18,3) DEFAULT 0, m5 DECIMAL(18,3) DEFAULT 0, m6 DECIMAL(18,3) DEFAULT 0,
  m7 DECIMAL(18,3) DEFAULT 0, m8 DECIMAL(18,3) DEFAULT 0, m9 DECIMAL(18,3) DEFAULT 0,
  m10 DECIMAL(18,3) DEFAULT 0, m11 DECIMAL(18,3) DEFAULT 0, m12 DECIMAL(18,3) DEFAULT 0,
  m1_aed DECIMAL(18,3) DEFAULT 0, m2_aed DECIMAL(18,3) DEFAULT 0, m3_aed DECIMAL(18,3) DEFAULT 0,
  m4_aed DECIMAL(18,3) DEFAULT 0, m5_aed DECIMAL(18,3) DEFAULT 0, m6_aed DECIMAL(18,3) DEFAULT 0,
  m7_aed DECIMAL(18,3) DEFAULT 0, m8_aed DECIMAL(18,3) DEFAULT 0, m9_aed DECIMAL(18,3) DEFAULT 0,
  m10_aed DECIMAL(18,3) DEFAULT 0, m11_aed DECIMAL(18,3) DEFAULT 0, m12_aed DECIMAL(18,3) DEFAULT 0,
  q1_aed DECIMAL(18,3) DEFAULT 0, q2_aed DECIMAL(18,3) DEFAULT 0,
  q3_aed DECIMAL(18,3) DEFAULT 0, q4_aed DECIMAL(18,3) DEFAULT 0,
  annual_aed    DECIMAL(18,3) DEFAULT 0 COMMENT '年度含税AED万元（派生）',
  source        VARCHAR(16)  DEFAULT 'manual' COMMENT 'manual/auto',
  shop_target_snapshot_id BIGINT DEFAULT NULL,
  status        VARCHAR(16)  NOT NULL DEFAULT 'draft',
  creator       VARCHAR(64)  DEFAULT '',
  createtime    DATETIME     DEFAULT CURRENT_TIMESTAMP,
  modifier      VARCHAR(64)  DEFAULT '',
  modifytime    DATETIME     DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_otb_ctry_target (fiscal_year, country, brand),
  KEY idx_otb_ctry_status (fiscal_year, status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='OTB国家销售目标';

CREATE TABLE IF NOT EXISTS bidb.`OTB_shop_sales_target` (
  id            BIGINT NOT NULL AUTO_INCREMENT,
  fiscal_year   VARCHAR(20)  NOT NULL,
  shopid        VARCHAR(64)  NOT NULL,
  country       VARCHAR(64)  DEFAULT '',
  src_currency  VARCHAR(20)  DEFAULT '',
  exrate        DECIMAL(18,6) DEFAULT 1,
  tax_rate      DECIMAL(6,2) DEFAULT 0,
  m1 DECIMAL(18,3) DEFAULT 0, m2 DECIMAL(18,3) DEFAULT 0, m3 DECIMAL(18,3) DEFAULT 0,
  m4 DECIMAL(18,3) DEFAULT 0, m5 DECIMAL(18,3) DEFAULT 0, m6 DECIMAL(18,3) DEFAULT 0,
  m7 DECIMAL(18,3) DEFAULT 0, m8 DECIMAL(18,3) DEFAULT 0, m9 DECIMAL(18,3) DEFAULT 0,
  m10 DECIMAL(18,3) DEFAULT 0, m11 DECIMAL(18,3) DEFAULT 0, m12 DECIMAL(18,3) DEFAULT 0,
  m1_aed DECIMAL(18,3) DEFAULT 0, m2_aed DECIMAL(18,3) DEFAULT 0, m3_aed DECIMAL(18,3) DEFAULT 0,
  m4_aed DECIMAL(18,3) DEFAULT 0, m5_aed DECIMAL(18,3) DEFAULT 0, m6_aed DECIMAL(18,3) DEFAULT 0,
  m7_aed DECIMAL(18,3) DEFAULT 0, m8_aed DECIMAL(18,3) DEFAULT 0, m9_aed DECIMAL(18,3) DEFAULT 0,
  m10_aed DECIMAL(18,3) DEFAULT 0, m11_aed DECIMAL(18,3) DEFAULT 0, m12_aed DECIMAL(18,3) DEFAULT 0,
  annual_aed    DECIMAL(18,3) DEFAULT 0,
  status        VARCHAR(16)  NOT NULL DEFAULT 'draft',
  confirm_user  VARCHAR(64)  DEFAULT '',
  confirm_time  DATETIME     DEFAULT NULL,
  creator       VARCHAR(64)  DEFAULT '',
  createtime    DATETIME     DEFAULT CURRENT_TIMESTAMP,
  modifier      VARCHAR(64)  DEFAULT '',
  modifytime    DATETIME     DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_otb_shop_target (fiscal_year, shopid)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='OTB门店销售目标';

CREATE TABLE IF NOT EXISTS bidb.`OTB_total_sales_target` (
  id            BIGINT NOT NULL AUTO_INCREMENT,
  fiscal_year   VARCHAR(20)  NOT NULL,
  country       VARCHAR(64)  NOT NULL,
  m1 DECIMAL(18,3) DEFAULT 0, m2 DECIMAL(18,3) DEFAULT 0, m3 DECIMAL(18,3) DEFAULT 0,
  m4 DECIMAL(18,3) DEFAULT 0, m5 DECIMAL(18,3) DEFAULT 0, m6 DECIMAL(18,3) DEFAULT 0,
  m7 DECIMAL(18,3) DEFAULT 0, m8 DECIMAL(18,3) DEFAULT 0, m9 DECIMAL(18,3) DEFAULT 0,
  m10 DECIMAL(18,3) DEFAULT 0, m11 DECIMAL(18,3) DEFAULT 0, m12 DECIMAL(18,3) DEFAULT 0,
  q1 DECIMAL(18,3) DEFAULT 0, q2 DECIMAL(18,3) DEFAULT 0, q3 DECIMAL(18,3) DEFAULT 0, q4 DECIMAL(18,3) DEFAULT 0,
  annual        DECIMAL(18,3) DEFAULT 0,
  source_country_confirm_id BIGINT DEFAULT NULL,
  status        VARCHAR(16)  NOT NULL DEFAULT 'draft',
  creator       VARCHAR(64)  DEFAULT '',
  createtime    DATETIME     DEFAULT CURRENT_TIMESTAMP,
  modifier      VARCHAR(64)  DEFAULT '',
  modifytime    DATETIME     DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_otb_total_target (fiscal_year, country)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='OTB总销售目标（按财年+国家）';

CREATE TABLE IF NOT EXISTS bidb.`OTB_sales_split` (
  id            BIGINT NOT NULL AUTO_INCREMENT,
  fiscal_year   VARCHAR(20)  NOT NULL,
  bu_code       VARCHAR(50)  NOT NULL,
  total_target_id BIGINT DEFAULT NULL,
  status        VARCHAR(16)  NOT NULL DEFAULT 'draft',
  q1_status     VARCHAR(16)  NOT NULL DEFAULT 'draft' COMMENT 'Q1确认状态：draft/confirmed',
  q2_status     VARCHAR(16)  NOT NULL DEFAULT 'draft' COMMENT 'Q2确认状态：draft/confirmed',
  q3_status     VARCHAR(16)  NOT NULL DEFAULT 'draft' COMMENT 'Q3确认状态：draft/confirmed',
  q4_status     VARCHAR(16)  NOT NULL DEFAULT 'draft' COMMENT 'Q4确认状态：draft/confirmed',
  creator       VARCHAR(64)  DEFAULT '',
  createtime    DATETIME     DEFAULT CURRENT_TIMESTAMP,
  modifier      VARCHAR(64)  DEFAULT '',
  modifytime    DATETIME     DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_otb_sales_split (fiscal_year, bu_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='OTB销售目标分解主表';

CREATE TABLE IF NOT EXISTS bidb.`OTB_sales_split_line` (
  id            BIGINT NOT NULL AUTO_INCREMENT,
  split_id      BIGINT NOT NULL,
  category_id   VARCHAR(10)  NOT NULL,
  category_name VARCHAR(128) DEFAULT '',
  category_name_en VARCHAR(128) DEFAULT '',
  q1_share DECIMAL(6,2) DEFAULT 0, q2_share DECIMAL(6,2) DEFAULT 0,
  q3_share DECIMAL(6,2) DEFAULT 0, q4_share DECIMAL(6,2) DEFAULT 0,
  annual_target DECIMAL(18,2) DEFAULT 0,
  q1 DECIMAL(18,2) DEFAULT 0, q2 DECIMAL(18,2) DEFAULT 0, q3 DECIMAL(18,2) DEFAULT 0, q4 DECIMAL(18,2) DEFAULT 0,
  q1m1 DECIMAL(18,2) DEFAULT 0, q1m2 DECIMAL(18,2) DEFAULT 0, q1m3 DECIMAL(18,2) DEFAULT 0,
  q2m1 DECIMAL(18,2) DEFAULT 0, q2m2 DECIMAL(18,2) DEFAULT 0, q2m3 DECIMAL(18,2) DEFAULT 0,
  q3m1 DECIMAL(18,2) DEFAULT 0, q3m2 DECIMAL(18,2) DEFAULT 0, q3m3 DECIMAL(18,2) DEFAULT 0,
  q4m1 DECIMAL(18,2) DEFAULT 0, q4m2 DECIMAL(18,2) DEFAULT 0, q4m3 DECIMAL(18,2) DEFAULT 0,
  sort_no INT DEFAULT 0,
  PRIMARY KEY (id),
  UNIQUE KEY uk_otb_split_line (split_id, category_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='OTB销售目标分解行';

CREATE TABLE IF NOT EXISTS bidb.`OTB_purchase_split` (
  id            BIGINT NOT NULL AUTO_INCREMENT,
  fiscal_year   VARCHAR(20)  NOT NULL,
  bu_code       VARCHAR(50)  NOT NULL,
  sales_split_id BIGINT DEFAULT NULL,
  status        VARCHAR(16)  NOT NULL DEFAULT 'draft',
  q1_status     VARCHAR(16)  NOT NULL DEFAULT 'draft' COMMENT 'Q1确认状态：draft/confirmed',
  q2_status     VARCHAR(16)  NOT NULL DEFAULT 'draft' COMMENT 'Q2确认状态：draft/confirmed',
  q3_status     VARCHAR(16)  NOT NULL DEFAULT 'draft' COMMENT 'Q3确认状态：draft/confirmed',
  q4_status     VARCHAR(16)  NOT NULL DEFAULT 'draft' COMMENT 'Q4确认状态：draft/confirmed',
  q1_new_status VARCHAR(16)  NOT NULL DEFAULT 'draft' COMMENT 'Q1新品确认状态：draft/confirmed',
  q1_old_status VARCHAR(16)  NOT NULL DEFAULT 'draft' COMMENT 'Q1老品确认状态：draft/confirmed',
  q2_new_status VARCHAR(16)  NOT NULL DEFAULT 'draft' COMMENT 'Q2新品确认状态：draft/confirmed',
  q2_old_status VARCHAR(16)  NOT NULL DEFAULT 'draft' COMMENT 'Q2老品确认状态：draft/confirmed',
  q3_new_status VARCHAR(16)  NOT NULL DEFAULT 'draft' COMMENT 'Q3新品确认状态：draft/confirmed',
  q3_old_status VARCHAR(16)  NOT NULL DEFAULT 'draft' COMMENT 'Q3老品确认状态：draft/confirmed',
  q4_new_status VARCHAR(16)  NOT NULL DEFAULT 'draft' COMMENT 'Q4新品确认状态：draft/confirmed',
  q4_old_status VARCHAR(16)  NOT NULL DEFAULT 'draft' COMMENT 'Q4老品确认状态：draft/confirmed',
  creator       VARCHAR(64)  DEFAULT '',
  createtime    DATETIME     DEFAULT CURRENT_TIMESTAMP,
  modifier      VARCHAR(64)  DEFAULT '',
  modifytime    DATETIME     DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_otb_purchase_split (fiscal_year, bu_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='OTB采购目标分解主表';

CREATE TABLE IF NOT EXISTS bidb.`OTB_purchase_split_line` (
  id            BIGINT NOT NULL AUTO_INCREMENT,
  split_id      BIGINT NOT NULL,
  table_code    VARCHAR(4)   NOT NULL COMMENT 'A/B/C',
  category_id   VARCHAR(10)  NOT NULL,
  category_name VARCHAR(128) DEFAULT '',
  ratio_q1 DECIMAL(6,2) DEFAULT 0, ratio_q2 DECIMAL(6,2) DEFAULT 0,
  ratio_q3 DECIMAL(6,2) DEFAULT 0, ratio_q4 DECIMAL(6,2) DEFAULT 0,
  annual_target DECIMAL(18,2) DEFAULT 0,
  q1_total DECIMAL(18,2) DEFAULT 0, q2_total DECIMAL(18,2) DEFAULT 0,
  q3_total DECIMAL(18,2) DEFAULT 0, q4_total DECIMAL(18,2) DEFAULT 0,
  q1m1 DECIMAL(18,2) DEFAULT 0, q1m2 DECIMAL(18,2) DEFAULT 0, q1m3 DECIMAL(18,2) DEFAULT 0,
  q2m1 DECIMAL(18,2) DEFAULT 0, q2m2 DECIMAL(18,2) DEFAULT 0, q2m3 DECIMAL(18,2) DEFAULT 0,
  q3m1 DECIMAL(18,2) DEFAULT 0, q3m2 DECIMAL(18,2) DEFAULT 0, q3m3 DECIMAL(18,2) DEFAULT 0,
  q4m1 DECIMAL(18,2) DEFAULT 0, q4m2 DECIMAL(18,2) DEFAULT 0, q4m3 DECIMAL(18,2) DEFAULT 0,
  total_diff DECIMAL(18,2) DEFAULT 0,
  q1_diff DECIMAL(18,2) DEFAULT 0, q2_diff DECIMAL(18,2) DEFAULT 0,
  q3_diff DECIMAL(18,2) DEFAULT 0, q4_diff DECIMAL(18,2) DEFAULT 0,
  sort_no INT DEFAULT 0,
  PRIMARY KEY (id),
  UNIQUE KEY uk_otb_purchase_line (split_id, table_code, category_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='OTB采购目标分解行（表A/B/C）';

CREATE TABLE IF NOT EXISTS bidb.`OTB_category_plan` (
  id            BIGINT NOT NULL AUTO_INCREMENT,
  fiscal_year   VARCHAR(20)  NOT NULL,
  bu_code       VARCHAR(50)  NOT NULL,
  category_id   VARCHAR(10)  NOT NULL,
  doc_json      LONGTEXT     NOT NULL COMMENT '策略规则+第2种模型输入快照',
  status        VARCHAR(16)  NOT NULL DEFAULT 'draft',
  creator       VARCHAR(64)  DEFAULT '',
  createtime    DATETIME     DEFAULT CURRENT_TIMESTAMP,
  modifier      VARCHAR(64)  DEFAULT '',
  modifytime    DATETIME     DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_otb_cat_plan (fiscal_year, bu_code, category_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='OTB品类规划';

CREATE TABLE IF NOT EXISTS bidb.`OTB_audit_log` (
  id          BIGINT NOT NULL AUTO_INCREMENT,
  module      VARCHAR(64)  NOT NULL,
  record_id   BIGINT       DEFAULT NULL,
  action      VARCHAR(64)  NOT NULL,
  cell_key    VARCHAR(128) DEFAULT '',
  old_value   VARCHAR(255) DEFAULT '',
  new_value   VARCHAR(255) DEFAULT '',
  operator    VARCHAR(64)  DEFAULT '',
  result      VARCHAR(16)  DEFAULT 'success',
  reason      VARCHAR(255) DEFAULT '',
  operated_at DATETIME     DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_otb_audit_module (module, operated_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='OTB编制审计日志';

CREATE TABLE IF NOT EXISTS bidb.`OTB_param_setting` (
  id                BIGINT       NOT NULL AUTO_INCREMENT,
  fiscal_year       VARCHAR(16)  NOT NULL COMMENT '业务财年',
  bu_code           VARCHAR(32)  NOT NULL DEFAULT '' COMMENT 'BU编码，空串=全局',
  sellthrough_rate  DECIMAL(6,2) NOT NULL DEFAULT 75.00 COMMENT '售罄率(%)，0-100',
  discount_rate     DECIMAL(6,2) NOT NULL DEFAULT 95.00 COMMENT '折扣率(%)，0-100',
  remark            VARCHAR(255) DEFAULT NULL COMMENT '备注',
  status            TINYINT      NOT NULL DEFAULT 1 COMMENT '1=启用 0=停用',
  creator           VARCHAR(64)  DEFAULT NULL,
  createtime        DATETIME     DEFAULT CURRENT_TIMESTAMP,
  modifier          VARCHAR(64)  DEFAULT NULL,
  modifytime        DATETIME     DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_otb_param (fiscal_year, bu_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='OTB参数维护（售罄率/折扣率，按财年）';
