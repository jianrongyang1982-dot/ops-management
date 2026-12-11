-- ============================================================
-- MMS 2027 OTB · 基本设定组内排序调整
-- 目标库：bidb
-- 需求：把「BU定义」放在「业务财年」前面
--   /bu/definition                     sort_no = 1
--   /otb/otb_business_fiscal_year       sort_no = 2
--   （其余「基本设定」项 sort_no 3–11 不变）
-- 说明：仅调整组内顺序，不改分组、不改菜单路径、不改名称。
--       ops_menu 的 idx_group(group_code, sort_no) 为非唯一索引，逐条 UPDATE 安全。
-- 幂等，可重复执行。
-- ============================================================

-- 先把两项挪到暂存区，避免任何排序约束/瞬时冲突
UPDATE bidb.ops_menu SET sort_no = 91, updated_time = NOW()
 WHERE menu_code = '/bu/definition' AND group_code = 'otb-basic-group';

UPDATE bidb.ops_menu SET sort_no = 92, updated_time = NOW()
 WHERE menu_code = '/otb/otb_business_fiscal_year' AND group_code = 'otb-basic-group';

-- 再落最终顺序：BU定义=1，业务财年=2
UPDATE bidb.ops_menu SET sort_no = 1, updated_time = NOW()
 WHERE menu_code = '/bu/definition' AND group_code = 'otb-basic-group';

UPDATE bidb.ops_menu SET sort_no = 2, updated_time = NOW()
 WHERE menu_code = '/otb/otb_business_fiscal_year' AND group_code = 'otb-basic-group';

-- 验证（执行后应看到 BU定义=1、业务财年=2）：
-- SELECT sort_no, menu_code, menu_name FROM bidb.ops_menu
--  WHERE group_code = 'otb-basic-group' ORDER BY sort_no;
