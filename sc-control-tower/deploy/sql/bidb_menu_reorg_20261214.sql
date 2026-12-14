-- ============================================================
-- 供应链控制塔 · 系统菜单重新整理（业务主线重整）
-- 目标库：bidb（表 bidb.ops_menu）
-- 日期：2026-12-14  v1
-- ------------------------------------------------------------
-- 原则：按业务链路重排一级分组顺序，把分散的 OTB 四个组
--       （基本设定/目标制定/目标分解/OTB与商品补货）归口相邻，
--       消除 group_sort 与组内 sort_no 断档，修正组内错位顺序。
--       **不新增、不删除任何菜单**；不改菜单路径（path）与归属分组；
--       停用菜单保持停用，仅挪到组末避免占用连续序号。
--
-- 分组顺序（group_sort）：
--   0 首页 → 10 主数据 → 20 基本设定 → 30 目标制定 → 40 目标分解
--   → 50 OTB与商品补货 → 60 订单管理 → 70 物流跟踪 → 80 库存管理
--   → 90 报表管理 → 100 绩效 → 110 系统报障 → 120 通知公告 → 130 系统管理
--
-- 组内顺序调整明细：
--   目标制定：销售目标制定(2→3) 与 门店销售查询(3→2) 互换，
--             恢复「门店目标 → 门店查询 → 国家目标 → 目标查询」口径；
--   OTB与商品补货：MMS采买目标 sort_no 9→5（消除 5~8 断档）；
--   系统管理：活动菜单连续重排为 1~11；公告管理/飞驼查询日志(停用) 归到 99/100。
--
-- 幂等：全部为绝对赋值 UPDATE，可重复执行。
-- 执行方式：用 bidb 库写权限手工执行。
--
-- 【回滚参考】整理前原值（2026-12-14 读取）：
--   group_sort：home=0, master-group=1, otb-basic-group=2, otb-target-group=3,
--     otb-split-group=4, order-group=20, container-group=30, inventory-group=40,
--     otb-group=60, report-group=70, performance-group=80, issue-group=90,
--     notice-group=100, system-group=110
--   sort_no（仅列将变更项）：
--     /otb/otb_sales_target=2, /otb/otb_shop_sales_query=3,
--     /otb/mms-target=9,
--     /system/api-manage=9, /system/announcement=10, /system/feituo-query-log=10,
--     /system/ocean-query-log=10, /system/air-query-log=11,
--     /system/personnel=12, /system/positions=13
-- ============================================================

-- ------------------------------------------------------------
-- 一、一级分组顺序（group_sort）
-- ------------------------------------------------------------
UPDATE bidb.ops_menu SET group_sort = 0,   updated_time = NOW() WHERE group_code = 'home';
UPDATE bidb.ops_menu SET group_sort = 10,  updated_time = NOW() WHERE group_code = 'master-group';
UPDATE bidb.ops_menu SET group_sort = 20,  updated_time = NOW() WHERE group_code = 'otb-basic-group';
UPDATE bidb.ops_menu SET group_sort = 30,  updated_time = NOW() WHERE group_code = 'otb-target-group';
UPDATE bidb.ops_menu SET group_sort = 40,  updated_time = NOW() WHERE group_code = 'otb-split-group';
UPDATE bidb.ops_menu SET group_sort = 50,  updated_time = NOW() WHERE group_code = 'otb-group';
UPDATE bidb.ops_menu SET group_sort = 60,  updated_time = NOW() WHERE group_code = 'order-group';
UPDATE bidb.ops_menu SET group_sort = 70,  updated_time = NOW() WHERE group_code = 'container-group';
UPDATE bidb.ops_menu SET group_sort = 80,  updated_time = NOW() WHERE group_code = 'inventory-group';
UPDATE bidb.ops_menu SET group_sort = 90,  updated_time = NOW() WHERE group_code = 'report-group';
UPDATE bidb.ops_menu SET group_sort = 100, updated_time = NOW() WHERE group_code = 'performance-group';
UPDATE bidb.ops_menu SET group_sort = 110, updated_time = NOW() WHERE group_code = 'issue-group';
UPDATE bidb.ops_menu SET group_sort = 120, updated_time = NOW() WHERE group_code = 'notice-group';
UPDATE bidb.ops_menu SET group_sort = 130, updated_time = NOW() WHERE group_code = 'system-group';

