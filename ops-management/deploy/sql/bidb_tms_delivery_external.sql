-- ============================================================
-- 运营管理系统 - 运输管理 v1.8 增量脚本：配送单外部化
-- 目标库：bidb
-- 适用：已执行过旧版 bidb_tms.sql（存在 ops_tms_order 自建配送单表）的库
-- 内容：
--   1. 新建 ops_tms_trip_store（调度单门店明细表，旧名 ops_tms_trip_plan_store 自动 RENAME）
--   2. 新建 ops_tms_delivery_exec（配送执行状态，业务键 = 外部 omdeliver.sheetid）
--   3. 原 ops_tms_order 重命名为 ops_tms_order_legacy 停用（不删数据、不丢历史）
--   4. ops_tms_track / ops_tms_attachment / ops_tms_message 增加 exec_id / sheetid 字段
--   5. ops_tms_trip 增加 route_id，更新状态与门店数注释
--   6. 调度单门店明细表统一命名为 ops_tms_trip_store（旧名 ops_tms_trip_plan_store 自动重命名）
-- 设计口径：
--   配送单主信息 / 箱数 / 明细一律实时读 iscewmsdb.omdeliver / iscewmsdb.omdeliveritem；
--   关联 / 绑定成功回写 iscewmsdb.omdeliver.WhFlag = 100，后端只处理 WhFlag <> 100 的记录；
--   不再生成本地 TN- 单号（ops_tms_seq 的 TN 前缀停用保留）。
-- 幂等：全部语句可重复执行。
-- ============================================================

