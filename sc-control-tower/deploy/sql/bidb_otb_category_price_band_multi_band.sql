-- ============================================================
-- 升级：类别价格带设定 —— 支持「一个小类配置多个价格带（每个价格带独立均价）」
-- 目标库：bidb（脚本需 DBA / 有 bidb 权限的用户手工执行）
--
-- 变更内容：
--   1) 新增列 band_seq：同一小类下价格带的排序序号（0,1,2…）
--   2) 调整唯一键：由 (fiscal_year,bu_code,brand,category_id,subsub_id)
--      改为 (fiscal_year,bu_code,brand,category_id,subsub_id,band_seq)
--      —— 允许同一个小类存多行（每行一个价格带 + 一个均价）
--
-- 示例（升级后一个小类可维护多行）：
--   小类 收纳配件：0-10/9.9、20-30/29.9、40-50/49.9
--
-- 注意：OceanBase 不支持 ADD COLUMN IF NOT EXISTS / DROP INDEX IF EXISTS；
--       重复执行会报「Duplicate column / Can't DROP」——可忽略，说明已升级。
--       执行前可先查：SHOW COLUMNS FROM bidb.OTB_category_price_band;
-- ============================================================

-- 1) 新增价格带序号列
ALTER TABLE bidb.`OTB_category_price_band`
  ADD COLUMN band_seq INT NOT NULL DEFAULT 0 COMMENT '价格带序号(同一小类内排序)' AFTER band;

-- 2) 调整唯一键：加入 band_seq，允许同一小类多行
ALTER TABLE bidb.`OTB_category_price_band`
  DROP INDEX uk_otb_price_band,
  ADD UNIQUE KEY uk_otb_price_band (fiscal_year, bu_code, brand, category_id, subsub_id, band_seq);

-- 验证：
-- SHOW COLUMNS FROM bidb.OTB_category_price_band;
-- SHOW INDEX  FROM bidb.OTB_category_price_band;
