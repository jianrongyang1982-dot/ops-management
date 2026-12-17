-- ============================================================================
-- 删除「物流绩效」旧菜单组 performance-group（绩效系数 / 员工绩效）
-- ----------------------------------------------------------------------------
-- 背景：系统内存在两个同名「物流绩效」分组，容易混淆：
--   * performance-group（本脚本删除）—— 旧模块，仅 2 条菜单：
--         /performance/coefficients  绩效系数
--         /performance/employee      员工绩效
--   * whperf-group（务必保留）—— 仓库计效正式模块，共 15 条 /whperf/* 菜单
--     （计效配置、岗位级别、岗位系数、BU仓库、班组、月度绩效池、考勤、
--       工作量、工资计算、工资确认、工资明细、汇总、审核等）
--
-- 影响范围（只读排查结论，2026-12-17）：
--   * ops_menu：performance-group 共 2 行（id=4、5）
--   * ops_role_menu：仅 ADMIN 持有这 2 个菜单（2 行）
--   * ops_user_favorite：这 2 个 menu_code 无收藏记录（0 行，执行仍保留幂等）
--
-- 执行方式：由用户手动执行（数据库变更不代执行）。执行前建议先备份上述三张表。
-- ============================================================================

-- 1) 角色授权
DELETE FROM bidb.ops_role_menu
 WHERE menu_code IN ('/performance/coefficients', '/performance/employee');

-- 2) 用户收藏（幂等，当前无数据）
DELETE FROM bidb.ops_user_favorite
 WHERE menu_code IN ('/performance/coefficients', '/performance/employee');

-- 3) 菜单本体
DELETE FROM bidb.ops_menu
 WHERE group_code = 'performance-group'
   AND menu_code IN ('/performance/coefficients', '/performance/employee');