-- ------------------------------------------------------------
-- 二、组内顺序（sort_no）
-- ------------------------------------------------------------

-- 2.1 目标制定：门店销售查询(2) ↔ 销售目标制定(3)
UPDATE bidb.ops_menu SET sort_no = 1, updated_time = NOW() WHERE menu_code = '/otb/otb_shop_target';
UPDATE bidb.ops_menu SET sort_no = 2, updated_time = NOW() WHERE menu_code = '/otb/otb_shop_sales_query';
UPDATE bidb.ops_menu SET sort_no = 3, updated_time = NOW() WHERE menu_code = '/otb/otb_sales_target';
UPDATE bidb.ops_menu SET sort_no = 4, updated_time = NOW() WHERE menu_code = '/otb/otb_sales_target_query';

-- 2.2 OTB与商品补货：MMS采买目标 9 → 5
UPDATE bidb.ops_menu SET sort_no = 1, updated_time = NOW() WHERE menu_code = '/otb/dashboard';
UPDATE bidb.ops_menu SET sort_no = 2, updated_time = NOW() WHERE menu_code = '/otb/category';
UPDATE bidb.ops_menu SET sort_no = 3, updated_time = NOW() WHERE menu_code = '/otb/brand';
UPDATE bidb.ops_menu SET sort_no = 4, updated_time = NOW() WHERE menu_code = '/otb/replenishment';
UPDATE bidb.ops_menu SET sort_no = 5, updated_time = NOW() WHERE menu_code = '/otb/mms-target';

-- 2.3 系统管理：活动菜单连续重排 1~11；停用菜单归到 99/100
UPDATE bidb.ops_menu SET sort_no = 1,  updated_time = NOW() WHERE menu_code = '/system/login-log';
UPDATE bidb.ops_menu SET sort_no = 2,  updated_time = NOW() WHERE menu_code = '/system/online-users';
UPDATE bidb.ops_menu SET sort_no = 3,  updated_time = NOW() WHERE menu_code = '/system/change-password';
UPDATE bidb.ops_menu SET sort_no = 4,  updated_time = NOW() WHERE menu_code = '/system/permission';
UPDATE bidb.ops_menu SET sort_no = 5,  updated_time = NOW() WHERE menu_code = '/system/data-permission';
UPDATE bidb.ops_menu SET sort_no = 6,  updated_time = NOW() WHERE menu_code = '/system/menu-config';
UPDATE bidb.ops_menu SET sort_no = 7,  updated_time = NOW() WHERE menu_code = '/system/api-manage';
UPDATE bidb.ops_menu SET sort_no = 8,  updated_time = NOW() WHERE menu_code = '/system/ocean-query-log';
UPDATE bidb.ops_menu SET sort_no = 9,  updated_time = NOW() WHERE menu_code = '/system/air-query-log';
UPDATE bidb.ops_menu SET sort_no = 10, updated_time = NOW() WHERE menu_code = '/system/personnel';
UPDATE bidb.ops_menu SET sort_no = 11, updated_time = NOW() WHERE menu_code = '/system/positions';
UPDATE bidb.ops_menu SET sort_no = 99, updated_time = NOW() WHERE menu_code = '/system/announcement';   -- 停用
UPDATE bidb.ops_menu SET sort_no = 100,updated_time = NOW() WHERE menu_code = '/system/feituo-query-log'; -- 停用

-- ------------------------------------------------------------
-- 三、核对（执行后可选查询）
-- ------------------------------------------------------------
-- SELECT group_sort, group_code, group_name, sort_no, menu_code, menu_name, status
--   FROM bidb.ops_menu ORDER BY group_sort, sort_no, id;
