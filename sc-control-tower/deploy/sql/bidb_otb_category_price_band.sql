-- ============================================================
-- MMS 2027 OTB · 类别价格带设定（新表）+ 商品企划加列
-- 目标库：bidb（脚本内已带库名，DBA / 用户使用 bidb 权限手工执行）
--
-- 说明：
--   1. 新增表 OTB_category_price_band：按「财务年 × BU × 品牌 × 品类 × 小类」维护
--      价格带(band，文本区间)、均价(avg_price)、品类标记(category_tag：重点/常规/其它)。
--      「小类设定有值，无设定没有值」——一个小类一行，未设定的小类无记录（页面显示为空）。
--   2. 既有商品企划表 OTB_merchandise_plan 增加 3 列：
--        brand   —— 品牌（2.2/2.4 要求的品牌维度）
--        spu_qty —— 款数量（规划值）
--        skc_qty —— 款色数量（规划值）
--      （SKU 数量沿用既有 sku_qty 列，即 SKU_QTY）
--
-- 注意：
--   - CREATE TABLE 使用 IF NOT EXISTS，可重复执行。
--   - OceanBase 不支持 ALTER TABLE ... ADD COLUMN IF NOT EXISTS；若列已存在，
--     重复执行会报 「Duplicate column」——可忽略，说明列已添加。
--     执行前可先查：SHOW COLUMNS FROM bidb.OTB_merchandise_plan;
-- ============================================================

-- ------------------------------------------------------------
-- 1) 类别价格带设定表（小类粒度）
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS bidb.`OTB_category_price_band` (
  id               BIGINT NOT NULL AUTO_INCREMENT,
  fiscal_year      VARCHAR(20)  NOT NULL COMMENT '财务年',
  bu_code          VARCHAR(50)  NOT NULL DEFAULT '' COMMENT 'BU编码',
  brand            VARCHAR(128) NOT NULL DEFAULT '' COMMENT '品牌名称',
  category_id      VARCHAR(10)  NOT NULL DEFAULT '' COMMENT '品类编码(3位)',
  category_name    VARCHAR(200) DEFAULT '' COMMENT '品类中文名',
  category_name_en VARCHAR(200) DEFAULT '' COMMENT '品类英文名',
  group_id         VARCHAR(20)  DEFAULT '' COMMENT '大类编码',
  group_name       VARCHAR(200) DEFAULT '' COMMENT '大类中文',
  group_name_en    VARCHAR(200) DEFAULT '' COMMENT '大类英文',
  subgroup_id      VARCHAR(20)  DEFAULT '' COMMENT '中类编码',
  subgroup_name    VARCHAR(200) DEFAULT '' COMMENT '中类中文',
  subgroup_name_en VARCHAR(200) DEFAULT '' COMMENT '中类英文',
  subsub_id        VARCHAR(20)  DEFAULT '' COMMENT '小类编码',
  subsub_name      VARCHAR(200) DEFAULT '' COMMENT '小类中文',
  subsub_name_en   VARCHAR(200) DEFAULT '' COMMENT '小类英文',
  band             VARCHAR(64)  DEFAULT '' COMMENT '价格带(文本区间，如 0-50)',
  avg_price        DECIMAL(18,2) DEFAULT 0 COMMENT '均价',
  category_tag     VARCHAR(16)  DEFAULT '' COMMENT '品类标记：key=重点 / normal=常规 / other=其它',
  sort_no          INT          DEFAULT 0,
  status           TINYINT      NOT NULL DEFAULT 1,
  creator          VARCHAR(64)  DEFAULT '',
  createtime       DATETIME     DEFAULT CURRENT_TIMESTAMP,
  modifier         VARCHAR(64)  DEFAULT '',
  modifytime       DATETIME     DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_otb_price_band (fiscal_year, bu_code, brand, category_id, subsub_id),
  KEY idx_otb_price_band_fy (fiscal_year, bu_code, brand, category_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='OTB类别价格带设定(小类粒度)';

-- ------------------------------------------------------------
-- 2) 商品企划表加列：brand / spu_qty / skc_qty
-- ------------------------------------------------------------
ALTER TABLE bidb.`OTB_merchandise_plan`
  ADD COLUMN brand VARCHAR(128) NOT NULL DEFAULT '' COMMENT '品牌名称' AFTER bu_code;

ALTER TABLE bidb.`OTB_merchandise_plan`
  ADD COLUMN spu_qty INT DEFAULT 0 COMMENT '款数量(规划值)' AFTER avg_price;

ALTER TABLE bidb.`OTB_merchandise_plan`
  ADD COLUMN skc_qty INT DEFAULT 0 COMMENT '款色数量(规划值)' AFTER spu_qty;

ALTER TABLE bidb.`OTB_merchandise_plan`
  ADD KEY idx_otb_plan_brand (fiscal_year, bu_code, brand, category_id);

-- 验证：
-- SHOW COLUMNS FROM bidb.OTB_merchandise_plan;
-- SHOW COLUMNS FROM bidb.OTB_category_price_band;
