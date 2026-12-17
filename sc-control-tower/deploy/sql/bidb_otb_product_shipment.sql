-- =============================================================================
-- 商品补货 · 商品发货明细表（2026-12-17）
--  菜单「商品发货」(/otb/product-shipment) 的业务表。
--  用途：导入 / 维护「当前已发货集装箱商品清单明细」，供按品牌/品类/装柜时间/发货类型查询。
--
--  说明：
--   * 仅新建业务表，可重复执行（CREATE TABLE IF NOT EXISTS）。
--   * 业务列按需求清单；另加 brand(品牌)、transport_cycle(运输周期) 两列，
--     供筛选与「预计到货月份」参考（其本身由 Excel 导入，不在系统内计算）。
--   * 审计字段：created_by / created_time / updated_by / updated_time。
--   * 执行后前端即可导入使用。
-- =============================================================================

CREATE TABLE IF NOT EXISTS bidb.OTB_product_shipment (
  id                    BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
  load_date             DATE         DEFAULT NULL COMMENT '装柜时间',
  container_no          VARCHAR(64)  DEFAULT NULL COMMENT '集装箱编号',
  brand                 VARCHAR(100) DEFAULT NULL COMMENT '品牌',
  category              VARCHAR(100) DEFAULT NULL COMMENT '品类',
  cat_code              VARCHAR(100) DEFAULT NULL COMMENT 'CAT.',
  national_code         VARCHAR(100) DEFAULT NULL COMMENT '国标码',
  product_name          VARCHAR(255) DEFAULT NULL COMMENT '品名',
  qty                   DECIMAL(18,2) DEFAULT NULL COMMENT '数量',
  first_arrival_date    DATE         DEFAULT NULL COMMENT '首次到仓时间',
  ship_type             VARCHAR(20)  DEFAULT NULL COMMENT '发货类型（补货/新品）',
  retail_price          DECIMAL(18,4) DEFAULT NULL COMMENT '零售价',
  amount                DECIMAL(18,2) DEFAULT NULL COMMENT '金额',
  actual_arrival_date   DATE         DEFAULT NULL COMMENT '实际到仓时间',
  transport_cycle       INT          DEFAULT NULL COMMENT '运输周期(天)',
  expected_arrival_month VARCHAR(20) DEFAULT NULL COMMENT '预计到货月份',
  sales_quarter         VARCHAR(20)  DEFAULT NULL COMMENT '满足销售的季度',
  remark                VARCHAR(500) DEFAULT NULL COMMENT '备注',
  created_by            VARCHAR(64)  DEFAULT NULL COMMENT '创建人',
  created_time          DATETIME     DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  updated_by            VARCHAR(64)  DEFAULT NULL COMMENT '更新人',
  updated_time          DATETIME     DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (id),
  KEY idx_ps_brand (brand),
  KEY idx_ps_category (category),
  KEY idx_ps_load_date (load_date),
  KEY idx_ps_container (container_no),
  KEY idx_ps_ship_type (ship_type)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='商品发货明细表（已发货集装箱商品清单）';

-- 校验：查看表结构
-- SHOW COLUMNS FROM bidb.OTB_product_shipment;
