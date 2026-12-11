-- ============================================================
-- MMS 2027 OTB 编制系统 · OTB参数维护（售罄率 / 折扣率）
-- 目标库：bidb
-- 粒度：财年 × BU（bu_code 允许为空 = 全局）；唯一键 (fiscal_year, bu_code)
-- 售罄率/折扣率以百分比存储（默认 75.00 / 95.00）
-- 幂等，可重复执行。
-- ============================================================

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
