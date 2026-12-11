-- ============================================================
-- 数据权限管理（人员 → 品类 / 品牌）
-- 目标库：bidb（脚本内已带库名，可直接整段执行）
--
-- 背景：
--   原「品类人员」菜单（/otb/otb_category_owner）是按「财年 + BU + 人员」维护的
--   OTB 业务配置，不属于系统级权限。现按需求改为系统级「数据权限管理」：
--     1) 人员 ↔ 品类  授权（bidb.ops_user_category）
--     2) 人员 ↔ 品牌  授权（bidb.ops_user_brand）
--   授权范围全局，不分财年、不分 BU。
--
-- 变更：
--   1. 新建两张授权表（幂等）
--   2. 系统管理组新增菜单「数据权限管理」/system/data-permission（幂等）
--   3. 停用旧菜单「品类人员」，并重排系统管理组内顺序
--   4. ADMIN 角色授权新菜单
--   5. 可选：把 OTB_category_owner 的既有授权迁移到新表（按人员+品类去重）
--
-- 本脚本可重复执行。
-- ============================================================

-- ------------------------------------------------------------
-- 1) 授权表
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS bidb.ops_user_category (
  id               BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
  usercode         VARCHAR(50)  NOT NULL COMMENT '员工账号（ucsdb.account.usercode）',
  accountname      VARCHAR(100) DEFAULT NULL COMMENT '员工姓名（冗余，便于列表展示）',
  categoryid       VARCHAR(50)  NOT NULL COMMENT '品类编码（mdmbasedb.category.categoryid）',
  category_name    VARCHAR(200) DEFAULT NULL COMMENT '品类中文名',
  category_name_en VARCHAR(200) DEFAULT NULL COMMENT '品类英文名',
  status           TINYINT      DEFAULT 1 COMMENT '1=有效 0=停用',
  creator          VARCHAR(50)  DEFAULT NULL COMMENT '创建人',
  createtime       TIMESTAMP    DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  modifier         VARCHAR(50)  DEFAULT NULL COMMENT '修改人',
  modifytime       TIMESTAMP    DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '修改时间',
  PRIMARY KEY (id),
  UNIQUE KEY uk_user_category (usercode, categoryid),
  KEY idx_uc_category (categoryid)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='数据权限-人员品类授权';

CREATE TABLE IF NOT EXISTS bidb.ops_user_brand (
  id          BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
  usercode    VARCHAR(50)  NOT NULL COMMENT '员工账号（ucsdb.account.usercode）',
  accountname VARCHAR(100) DEFAULT NULL COMMENT '员工姓名（冗余）',
  brandid     VARCHAR(64)  DEFAULT NULL COMMENT '品牌编码（mdmbasedb.brand.brandid）',
  brand_name  VARCHAR(128) NOT NULL COMMENT '品牌名称（mdmbasedb.brand.brandname）',
  brand_note  VARCHAR(64)  DEFAULT NULL COMMENT '品牌简称',
  status      TINYINT      DEFAULT 1 COMMENT '1=有效 0=停用',
  creator     VARCHAR(50)  DEFAULT NULL COMMENT '创建人',
  createtime  TIMESTAMP    DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  modifier    VARCHAR(50)  DEFAULT NULL COMMENT '修改人',
  modifytime  TIMESTAMP    DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '修改时间',
  PRIMARY KEY (id),
  UNIQUE KEY uk_user_brand (usercode, brand_name),
  KEY idx_ub_brand (brand_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='数据权限-人员品牌授权';

-- ------------------------------------------------------------
-- 2) 菜单：系统管理 → 数据权限管理
-- ------------------------------------------------------------
INSERT INTO bidb.ops_menu
  (menu_code, menu_name, menu_name_en, path, icon, group_code, group_name,
   group_name_en, group_sort, sort_no, status, created_time, updated_time)
SELECT '/system/data-permission', '数据权限管理', 'Data Permission',
       '/system/data-permission', 'Lock', 'system-group', '系统管理', 'System',
       110, 5, 1, NOW(), NOW()
FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM bidb.ops_menu WHERE menu_code = '/system/data-permission');

-- 已存在时只纠正分组/名称/排序，避免重复执行后位置漂移
UPDATE bidb.ops_menu
SET menu_name = '数据权限管理',
    menu_name_en = 'Data Permission',
    group_code = 'system-group',
    group_name = '系统管理',
    group_name_en = 'System',
    group_sort = 110,
    sort_no = 5,
    status = 1,
    updated_time = NOW()
WHERE menu_code = '/system/data-permission';

-- ------------------------------------------------------------
-- 3) 停用旧「品类人员」菜单，并重排系统管理组内顺序
--    （不删除菜单行，保留历史角色授权记录，可随时改回 status=1 恢复）
-- ------------------------------------------------------------
UPDATE bidb.ops_menu
SET status = 0, updated_time = NOW()
WHERE menu_code = '/otb/otb_category_owner';

