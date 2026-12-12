-- ============================================================
-- 供应链控制塔 - 菜单组「主数据」移到最前面
-- 目标库：bidb（DBA / 用户手工执行，幂等，可重复执行）
--
-- 说明：
--   侧边栏菜单组按 bidb.ops_menu.group_sort 升序排列（前端过滤掉 home 组）。
--   本脚本仅调整 group_sort，不改菜单内容、不改业务表。
--   调整前顺序：基本设定(1) 目标制定(2) 目标分解(3) 主数据(10) 订单管理(20) ...
--   调整后顺序：主数据(1) 基本设定(2) 目标制定(3) 目标分解(4) 订单管理(20) ...
-- ============================================================

-- 先平移原 1/2/3 三组，避免与 master-group=1 冲突
UPDATE bidb.ops_menu SET group_sort = 2, updated_time = NOW() WHERE group_code = 'otb-basic-group';   -- 基本设定 1 → 2
UPDATE bidb.ops_menu SET group_sort = 3, updated_time = NOW() WHERE group_code = 'otb-target-group';  -- 目标制定 2 → 3
UPDATE bidb.ops_menu SET group_sort = 4, updated_time = NOW() WHERE group_code = 'otb-split-group';   -- 目标分解 3 → 4
-- 主数据移到最前
UPDATE bidb.ops_menu SET group_sort = 1, updated_time = NOW() WHERE group_code = 'master-group';      -- 主数据 10 → 1

-- 验证（按 group_sort 升序应看到 主数据 在最前）：
-- SELECT group_sort, group_code, group_name, MIN(sort_no) mn, COUNT(*) c
--   FROM bidb.ops_menu GROUP BY group_sort, group_code, group_name
--   ORDER BY group_sort, group_code;
