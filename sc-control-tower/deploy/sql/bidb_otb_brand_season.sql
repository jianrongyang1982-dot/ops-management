-- ============================================================
-- 品牌季节设定 + 商品企划引入季节字段
--   1) 新建 bidb.OTB_brand_season —— 品牌 × 财年 × 季节标注（含年季与起止日期）
--   2) OTB_merchandise_plan 增加 season 列（引入季节，如 2027Q1）
--   3) 菜单 /otb/otb_brand_season 归入「基本设定」组
--
-- 季节口径：season_code 是「业务自定义标注值」，并非传统季节——
--   可叫 Q1/Q2，也可叫 S1/S2/S3、AW 等，取值完全由品牌自行定义；
--   真正的数据取数依据是 start_date / end_date（后续三页按日期区间取对应数据）。
--
-- 目标库：bidb（脚本自带库名）
-- 执行说明（OceanBase / MySQL）：
--   - CREATE TABLE 使用 IF NOT EXISTS，可重复执行；
--   - OceanBase 不支持 ADD COLUMN IF NOT EXISTS，加列用 information_schema 守卫 + prepared statement；
--   - 菜单 INSERT ... WHERE NOT EXISTS 幂等。
--   - 本脚本只做结构变更，不预置业务数据。
-- ============================================================

-- ------------------------------------------------------------
-- 1) 品牌季节设定表
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS bidb.`OTB_brand_season` (
  id          BIGINT NOT NULL AUTO_INCREMENT,
  brand_code  VARCHAR(40)  NOT NULL DEFAULT '' COMMENT '品牌编码(brandid)',
  brand_name  VARCHAR(128) NOT NULL DEFAULT '' COMMENT '品牌名称',
  fiscal_year VARCHAR(20)  NOT NULL DEFAULT '' COMMENT '年(FY2027)',
  season_code VARCHAR(40)  NOT NULL DEFAULT '' COMMENT '季节标注值(Q1/S1/S2/AW 等，业务自定义)',
  season_year VARCHAR(60)  NOT NULL DEFAULT '' COMMENT '年季(年+季，如 2027Q1)',
  start_date  DATE NULL COMMENT '开始日期',
  end_date    DATE NULL COMMENT '结束日期',
  sort_no     INT NOT NULL DEFAULT 0,
  status      TINYINT NOT NULL DEFAULT 1,
  creator     VARCHAR(64) DEFAULT '',
  createtime  DATETIME DEFAULT CURRENT_TIMESTAMP,
  modifier    VARCHAR(64) DEFAULT '',
  modifytime  DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_otb_brand_season (brand_code, fiscal_year, season_code),
  KEY idx_otb_brand_season_fy (fiscal_year, brand_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='OTB品牌季节设定';

-- ------------------------------------------------------------
-- 2) 商品企划加 season 列（引入季节）
-- ------------------------------------------------------------
SET @has_season := (
  SELECT COUNT(*) FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA='bidb' AND LOWER(TABLE_NAME)=LOWER('OTB_merchandise_plan')
    AND LOWER(COLUMN_NAME)=LOWER('season')
);
SET @sql_season := IF(@has_season=0,
  'ALTER TABLE bidb.`OTB_merchandise_plan` ADD COLUMN season VARCHAR(40) NOT NULL DEFAULT '''' COMMENT ''引入季节(如 2027Q1)'' AFTER brand',
  'SELECT 1');
PREPARE stmt_season FROM @sql_season; EXECUTE stmt_season; DEALLOCATE PREPARE stmt_season;

-- ------------------------------------------------------------
-- 3) 菜单：品牌季节设定（基本设定组，排序 11）
-- ------------------------------------------------------------
INSERT INTO bidb.ops_menu
  (menu_code, menu_name, menu_name_en, path, icon, group_code, group_name,
   group_name_en, group_sort, sort_no, status, created_time, updated_time)
SELECT '/otb/otb_brand_season', '品牌季节设定', 'Brand Season', '/otb/otb_brand_season', 'Calendar',
       'otb-basic-group', '基本设定', 'Basic Settings', 1, 11, 1, NOW(), NOW()
WHERE NOT EXISTS (SELECT 1 FROM bidb.ops_menu m WHERE m.menu_code = '/otb/otb_brand_season');

-- 核对（只读）
-- SHOW COLUMNS FROM bidb.OTB_brand_season;
-- SHOW COLUMNS FROM bidb.OTB_merchandise_plan LIKE 'season';
-- SELECT menu_code, menu_name, path, group_code, sort_no FROM bidb.ops_menu WHERE menu_code='/otb/otb_brand_season';
