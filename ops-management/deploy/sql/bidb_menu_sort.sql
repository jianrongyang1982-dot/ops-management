-- ============================================================
-- 运营管理系统 - 菜单分组排序调整脚本
-- 目标库：bidb
-- 原则：业务优先、系统靠后
-- 排序字段：ops_menu.group_sort（分组顺序）、sort_no（组内顺序，本次不动）
--
-- 新分组顺序：
--   0    首页
--   10   主数据
--   20   集装箱
--   30   OTB设定
--   40   OTB与商品补货
--   50   绩效
--   60   报表
--   70   运输管理
--   80   现场服务工单
--   90   系统报障
--   100  通知公告
--   110  系统管理
--
-- 执行方式：用 bidb 库执行权限手工执行本脚本（幂等，可重复执行）
-- ============================================================

UPDATE bidb.ops_menu SET group_sort = 0   WHERE group_code = 'home';
UPDATE bidb.ops_menu SET group_sort = 10  WHERE group_code = 'master-group';
UPDATE bidb.ops_menu SET group_sort = 20  WHERE group_code = 'container-group';
UPDATE bidb.ops_menu SET group_sort = 30  WHERE group_code = 'bu-group';
UPDATE bidb.ops_menu SET group_sort = 40  WHERE group_code = 'otb-group';
UPDATE bidb.ops_menu SET group_sort = 50  WHERE group_code = 'performance-group';
UPDATE bidb.ops_menu SET group_sort = 60  WHERE group_code = 'report-group';
UPDATE bidb.ops_menu SET group_sort = 70  WHERE group_code = 'tms-group';
UPDATE bidb.ops_menu SET group_sort = 80  WHERE group_code = 'wo-group';
UPDATE bidb.ops_menu SET group_sort = 90  WHERE group_code = 'issue-group';
UPDATE bidb.ops_menu SET group_sort = 100 WHERE group_code = 'notice-group';
UPDATE bidb.ops_menu SET group_sort = 110 WHERE group_code = 'system-group';

-- 验证（按新顺序展示全部分组与菜单）：
-- SELECT group_sort, group_code, group_name, sort_no, menu_code, menu_name
-- FROM bidb.ops_menu ORDER BY group_sort, sort_no, id;
