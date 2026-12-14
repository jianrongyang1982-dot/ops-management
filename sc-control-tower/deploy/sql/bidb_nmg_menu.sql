-- ============================================================
-- 非商品模块菜单（v7.0-fix）：独立「物料管理」组 + 3 级菜单
-- 目标库：bidb  |  执行方式：由项目方手工执行（助手不执行任何写库）
-- 结构：物料管理(nmg-group) → 子菜单(nmg-basic/apply/warehouse/dashboard) → 21 菜单项
--
-- ⚠️ 关键说明（v7.0-fix 修正）：
--   系统三级菜单能力【早已内置】，无需新增列、无需改后端/前端。
--   - 后端 menu_service._tree_from() 按 group_code + parent_code 组装成树：
--       第 1 级 = group_code（虚拟分组）
--       第 2 级 = parent_code 为空的菜单（即 4 个子菜单）
--       第 3 级 = parent_code 指向某第 2 级菜单 menu_code 的行（即 21 个菜单项）
--     代码只读 parent_code + menu_level，【不使用 parent_id】。
--   - 前端 Home.vue 已用递归组件 <MenuNode> 渲染 N 级嵌套。
--   之前菜单平铺乱序的真正原因：本组 25 行 parent_code 全为空串 + 叶子 sort_no 撞号。
--   本脚本只做两件事：① 正确回填 parent_code / menu_level；② 修正 sort_no。
--   bidb.ops_menu 的 parent_code(varchar) / menu_level(tinyint) 列已存在（生产库实测）。
-- ============================================================

-- ---------- 0) 列保险（生产库已存在，仅在缺失的开发/测试库补齐；幂等） ----------
SET @c1 := (SELECT COUNT(*) FROM information_schema.columns
           WHERE table_schema='bidb' AND table_name='ops_menu' AND column_name='parent_code');
SET @d1 := IF(@c1=0,
  'ALTER TABLE bidb.ops_menu ADD COLUMN parent_code VARCHAR(64) NULL DEFAULT NULL COMMENT ''父菜单编码（空=组下一级）''',
  'SELECT 1');
PREPARE s1 FROM @d1; EXECUTE s1; DEALLOCATE PREPARE s1;

SET @c2 := (SELECT COUNT(*) FROM information_schema.columns
           WHERE table_schema='bidb' AND table_name='ops_menu' AND column_name='menu_level');
SET @d2 := IF(@c2=0,
  'ALTER TABLE bidb.ops_menu ADD COLUMN menu_level TINYINT NULL DEFAULT 2 COMMENT ''菜单层级（2=子菜单 3=菜单项）''',
  'SELECT 1');
PREPARE s2 FROM @d2; EXECUTE s2; DEALLOCATE PREPARE s2;

-- ---------- 1) 二级子菜单（4 个，parent_code=''，menu_level=2，挂在物料管理组下） ----------
INSERT INTO bidb.ops_menu
  (menu_code, menu_name, menu_name_en, path, icon,
   group_code, group_name, group_name_en, group_sort, sort_no, parent_code, menu_level, status, created_time, updated_time)
VALUES
  ('nmg-basic','基础配置','Basic Config','/nmg/basic','Setting','nmg-group','物料管理','Material Management',95,1,'',2,1,NOW(),NOW()),
  ('nmg-apply','业务办理','Business Handling','/nmg/apply','Document','nmg-group','物料管理','Material Management',95,2,'',2,1,NOW(),NOW()),
  ('nmg-warehouse','仓库与库存','Warehouse & Inventory','/nmg/warehouse','Box','nmg-group','物料管理','Material Management',95,3,'',2,1,NOW(),NOW()),
  ('nmg-dashboard','管理看板','Dashboard','/nmg/dashboard','DataBoard','nmg-group','物料管理','Material Management',95,4,'',2,1,NOW(),NOW())
ON DUPLICATE KEY UPDATE
  menu_name=VALUES(menu_name), menu_name_en=VALUES(menu_name_en), path=VALUES(path), icon=VALUES(icon),
  group_code=VALUES(group_code), group_name=VALUES(group_name), group_name_en=VALUES(group_name_en),
  group_sort=VALUES(group_sort), sort_no=VALUES(sort_no),
  parent_code='', menu_level=2, status=1, updated_time=NOW();