UPDATE bidb.ops_menu SET sort_no = 1 WHERE menu_code = '/system/login-log';
UPDATE bidb.ops_menu SET sort_no = 2 WHERE menu_code = '/system/online-users';
UPDATE bidb.ops_menu SET sort_no = 3 WHERE menu_code = '/system/change-password';
UPDATE bidb.ops_menu SET sort_no = 4 WHERE menu_code = '/system/permission';
UPDATE bidb.ops_menu SET sort_no = 5 WHERE menu_code = '/system/data-permission';
UPDATE bidb.ops_menu SET sort_no = 6 WHERE menu_code = '/system/operation-log';
UPDATE bidb.ops_menu SET sort_no = 7 WHERE menu_code = '/system/log-manage';
UPDATE bidb.ops_menu SET sort_no = 8 WHERE menu_code = '/system/api-manage';
UPDATE bidb.ops_menu SET sort_no = 9 WHERE menu_code = '/system/announcement';

-- ------------------------------------------------------------
-- 4) ADMIN 授权
-- ------------------------------------------------------------
INSERT INTO bidb.ops_role_menu (role_code, menu_code, created_time)
SELECT 'ADMIN', '/system/data-permission', NOW() FROM DUAL
WHERE NOT EXISTS (
  SELECT 1 FROM bidb.ops_role_menu
  WHERE role_code = 'ADMIN' AND menu_code = '/system/data-permission'
);

-- ------------------------------------------------------------
-- 5) 可选：迁移既有「品类人员」授权（按 人员+品类 去重）
--    若希望从空白开始维护，跳过本段即可；
--    若本库还没有 OTB_category_owner 表（未部署 OTB 编制模块），也必须跳过本段。
-- ------------------------------------------------------------
INSERT INTO bidb.ops_user_category
  (usercode, accountname, categoryid, category_name, category_name_en, status, creator, createtime)
SELECT s.usercode, s.accountname, s.categoryid, s.category_name, s.category_name_en, 1, 'migrate', NOW()
FROM (
  SELECT usercode,
         MAX(accountname)      AS accountname,
         categoryid,
         MAX(category_name)    AS category_name,
         MAX(category_name_en) AS category_name_en
  FROM bidb.OTB_category_owner
  WHERE status = 1
  GROUP BY usercode, categoryid
) s
WHERE NOT EXISTS (
  SELECT 1 FROM bidb.ops_user_category t
  WHERE t.usercode = s.usercode AND t.categoryid = s.categoryid
);

-- ------------------------------------------------------------
-- 验证
-- ------------------------------------------------------------
-- SELECT group_sort, sort_no, menu_code, menu_name, status FROM bidb.ops_menu
--  WHERE group_code='system-group' ORDER BY sort_no, id;
-- SELECT usercode, COUNT(*) FROM bidb.ops_user_category GROUP BY usercode;
-- SELECT usercode, COUNT(*) FROM bidb.ops_user_brand GROUP BY usercode;
