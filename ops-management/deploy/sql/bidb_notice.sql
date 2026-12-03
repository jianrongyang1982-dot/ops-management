-- ============================================================
-- 运营管理系统 - 通知公告（发布通知 / 通知管理 / 通知列表）建表脚本
-- 目标库：bidb
-- 执行方式：用 bidb 库的执行权限手工执行本脚本（可重复执行）
--
-- 三张表：
--   ops_notice          通知主表（标题/富文本内容/发布方式/定时时间/接收范围/状态）
--   ops_notice_scope    通知接收范围明细（全部/部门/角色/人员，四类可组合）
--   ops_notice_receipt  通知接收回执（每个接收人一条，跟踪已读/未读与阅读时间）
-- ============================================================

-- ------------------------------------------------------------
-- 1. 通知主表
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS bidb.ops_notice (
  id              BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
  title           VARCHAR(200) NOT NULL                COMMENT '通知标题',
  summary         VARCHAR(500) NOT NULL DEFAULT ''     COMMENT '内容摘要（纯文本，列表展示）',
  content         TEXT         NOT NULL                COMMENT '通知内容（富文本 HTML）',
  publish_mode    TINYINT      NOT NULL DEFAULT 1      COMMENT '发布方式：1立即发布 2定时发布',
  scheduled_time  DATETIME     NULL                    COMMENT '定时发布时间',
  scope_all       TINYINT      NOT NULL DEFAULT 0      COMMENT '接收范围-全部人员：1是 0否',
  scope_text      VARCHAR(300) NOT NULL DEFAULT ''     COMMENT '接收范围展示文案（冗余，便于列表）',
  status          TINYINT      NOT NULL DEFAULT 0      COMMENT '状态：0草稿 1已发布 2定时待发布',
  publisher       VARCHAR(64)  NOT NULL DEFAULT ''     COMMENT '发布人账号',
  publisher_name  VARCHAR(128) NOT NULL DEFAULT ''     COMMENT '发布人姓名',
  published_time  DATETIME     NULL                    COMMENT '实际发布时间',
  created_time    DATETIME     NOT NULL                COMMENT '创建时间',
  updated_time    DATETIME     NOT NULL                COMMENT '更新时间',
  PRIMARY KEY (id),
  KEY idx_notice_status (status),
  KEY idx_notice_publisher (publisher),
  KEY idx_notice_published (published_time)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='通知公告主表';

-- ------------------------------------------------------------
-- 2. 通知接收范围明细（发布时保存，供编辑回显）
--    scope_type: all/dept/role/user  value=部门编码/角色编码/用户账号  name=展示名
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS bidb.ops_notice_scope (
  id          BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
  notice_id   BIGINT       NOT NULL                COMMENT '通知ID',
  scope_type  VARCHAR(20)  NOT NULL                COMMENT '范围类型：all/dept/role/user',
  scope_value VARCHAR(100) NOT NULL DEFAULT ''     COMMENT '范围值：部门编码/角色编码/用户账号',
  scope_name  VARCHAR(200) NOT NULL DEFAULT ''     COMMENT '范围显示名',
  created_time DATETIME    NOT NULL                COMMENT '创建时间',
  PRIMARY KEY (id),
  KEY idx_scope_notice (notice_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='通知接收范围明细';

-- ------------------------------------------------------------
-- 3. 通知接收回执（发布时按接收范围展开生成，每个接收人一条）
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS bidb.ops_notice_receipt (
  id          BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
  notice_id   BIGINT       NOT NULL                COMMENT '通知ID',
  usercode    VARCHAR(64)  NOT NULL                COMMENT '接收人账号',
  username    VARCHAR(128) NOT NULL DEFAULT ''     COMMENT '接收人姓名',
  is_read     TINYINT      NOT NULL DEFAULT 0      COMMENT '是否已读：0未读 1已读',
  read_time   DATETIME     NULL                    COMMENT '阅读时间',
  created_time DATETIME    NOT NULL                COMMENT '创建时间',
  PRIMARY KEY (id),
  UNIQUE KEY uk_notice_user (notice_id, usercode),
  KEY idx_receipt_user (usercode, is_read),
  KEY idx_receipt_notice (notice_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='通知接收回执';

-- ============================================================
-- 菜单：通知公告分组（发布通知 / 通知管理 / 通知列表）
-- 幂等：重复执行不会插入重复记录
-- ============================================================
INSERT INTO bidb.ops_menu
  (menu_code, menu_name, menu_name_en, path, icon, group_code, group_name, group_name_en, group_sort, sort_no, status, created_time, updated_time)
SELECT * FROM (
  SELECT '/notice/publish' AS mc, '发布通知' AS mn, 'Publish Notice' AS mne,
         '/notice/publish' AS p, 'Bell' AS ic, 'notice-group' AS gc,
         '通知公告' AS gn, 'Notice' AS gne, 100 AS gs, 1 AS so
  UNION ALL SELECT '/notice/manage', '通知管理', 'Notice Management', '/notice/manage', 'Bell', 'notice-group', '通知公告', 'Notice', 100, 2
  UNION ALL SELECT '/notice/list', '通知列表', 'Notice List', '/notice/list', 'Bell', 'notice-group', '通知公告', 'Notice', 100, 3
) t
WHERE NOT EXISTS (SELECT 1 FROM bidb.ops_menu m WHERE m.menu_code = t.mc);

-- 超级管理员授权新菜单（幂等）
INSERT INTO bidb.ops_role_menu (role_code, menu_code, created_time)
SELECT 'ADMIN', m.menu_code, NOW()
FROM bidb.ops_menu m
WHERE m.group_code = 'notice-group'
  AND NOT EXISTS (
    SELECT 1 FROM bidb.ops_role_menu rm
    WHERE rm.role_code = 'ADMIN' AND rm.menu_code = m.menu_code
  );

-- ------------------------------------------------------------
-- 停用旧「公告管理」菜单（改用新的通知公告模块），幂等
-- ------------------------------------------------------------
UPDATE bidb.ops_menu SET status = 0 WHERE menu_code = '/system/announcement';