-- ---------- 2) 三级菜单项（21 个，parent_code 指向所属子菜单，menu_level=3） ----------
-- sort_no：在各子菜单内从 1 连续编号（决定同一子菜单下菜单项的显示顺序）
INSERT INTO bidb.ops_menu
  (menu_code, menu_name, menu_name_en, path, icon,
   group_code, group_name, group_name_en, group_sort, sort_no, parent_code, menu_level, status, created_time, updated_time)
VALUES
  -- 基础配置 nmg-basic
  ('/nonmerch/category','物料分类','Material Category','/nonmerch/category','Folder','nmg-group','物料管理','Material Management',95,1,'nmg-basic',3,1,NOW(),NOW()),
  ('/nonmerch/item','物料主数据','Material Master','/nonmerch/item','Goods','nmg-group','物料管理','Material Management',95,2,'nmg-basic',3,1,NOW(),NOW()),
  ('/nonmerch/label','分类与标签','Category & Label','/nonmerch/label','PriceTag','nmg-group','物料管理','Material Management',95,3,'nmg-basic',3,1,NOW(),NOW()),
  ('/nonmerch/settings','参数配置','Settings','/nonmerch/settings','Setting','nmg-group','物料管理','Material Management',95,4,'nmg-basic',3,1,NOW(),NOW()),
  -- 业务办理 nmg-apply
  ('/nonmerch/deposit','物料暂存申请','Material Deposit','/nonmerch/deposit','Box','nmg-group','物料管理','Material Management',95,1,'nmg-apply',3,1,NOW(),NOW()),
  ('/nonmerch/issue','物料领用申请','Material Issue','/nonmerch/issue','Document','nmg-group','物料管理','Material Management',95,2,'nmg-apply',3,1,NOW(),NOW()),
  ('/nonmerch/scrap','物料报废申请','Material Scrap','/nonmerch/scrap','RefreshLeft','nmg-group','物料管理','Material Management',95,3,'nmg-apply',3,1,NOW(),NOW()),
  ('/nonmerch/my','我的申请','My Applications','/nonmerch/my','Tickets','nmg-group','物料管理','Material Management',95,4,'nmg-apply',3,1,NOW(),NOW()),
  ('/nonmerch/task','派单调度','Dispatch','/nonmerch/task','Van','nmg-group','物料管理','Material Management',95,5,'nmg-apply',3,1,NOW(),NOW()),
  ('/nonmerch/task-track','任务跟踪','Task Tracking','/nonmerch/task-track','Search','nmg-group','物料管理','Material Management',95,6,'nmg-apply',3,1,NOW(),NOW()),
  ('/nonmerch/handover','承运交接','Carrier Handover','/nonmerch/handover','Guide','nmg-group','物料管理','Material Management',95,7,'nmg-apply',3,1,NOW(),NOW()),
  ('/nonmerch/install','安装验收','Install & Accept','/nonmerch/install','Tools','nmg-group','物料管理','Material Management',95,8,'nmg-apply',3,1,NOW(),NOW()),
  -- 仓库与库存 nmg-warehouse
  ('/nonmerch/receive','收货验收','Receive Inspection','/nonmerch/receive','Box','nmg-group','物料管理','Material Management',95,1,'nmg-warehouse',3,1,NOW(),NOW()),
  ('/nonmerch/pallet','托盘绑定','Pallet Binding','/nonmerch/pallet','Grid','nmg-group','物料管理','Material Management',95,2,'nmg-warehouse',3,1,NOW(),NOW()),
  ('/nonmerch/putaway','上架作业','Putaway','/nonmerch/putaway','Grid','nmg-group','物料管理','Material Management',95,3,'nmg-warehouse',3,1,NOW(),NOW()),
  ('/nonmerch/outbound','出库拣货','Outbound Pick','/nonmerch/outbound','ShoppingCart','nmg-group','物料管理','Material Management',95,4,'nmg-warehouse',3,1,NOW(),NOW()),
  ('/nonmerch/stock','库存台账','Stock Ledger','/nonmerch/stock','DataBoard','nmg-group','物料管理','Material Management',95,5,'nmg-warehouse',3,1,NOW(),NOW()),
  ('/nonmerch/store-stock','在店在用','In-store Stock','/nonmerch/store-stock','Shop','nmg-group','物料管理','Material Management',95,6,'nmg-warehouse',3,1,NOW(),NOW()),
  ('/nonmerch/scrap-approve','报废审批与执行','Scrap Approve & Execute','/nonmerch/scrap-approve','RefreshLeft','nmg-group','物料管理','Material Management',95,7,'nmg-warehouse',3,1,NOW(),NOW()),
  ('/nonmerch/review','期限与复查','Expiry & Review','/nonmerch/review','Timer','nmg-group','物料管理','Material Management',95,8,'nmg-warehouse',3,1,NOW(),NOW()),
  -- 管理看板 nmg-dashboard
  ('/nonmerch/dashboard','非商品看板','Non-merchandise Dashboard','/nonmerch/dashboard','DataBoard','nmg-group','物料管理','Material Management',95,1,'nmg-dashboard',3,1,NOW(),NOW())
