-- ============================================================
-- 品类规则（原「品类分解」改造）
--   1) 新建 bidb.OTB_category_rule   —— 品类规则行（结构 + Strategy + 价格带 + 均价，可保存可编辑）
--   2) 菜单 /otb/otb_category_plan 由「品类分解」改名「品类规则」
--
-- 执行说明（OceanBase / MySQL）：
--   - CREATE TABLE 使用 IF NOT EXISTS，可重复执行；
--   - 菜单 UPDATE 幂等（按 menu_code 定位，不影响其它字段）。
--   - 本脚本只做结构变更，不预置业务数据。
-- ============================================================

-- ------------------------------------------------------------
-- 1) 品类规则表（小类 × 价格带 粒度）
--    数据来源：
--      结构（品类/大类/中类/小类）、价格带 band、均价 avg_price  ← 商品企划 OTB_merchandise_plan
--      Strategy（key=重点 / normal=常规 / other=其它）           ← 类别价格带设定 OTB_category_price_band.category_tag
--    唯一键：row_key = 小类英文名(或中文名) + '|' + 价格带，避免 utf8mb4 复合索引过长
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS bidb.`OTB_category_rule` (
  id               BIGINT NOT NULL AUTO_INCREMENT,
  fiscal_year      VARCHAR(20)  NOT NULL COMMENT '财务年',
  bu_code          VARCHAR(50)  NOT NULL DEFAULT '' COMMENT 'BU编码',
  brand            VARCHAR(128) NOT NULL DEFAULT '' COMMENT '品牌名称',
  category_id      VARCHAR(10)  NOT NULL DEFAULT '' COMMENT '品类编码',
  category_name    VARCHAR(200) DEFAULT '' COMMENT '品类中文名',
  category_name_en VARCHAR(200) DEFAULT '' COMMENT '品类英文名',
  group_name       VARCHAR(200) DEFAULT '' COMMENT '大类中文',
  group_name_en    VARCHAR(200) DEFAULT '' COMMENT '大类英文',
  subgroup_name    VARCHAR(200) DEFAULT '' COMMENT '中类中文',
  subgroup_name_en VARCHAR(200) DEFAULT '' COMMENT '中类英文',
  subsub_name      VARCHAR(200) DEFAULT '' COMMENT '小类中文',
  subsub_name_en   VARCHAR(200) DEFAULT '' COMMENT '小类英文',
  strategy         VARCHAR(16)  DEFAULT '' COMMENT 'Strategy：key=重点 / normal=常规 / other=其它',
  band             VARCHAR(64)  DEFAULT '' COMMENT '价格带(文本区间，如 0-50)',
  avg_price        DECIMAL(18,2) DEFAULT 0 COMMENT '均价',
  row_key          VARCHAR(200) NOT NULL DEFAULT '' COMMENT '唯一键：小类名|价格带',
  sort_no          INT DEFAULT 0,
  status           TINYINT NOT NULL DEFAULT 1,
  creator          VARCHAR(64) DEFAULT '',
  createtime       DATETIME DEFAULT CURRENT_TIMESTAMP,
  modifier         VARCHAR(64) DEFAULT '',
  modifytime       DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_otb_category_rule (fiscal_year, bu_code, brand, category_id, row_key),
  KEY idx_otb_cat_rule_fy (fiscal_year, bu_code, brand, category_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='OTB品类规则(结构+Strategy+价格带+均价)';

-- ------------------------------------------------------------
-- 2) 菜单改名：品类分解 → 品类规则（保留原 path / 分组 / 排序）
-- ------------------------------------------------------------
UPDATE bidb.ops_menu
   SET menu_name    = '品类规则',
       menu_name_en = 'Category Rules',
       icon         = 'Files'
 WHERE menu_code = '/otb/otb_category_plan';

-- 核对（只读）
-- SELECT menu_code, menu_name, menu_name_en, path, group_code, group_name, sort_no
--   FROM bidb.ops_menu WHERE menu_code = '/otb/otb_category_plan';
