-- ============================================================
-- MMS 2027 OTB 采买目标 · 业务表
-- 目标库：与 settings.DB_NAME 一致（bidb / ipcmdb 由部署决定）
-- 原则：append-only，草稿版本只增不删；发布快照独立成行。
-- 执行方式：用有建表权限的账号执行，可重复执行。
-- ============================================================

CREATE TABLE IF NOT EXISTS mms_otb_plan (
  id            BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
  fiscal_year   INT          NOT NULL COMMENT '财年，如 2027',
  version_no    INT          NOT NULL DEFAULT 1 COMMENT '草稿版本号',
  status        VARCHAR(16)  NOT NULL DEFAULT 'draft' COMMENT 'draft=草稿 / published=发布快照',
  doc_json      LONGTEXT     NOT NULL COMMENT '全量输入文档 JSON',
  digest        VARCHAR(64)  NOT NULL DEFAULT '' COMMENT 'doc_json SHA-256',
  created_by    VARCHAR(64)  NOT NULL DEFAULT '',
  created_time  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_by    VARCHAR(64)  NOT NULL DEFAULT '',
  updated_time  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_mms_otb_plan_ver (fiscal_year, version_no, status),
  KEY idx_mms_otb_plan_status (fiscal_year, status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='MMS OTB 采买目标编制文档';

CREATE TABLE IF NOT EXISTS mms_otb_cell_log (
  id          BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
  plan_id     BIGINT       NOT NULL COMMENT '关联 mms_otb_plan.id',
  sheet       VARCHAR(32)  NOT NULL COMMENT 'store/fx/chain2/chain3RatioQ/newBuy/oldBuy/model2',
  cell_key    VARCHAR(128) NOT NULL COMMENT '单元格键',
  old_value   VARCHAR(255) NOT NULL DEFAULT '',
  new_value   VARCHAR(255) NOT NULL DEFAULT '',
  operator    VARCHAR(64)  NOT NULL DEFAULT '',
  operated_at DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  result      VARCHAR(16)  NOT NULL DEFAULT 'success' COMMENT 'success/rejected',
  reason      VARCHAR(255) NOT NULL DEFAULT '',
  PRIMARY KEY (id),
  KEY idx_mms_otb_log_plan (plan_id, operated_at),
  KEY idx_mms_otb_log_cell (sheet, cell_key)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='MMS OTB 单元格变更审计';

CREATE TABLE IF NOT EXISTS mms_otb_owner (
  id            BIGINT      NOT NULL AUTO_INCREMENT COMMENT '主键',
  usercode      VARCHAR(64) NOT NULL COMMENT '人员工号',
  user_name     VARCHAR(64) NOT NULL DEFAULT '' COMMENT '人员姓名（原型展示名）',
  category      VARCHAR(128) NOT NULL COMMENT '负责品类',
  status        TINYINT     NOT NULL DEFAULT 1 COMMENT '1=启用',
  updated_by    VARCHAR(64) NOT NULL DEFAULT '',
  updated_time  DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_mms_otb_owner (usercode, category)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='MMS OTB 品类负责人配置';

CREATE TABLE IF NOT EXISTS mms_otb_import_batch (
  id           BIGINT      NOT NULL AUTO_INCREMENT COMMENT '主键',
  plan_id      BIGINT      NOT NULL COMMENT '关联 mms_otb_plan.id',
  bu           VARCHAR(64) NOT NULL COMMENT 'BU',
  batch_no     VARCHAR(64) NOT NULL COMMENT '批次号',
  file_name    VARCHAR(255) NOT NULL DEFAULT '',
  row_count    INT         NOT NULL DEFAULT 0,
  total_amount DECIMAL(18,4) NOT NULL DEFAULT 0 COMMENT '导入原币未税合计',
  payload_json LONGTEXT    NOT NULL COMMENT '不可变导入快照',
  imported_by  VARCHAR(64) NOT NULL DEFAULT '',
  imported_at  DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_mms_otb_batch (batch_no),
  KEY idx_mms_otb_batch_plan (plan_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='门店销售目标导入批次';

-- 初始化负责人（幂等）
INSERT INTO mms_otb_owner (usercode, user_name, category, status)
SELECT * FROM (
  SELECT 'zhangmin' AS uc, '张敏' AS un, 'Beauty&Clean' AS ct
  UNION ALL SELECT 'zhangmin', '张敏', 'Bags'
  UNION ALL SELECT 'lijing', '李静', 'Children Product'
  UNION ALL SELECT 'lijing', '李静', 'Stationery'
  UNION ALL SELECT 'wanglei', '王磊', 'Household Supplies'
  UNION ALL SELECT 'wanglei', '王磊', 'Hometextile'
  UNION ALL SELECT 'chenchen', '陈晨', 'Apparel & Accessories'
  UNION ALL SELECT 'chenchen', '陈晨', 'Fashion Accessories'
  UNION ALL SELECT 'zhaoyu', '赵宇', '3C Electronics'
) t
WHERE NOT EXISTS (SELECT 1 FROM mms_otb_owner o WHERE o.usercode = t.uc AND o.category = t.ct);