ON DUPLICATE KEY UPDATE
  menu_name=VALUES(menu_name), menu_name_en=VALUES(menu_name_en), path=VALUES(path), icon=VALUES(icon),
  group_code=VALUES(group_code), group_name=VALUES(group_name), group_name_en=VALUES(group_name_en),
  group_sort=VALUES(group_sort), sort_no=VALUES(sort_no),
  parent_code=VALUES(parent_code), menu_level=VALUES(menu_level), status=1, updated_time=NOW();

-- ---------- 3) 回填父子关系（幂等兜底：即使第 2 段未生效也在此按 menu_code 重设） ----------
-- 修正历史脏数据：本组其它行若 parent_code 为空且不属于 4 个子菜单，一并归位；子菜单 parent_code 复位为 ''。
UPDATE bidb.ops_menu SET parent_code='nmg-basic',     menu_level=3, updated_time=NOW()
 WHERE menu_code IN ('/nonmerch/category','/nonmerch/item','/nonmerch/label','/nonmerch/settings');
UPDATE bidb.ops_menu SET parent_code='nmg-apply',     menu_level=3, updated_time=NOW()
 WHERE menu_code IN ('/nonmerch/deposit','/nonmerch/issue','/nonmerch/scrap','/nonmerch/my','/nonmerch/task','/nonmerch/task-track','/nonmerch/handover','/nonmerch/install');
UPDATE bidb.ops_menu SET parent_code='nmg-warehouse', menu_level=3, updated_time=NOW()
 WHERE menu_code IN ('/nonmerch/receive','/nonmerch/pallet','/nonmerch/putaway','/nonmerch/outbound','/nonmerch/stock','/nonmerch/store-stock','/nonmerch/scrap-approve','/nonmerch/review');
UPDATE bidb.ops_menu SET parent_code='nmg-dashboard', menu_level=3, updated_time=NOW()
 WHERE menu_code IN ('/nonmerch/dashboard');
-- 4 个子菜单本身复位为第 2 级
UPDATE bidb.ops_menu SET parent_code='', menu_level=2, updated_time=NOW()
 WHERE menu_code IN ('nmg-basic','nmg-apply','nmg-warehouse','nmg-dashboard');

-- ---------- 4) 校验（只读）：应按 parent_code 组出 1 组 → 4 子菜单 → 21 菜单项 ----------
-- SELECT p.menu_code AS sub_code, p.menu_name AS sub_name, p.sort_no AS sub_sort,
--        c.menu_code AS leaf_code, c.menu_name AS leaf_name, c.sort_no AS leaf_sort,
--        c.parent_code AS leaf_parent, c.menu_level AS leaf_lvl
--   FROM bidb.ops_menu p
--   LEFT JOIN bidb.ops_menu c ON c.parent_code = p.menu_code
--  WHERE p.group_code='nmg-group' AND p.parent_code=''
--  ORDER BY p.sort_no, c.sort_no, c.menu_code;
--
-- 另：期望每行 parent_code 正确（子菜单为空、21 叶子分别指向 4 个子菜单）：
-- SELECT menu_code, menu_name, sort_no, parent_code, menu_level
--   FROM bidb.ops_menu WHERE group_code='nmg-group' ORDER BY parent_code, sort_no;

-- ---------- 5) 授权提示 ----------
-- 系统管理员(ops_role.is_admin=1)与“无任何角色”用户默认可见全部菜单；
-- 其它角色需在“菜单权限”页或按 ops_role_menu 授权后才可见本模块菜单，例如：
-- INSERT IGNORE INTO bidb.ops_role_menu(role_code, menu_code, created_time)
--   SELECT 'NMG_ADMIN', menu_code, NOW() FROM bidb.ops_menu WHERE group_code='nmg-group';

-- ---------- 6) 回滚参考 ----------
-- DELETE FROM bidb.ops_menu WHERE group_code='nmg-group';