-- ------------------------------------------------------------
-- 1. 调度单门店明细表（主表 ops_tms_trip 的从表，一张调度单 N 行门店）
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS bidb.ops_tms_trip_store (
  id           BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
  trip_id      BIGINT       NOT NULL                COMMENT '所属调度单ID（ops_tms_trip.id）',
  store_id     VARCHAR(50)  NOT NULL                COMMENT '门店店号（= iscewmsdb.omdeliver.custid）',
  store_name   VARCHAR(200) NOT NULL DEFAULT ''     COMMENT '门店名称快照',
  plan_date    DATE         DEFAULT NULL            COMMENT '计划配送日期',
  stop_seq     INT          NOT NULL DEFAULT 0      COMMENT '停靠顺序（趟次内唯一权威顺序）',
  source       TINYINT      NOT NULL DEFAULT 1      COMMENT '来源：1=计划带出 2=手工追加',
  created_time DATETIME     NOT NULL                COMMENT '创建时间',
  updated_time DATETIME     NOT NULL                COMMENT '更新时间',
  PRIMARY KEY (id),
  UNIQUE KEY uk_trip_store (trip_id, store_id),
  KEY idx_trip_seq (trip_id, stop_seq),
  KEY idx_store (store_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='运输管理-调度单门店明细';

-- 兼容：若曾按 v1.8 旧名建过 ops_tms_trip_plan_store，则重命名为正式表名（保留数据）
SET @ddl := (
  SELECT IF(
    (SELECT COUNT(*) FROM information_schema.TABLES
      WHERE TABLE_SCHEMA = 'bidb' AND TABLE_NAME = 'ops_tms_trip_plan_store') = 1
    AND
    (SELECT COUNT(*) FROM information_schema.TABLES
      WHERE TABLE_SCHEMA = 'bidb' AND TABLE_NAME = 'ops_tms_trip_store') = 0,
    'RENAME TABLE bidb.ops_tms_trip_plan_store TO bidb.ops_tms_trip_store',
    'SELECT 1')
);
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- ------------------------------------------------------------
-- 2. 配送执行状态（业务键 = 外部 sheetid）
--    粒度 = 一张外部配送单一行；同一门店可有多张配送单 → 多行同 store_id
--    停靠顺序不在此维护，统一取 ops_tms_trip_store.stop_seq
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS bidb.ops_tms_delivery_exec (
  id               BIGINT        NOT NULL AUTO_INCREMENT COMMENT '主键',
  sheetid          VARCHAR(64)   NOT NULL                COMMENT '外部配送单号 iscewmsdb.omdeliver.sheetid',
  store_id         VARCHAR(50)   NOT NULL DEFAULT ''     COMMENT '门店店号（omdeliver.custid）',
  store_name       VARCHAR(200)  NOT NULL DEFAULT ''     COMMENT '门店名称（omdeliver.custname）',
  trip_id          BIGINT        DEFAULT NULL            COMMENT '所属调度单ID',
  delivery_date    DATE          DEFAULT NULL            COMMENT '配送日期（omdeliver.sheetdate）',
  status           TINYINT       NOT NULL DEFAULT 10     COMMENT '状态：10待绑定 20已绑定待出车 30在途 40已送达 50异常拒收 51已完结',
  bind_time        DATETIME      DEFAULT NULL            COMMENT '批量绑定时间',
  bind_by          VARCHAR(50)   NOT NULL DEFAULT ''     COMMENT '绑定人 usercode',
  whflag_time      DATETIME      DEFAULT NULL            COMMENT '回写 omdeliver.WhFlag=100 的时间',
  arrive_time      DATETIME      DEFAULT NULL            COMMENT '到店打卡时间（送达动作的一部分）',
  arrive_lng       DECIMAL(10,6) DEFAULT NULL            COMMENT '到店经度',
  arrive_lat       DECIMAL(10,6) DEFAULT NULL            COMMENT '到店纬度',
  arrive_accuracy  DECIMAL(10,2) DEFAULT NULL            COMMENT '定位精度（米）',
  sign_time        DATETIME      DEFAULT NULL            COMMENT '签收时间',
  signer_name      VARCHAR(100)  NOT NULL DEFAULT ''     COMMENT '签收人',
  box_count        INT           NOT NULL DEFAULT 0      COMMENT '绑定时的箱数快照（COUNT(DISTINCT lpnname)）',
  exception_remark VARCHAR(500)  NOT NULL DEFAULT ''     COMMENT '异常原因',
  resolve_remark   VARCHAR(500)  NOT NULL DEFAULT ''     COMMENT '异常处理结论',
  created_time     DATETIME      NOT NULL                COMMENT '创建时间',
  updated_time     DATETIME      NOT NULL                COMMENT '更新时间',
  PRIMARY KEY (id),
  UNIQUE KEY uk_sheetid (sheetid),
  KEY idx_trip (trip_id),
  KEY idx_status (status),
  KEY idx_store (store_id),
  KEY idx_delivery_date (delivery_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='运输管理-配送执行状态（业务键=外部sheetid）';

-- 2.1 清理重复的停靠顺序列（顺序唯一权威 = ops_tms_trip_store.stop_seq）
--     旧库若已建过 ops_tms_delivery_exec.stop_seq，先回填到门店明细再删除。
SET @ddl := (
  SELECT IF(COUNT(*) = 1,
    'UPDATE bidb.ops_tms_trip_store s
       JOIN (SELECT trip_id, store_id, MIN(stop_seq) AS seq
               FROM bidb.ops_tms_delivery_exec
              WHERE stop_seq > 0 GROUP BY trip_id, store_id) e
         ON e.trip_id = s.trip_id AND e.store_id = s.store_id
        SET s.stop_seq = e.seq
      WHERE s.stop_seq = 0',
    'SELECT 1')
  FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA = 'bidb' AND TABLE_NAME = 'ops_tms_delivery_exec' AND COLUMN_NAME = 'stop_seq'
);
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @ddl := (
  SELECT IF(COUNT(*) = 1,
    'ALTER TABLE bidb.ops_tms_delivery_exec DROP COLUMN stop_seq',
    'SELECT 1')
  FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA = 'bidb' AND TABLE_NAME = 'ops_tms_delivery_exec' AND COLUMN_NAME = 'stop_seq'
);
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- ------------------------------------------------------------
-- 3. 旧配送单表停用（重命名，不删数据）
-- ------------------------------------------------------------
SET @ddl := (
  SELECT IF(
    (SELECT COUNT(*) FROM information_schema.TABLES
      WHERE TABLE_SCHEMA = 'bidb' AND TABLE_NAME = 'ops_tms_order') = 1
    AND
    (SELECT COUNT(*) FROM information_schema.TABLES
      WHERE TABLE_SCHEMA = 'bidb' AND TABLE_NAME = 'ops_tms_order_legacy') = 0,
    'RENAME TABLE bidb.ops_tms_order TO bidb.ops_tms_order_legacy',
    'SELECT 1')
);
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- 兜底：万一已经存在 legacy 而 ops_tms_order 仍在，则直接删空壳表结构不合逻辑，
-- 这里改为仅提示（不自动 DROP），由实施人员人工确认。

-- ------------------------------------------------------------
-- 4. 轨迹 / 附件 / 消息增加 exec_id、sheetid
-- ------------------------------------------------------------
SET @ddl := (
  SELECT IF(COUNT(*) = 0,
    'ALTER TABLE bidb.ops_tms_track ADD COLUMN exec_id BIGINT DEFAULT NULL COMMENT ''配送执行记录ID（门店级动作时填）'' AFTER trip_id',
    'SELECT 1')
  FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA = 'bidb' AND TABLE_NAME = 'ops_tms_track' AND COLUMN_NAME = 'exec_id'
);
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @ddl := (
  SELECT IF(COUNT(*) = 0,
    'ALTER TABLE bidb.ops_tms_track ADD COLUMN sheetid VARCHAR(64) NOT NULL DEFAULT '''' COMMENT ''外部配送单号（门店级动作时填）'' AFTER exec_id',
    'SELECT 1')
  FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA = 'bidb' AND TABLE_NAME = 'ops_tms_track' AND COLUMN_NAME = 'sheetid'
);
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @ddl := (
  SELECT IF(COUNT(*) = 0,
    'ALTER TABLE bidb.ops_tms_attachment ADD COLUMN exec_id BIGINT DEFAULT NULL COMMENT ''配送执行记录ID'' AFTER id',
    'SELECT 1')
  FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA = 'bidb' AND TABLE_NAME = 'ops_tms_attachment' AND COLUMN_NAME = 'exec_id'
);
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @ddl := (
  SELECT IF(COUNT(*) = 0,
    'ALTER TABLE bidb.ops_tms_attachment ADD COLUMN sheetid VARCHAR(64) NOT NULL DEFAULT '''' COMMENT ''外部配送单号'' AFTER exec_id',
    'SELECT 1')
  FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA = 'bidb' AND TABLE_NAME = 'ops_tms_attachment' AND COLUMN_NAME = 'sheetid'
);
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @ddl := (
  SELECT IF(COUNT(*) = 0,
    'ALTER TABLE bidb.ops_tms_message ADD COLUMN exec_id BIGINT DEFAULT NULL COMMENT ''配送执行记录ID'' AFTER trip_id',
    'SELECT 1')
  FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA = 'bidb' AND TABLE_NAME = 'ops_tms_message' AND COLUMN_NAME = 'exec_id'
);
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @ddl := (
  SELECT IF(COUNT(*) = 0,
    'ALTER TABLE bidb.ops_tms_message ADD COLUMN sheetid VARCHAR(64) NOT NULL DEFAULT '''' COMMENT ''外部配送单号'' AFTER exec_id',
    'SELECT 1')
  FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA = 'bidb' AND TABLE_NAME = 'ops_tms_message' AND COLUMN_NAME = 'sheetid'
);
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- ------------------------------------------------------------
-- 5. 调度单增加 route_id，并更新状态注释
-- ------------------------------------------------------------
SET @ddl := (
  SELECT IF(COUNT(*) = 0,
    'ALTER TABLE bidb.ops_tms_trip ADD COLUMN route_id VARCHAR(50) NOT NULL DEFAULT '''' COMMENT ''线路ID（iscemdmdb.osline，只读引用）'' AFTER scheduled_depart_time',
    'SELECT 1')
  FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA = 'bidb' AND TABLE_NAME = 'ops_tms_trip' AND COLUMN_NAME = 'route_id'
);
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;

ALTER TABLE bidb.ops_tms_trip
  MODIFY COLUMN status TINYINT NOT NULL DEFAULT 10
    COMMENT '状态：10待接单 20已接单待绑定 30已绑定待出车 40出车在途 50待关单 60已关单 90异常/取消',
  MODIFY COLUMN total_stops INT NOT NULL DEFAULT 0
    COMMENT '本趟门店数（= ops_tms_trip_store 行数）',
  MODIFY COLUMN completed_stops INT NOT NULL DEFAULT 0
    COMMENT '已送达门店数（该门店下所有 exec 均为 40/51 才计 1）',
  MODIFY COLUMN bind_time DATETIME DEFAULT NULL
    COMMENT '批量绑定配送单完成时间';

-- ------------------------------------------------------------
-- 6. 索引补齐（新字段的查询索引，按需存在即跳过）
-- ------------------------------------------------------------
SET @ddl := (
  SELECT IF(COUNT(*) = 0,
    'ALTER TABLE bidb.ops_tms_track ADD KEY idx_exec_time (exec_id, created_time)',
    'SELECT 1')
  FROM information_schema.STATISTICS
  WHERE TABLE_SCHEMA = 'bidb' AND TABLE_NAME = 'ops_tms_track' AND INDEX_NAME = 'idx_exec_time'
);
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @ddl := (
  SELECT IF(COUNT(*) = 0,
    'ALTER TABLE bidb.ops_tms_attachment ADD KEY idx_exec_kind (exec_id, file_kind)',
    'SELECT 1')
  FROM information_schema.STATISTICS
  WHERE TABLE_SCHEMA = 'bidb' AND TABLE_NAME = 'ops_tms_attachment' AND INDEX_NAME = 'idx_exec_kind'
);
PREPARE stmt FROM @ddl; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- ------------------------------------------------------------
-- 7. 菜单路径调整：配送单中心 / 配送单详情
--    /tms/orders -> /tms/deliveries，/tms/order -> /tms/delivery
-- ------------------------------------------------------------
UPDATE bidb.ops_menu SET path = '/tms/deliveries', menu_code = '/tms/deliveries',
       menu_name = '配送单查询', updated_time = NOW()
WHERE menu_code IN ('/tms/orders');

UPDATE bidb.ops_menu SET path = '/tms/delivery', menu_code = '/tms/delivery',
       updated_time = NOW()
WHERE menu_code IN ('/tms/order');

-- ------------------------------------------------------------
-- 8. 说明
-- ------------------------------------------------------------
-- 1）ops_tms_order_legacy 仅作历史留档，业务代码不再读写；确认无需回溯后可另行评估是否归档。
-- 2）若旧库中存在 ops_tms_order 数据且已在用，请勿直接使用本脚本切换生产，
--    需先评估历史趟次与凭证的迁移映射（sheetid 无法从旧 order_no 反查）。
-- 3）iscewmsdb 账号需具备 SELECT 及 UPDATE WhFlag 列权限，仅限 WhFlag 一列。
-- 4）停靠顺序唯一权威 = ops_tms_trip_store.stop_seq；ops_tms_delivery_exec 已不再保存 stop_seq，
--    避免同一门店顺序在两处双写不一致（同一门店可挂多张配送单）。
-- 5）关单校验按「门店」判定，不按「配送单」判定：门店已派但一张单都没绑时，
--    仅按 exec 计数会漏判，必须从 ops_tms_trip_store 出发逐店检查。
-- ============================================================
