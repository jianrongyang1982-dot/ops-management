-- ============================================================
-- 运营管理系统 - 菜单排序（分组顺序 + 组内顺序）
-- 目标库：bidb
-- 原则：按业务链路排列 —— 基础数据 → 订单 → 物流 → 库存 → OTB → 补货 → 报表 → 绩效 → 辅助 → 系统
-- 字段：ops_menu.group_sort（分组顺序）、sort_no（组内顺序）
--
-- 最终顺序：
--   0    首页
--   10   主数据          机构 → 类别 → 品牌 → 商品 → 存货地
--   20   订单管理        订货单查询
--   30   集装箱          跟踪 → 看板
--   40   库存管理        库存 → 在途 → 三级账 → 呆滞 → 品类
--   50   OTB设定         BU定义 → BU-品牌 → 品牌-品类 → 月度销售曲线
--   60   OTB与商品补货    OTB看板 → 品类Sale Mix → 品牌汇总 → 商品订货补货
--   70   报表管理        订货通知单 → 集装箱验收 → 出货通知单 → 配送单
--                        → 返配通知单 → 返配跟踪 → 商品跟踪（单据流转顺序）
--   80   绩效            绩效系数 → 员工绩效
--   90   系统报障        我的报障 → 我处理的 → IT监控台 → 角色配置
--   100  通知公告        发布通知 → 通知管理 → 通知列表
--   110  系统管理        登录日志 → 在线人员 → 修改密码 → 菜单权限 → 接口管理 → 公告管理(停用)
--
-- 本脚本幂等，可重复执行。
-- 执行方式：用 bidb 库执行权限手工执行
--
-- 【回滚参考】本次调整前的原值（2026-12-03）：
--   分组 group_sort：home=0, master=10, order=15, container=20, bu=30,
--                   otb=40, performance=50, inventory=55, report=60,
--                   issue=90, notice=100, system=110
--   组内 sort_no（仅以下两处与现不同）：
--     /issue/monitor = 2（现 3）      /issue/assigned = 3（现 2）
--     /system/api-manage = 7（现 5）  /system/announcement = 6（现 6，未变）
--   其余菜单 sort_no 未变。
-- ============================================================

-- ------------------------------------------------------------
-- 一、分组顺序
-- ------------------------------------------------------------
UPDATE bidb.ops_menu SET group_sort = 0   WHERE group_code = 'home';
UPDATE bidb.ops_menu SET group_sort = 10  WHERE group_code = 'master-group';
UPDATE bidb.ops_menu SET group_sort = 20  WHERE group_code = 'order-group';
UPDATE bidb.ops_menu SET group_sort = 30  WHERE group_code = 'container-group';
UPDATE bidb.ops_menu SET group_sort = 40  WHERE group_code = 'inventory-group';
UPDATE bidb.ops_menu SET group_sort = 50  WHERE group_code = 'bu-group';
UPDATE bidb.ops_menu SET group_sort = 60  WHERE group_code = 'otb-group';
UPDATE bidb.ops_menu SET group_sort = 70  WHERE group_code = 'report-group';
UPDATE bidb.ops_menu SET group_sort = 80  WHERE group_code = 'performance-group';
UPDATE bidb.ops_menu SET group_sort = 90  WHERE group_code = 'issue-group';
UPDATE bidb.ops_menu SET group_sort = 100 WHERE group_code = 'notice-group';
UPDATE bidb.ops_menu SET group_sort = 110 WHERE group_code = 'system-group';

-- ------------------------------------------------------------
-- 二、组内顺序（按 menu_code 精确设置）
-- ------------------------------------------------------------

-- 主数据
UPDATE bidb.ops_menu SET sort_no = 1 WHERE menu_code = '/master/shop';
UPDATE bidb.ops_menu SET sort_no = 2 WHERE menu_code = '/master/category';
UPDATE bidb.ops_menu SET sort_no = 3 WHERE menu_code = '/master/brand';
UPDATE bidb.ops_menu SET sort_no = 4 WHERE menu_code = '/master/goods';
UPDATE bidb.ops_menu SET sort_no = 5 WHERE menu_code = '/master/place';

-- 订单管理
UPDATE bidb.ops_menu SET sort_no = 1 WHERE menu_code = '/order/purchase-query';

-- 集装箱
UPDATE bidb.ops_menu SET sort_no = 1 WHERE menu_code = '/container/list';
UPDATE bidb.ops_menu SET sort_no = 2 WHERE menu_code = '/container/dashboard';

