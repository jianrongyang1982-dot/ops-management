-- ============================================================
-- MMS 2027 OTB 编制系统 · 品类「新品默认比例」增量脚本
-- 目标库：bidb（与既有 OTB 模块一致，代码中以 bidb.表名 全限定访问）
-- 用途：为品类汇总表 bidb.category_summary 增加「新品默认比例」列 new_ratio（百分比 0–100），
--       在「品类」页维护；采购分解「生成采购目标」时，若未手工指定新品比例，
--       则按品类引用该默认值作为表 A 新品比例初值（表 B 老品比例 = 100 − 新品比例）。
-- 执行方式：用 bidb 库执行权限由项目方手工执行（可重复执行，幂等）
-- 对应文档：docs/MMS2027_OTB_十菜单系统开发文档.md（§3.3 / §11.3 / §11.6）
-- 说明：默认 30.00（即 30%）；只加字段，不改写任何已有品类数据（历史行自动取默认 30%）。
-- ============================================================

-- new_ratio：新品默认比例（%，0–100）
SET @ddl := (
  SELECT IF(COUNT(*) = 0,
    'ALTER TABLE bidb.category_summary ADD COLUMN new_ratio DECIMAL(6,2) NOT NULL DEFAULT 30.00 COMMENT ''新品默认比例(%) 0-100，采购分解生成时引用'' AFTER cost_rate',
    'SELECT 1')
  FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA = 'bidb'
    AND TABLE_NAME = 'category_summary'
    AND COLUMN_NAME = 'new_ratio'
);
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- 说明：
-- 1. 本脚本只加 1 个列，不改写任何已有品类数据；历史行 new_ratio 自动取默认 30.00；
-- 2. 采购分解「生成采购目标」时按品类引用该比例作为新品比例初值；
-- 3. 表 A 仍可逐季手工调整新品比例，调整后表 B 老品比例 = 100 − 新品比例；
-- 4. 脚本需在后端升级前执行，否则涉及默认比例的接口/保存会因缺列报 1054（后端已做缺列降级，未执行时按 30% 兜底）。
