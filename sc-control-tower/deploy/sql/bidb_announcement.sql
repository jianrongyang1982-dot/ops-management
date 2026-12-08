-- ============================================================
-- 供应链控制塔 - 公告管理建表脚本
-- 目标库：bidb
-- 执行方式：用 bidb 库的执行权限手工执行本脚本（可重复执行）
-- ============================================================

CREATE TABLE IF NOT EXISTS bidb.ops_announcement (
  id            BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
  title         VARCHAR(200) NOT NULL                COMMENT '公告标题',
  content       TEXT         NOT NULL                COMMENT '公告内容',
  announ_type   VARCHAR(20)  NOT NULL DEFAULT 'notice' COMMENT '类型：notice公告 / news新闻',
  status        TINYINT      NOT NULL DEFAULT 0      COMMENT '状态：0草稿 1已发布',
  is_top        TINYINT      NOT NULL DEFAULT 0      COMMENT '是否置顶：1是 0否',
  publisher     VARCHAR(64)  NOT NULL DEFAULT ''     COMMENT '发布人账号',
  publisher_name VARCHAR(128) NOT NULL DEFAULT ''    COMMENT '发布人姓名',
  publish_time  DATETIME     NULL                    COMMENT '发布时间',
  created_time  DATETIME     NOT NULL                COMMENT '创建时间',
  updated_time  DATETIME     NOT NULL                COMMENT '更新时间',
  PRIMARY KEY (id),
  KEY idx_ann_status (status),
  KEY idx_ann_publish (publish_time)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='公告管理';

-- 初始化菜单：系统管理 -> 公告管理（幂等）
INSERT INTO bidb.ops_menu
  (menu_code, menu_name, menu_name_en, path, icon, group_code, group_name, group_name_en, group_sort, sort_no, status, created_time, updated_time)
SELECT * FROM (
  SELECT '/system/announcement' AS mc, '公告管理' AS mn, 'Announcement' AS mne,
         '/system/announcement' AS p, 'Bell' AS ic, 'system-group' AS gc,
         '系统管理' AS gn, 'System' AS gne, 110 AS gs, 6 AS so
) t
WHERE NOT EXISTS (SELECT 1 FROM bidb.ops_menu m WHERE m.menu_code = t.mc);

INSERT INTO bidb.ops_role_menu (role_code, menu_code, created_time)
SELECT 'ADMIN', '/system/announcement', NOW()
WHERE NOT EXISTS (
  SELECT 1 FROM bidb.ops_role_menu rm
  WHERE rm.role_code = 'ADMIN' AND rm.menu_code = '/system/announcement'
);