-- 库存管理
UPDATE bidb.ops_menu SET sort_no = 1 WHERE menu_code = '/inventory/inventory';
UPDATE bidb.ops_menu SET sort_no = 2 WHERE menu_code = '/inventory/in-transit';
UPDATE bidb.ops_menu SET sort_no = 3 WHERE menu_code = '/inventory/inventory-ledger';
UPDATE bidb.ops_menu SET sort_no = 4 WHERE menu_code = '/inventory/slow-moving';
UPDATE bidb.ops_menu SET sort_no = 5 WHERE menu_code = '/inventory/category-inventory';

-- OTB设定
UPDATE bidb.ops_menu SET sort_no = 1 WHERE menu_code = '/bu/definition';
UPDATE bidb.ops_menu SET sort_no = 2 WHERE menu_code = '/bu/brand';
UPDATE bidb.ops_menu SET sort_no = 3 WHERE menu_code = '/otb/brand-category';
UPDATE bidb.ops_menu SET sort_no = 4 WHERE menu_code = '/otb/sales-curve';

-- OTB与商品补货
UPDATE bidb.ops_menu SET sort_no = 1 WHERE menu_code = '/otb/dashboard';
UPDATE bidb.ops_menu SET sort_no = 2 WHERE menu_code = '/otb/category';
UPDATE bidb.ops_menu SET sort_no = 3 WHERE menu_code = '/otb/brand';
UPDATE bidb.ops_menu SET sort_no = 4 WHERE menu_code = '/otb/replenishment';

-- 报表管理（单据流转顺序）
UPDATE bidb.ops_menu SET sort_no = 1 WHERE menu_code = '/report/purchase-order';
UPDATE bidb.ops_menu SET sort_no = 2 WHERE menu_code = '/report/container-acceptance';
UPDATE bidb.ops_menu SET sort_no = 3 WHERE menu_code = '/report/shipping-notice';
UPDATE bidb.ops_menu SET sort_no = 4 WHERE menu_code = '/report/delivery-note';
UPDATE bidb.ops_menu SET sort_no = 5 WHERE menu_code = '/report/return-notice';
UPDATE bidb.ops_menu SET sort_no = 6 WHERE menu_code = '/report/return-tracking';
UPDATE bidb.ops_menu SET sort_no = 7 WHERE menu_code = '/report/product-tracking';

-- 绩效
UPDATE bidb.ops_menu SET sort_no = 1 WHERE menu_code = '/performance/coefficients';
UPDATE bidb.ops_menu SET sort_no = 2 WHERE menu_code = '/performance/employee';

-- 系统报障（个人 → 处理 → 管理 → 配置）
UPDATE bidb.ops_menu SET sort_no = 1 WHERE menu_code = '/issue/my';
UPDATE bidb.ops_menu SET sort_no = 2 WHERE menu_code = '/issue/assigned';
UPDATE bidb.ops_menu SET sort_no = 3 WHERE menu_code = '/issue/monitor';
UPDATE bidb.ops_menu SET sort_no = 4 WHERE menu_code = '/issue/roles';

-- 通知公告
UPDATE bidb.ops_menu SET sort_no = 1 WHERE menu_code = '/notice/publish';
UPDATE bidb.ops_menu SET sort_no = 2 WHERE menu_code = '/notice/manage';
UPDATE bidb.ops_menu SET sort_no = 3 WHERE menu_code = '/notice/list';

-- 系统管理（消除原 1,2,3,4,6,7 断号，停用项置末）
UPDATE bidb.ops_menu SET sort_no = 1 WHERE menu_code = '/system/login-log';
UPDATE bidb.ops_menu SET sort_no = 2 WHERE menu_code = '/system/online-users';
UPDATE bidb.ops_menu SET sort_no = 3 WHERE menu_code = '/system/change-password';
UPDATE bidb.ops_menu SET sort_no = 4 WHERE menu_code = '/system/permission';
UPDATE bidb.ops_menu SET sort_no = 5 WHERE menu_code = '/system/api-manage';
UPDATE bidb.ops_menu SET sort_no = 6 WHERE menu_code = '/system/announcement';

-- 验证：
-- SELECT group_sort, group_code, group_name, sort_no, menu_code, menu_name, status
--   FROM bidb.ops_menu ORDER BY group_sort, sort_no, id;
