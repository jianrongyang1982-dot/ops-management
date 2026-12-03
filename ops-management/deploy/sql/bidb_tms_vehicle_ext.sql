-- ============================================================
-- 运输管理：车辆档案复用 + 保险 / 维修扩展表
-- 目标库：bidb
-- 背景：
--   1. 车辆档案已存在于 iscemdm.bmcar，本模块不再新建 ops_tms_vehicle，
--      基础档案（车牌、车型、载重等）本期查询 + 修改（允许直接回写 bmcar），
--      不新增 / 删除，不改原表结构；主键与可写字段白名单待确认；
--   2. 需要管理保险到期日与维修记录，原表结构不变，扩展表建在 bidb；
--   3. 车辆线路沿用 iscemdmdb.osline / iscemdmdb.linecust，只读，不做增删改。
-- 执行方式：用 bidb 库执行权限手工执行（可重复执行，幂等）
-- 对应文档：deploy/现场服务工单与运输管理_数据库文档.md
-- ============================================================

-- 外部主数据表（不在本脚本建表，字段映射待项目方确认后接入）：
--   iscemdm.bmcar            车辆档案（本期查询 + 修改，允许直接回写，不新增 / 删除）
--   iscemdmdb.osline         线路主表（只读）
--   iscemdmdb.linecust       线路-客户明细（只读）
-- car_key 存 bmcar 的主键原值；若实际主键名为 carid / id 等，接入时统一调整本字段取值口径。

-- ------------------------------------------------------------
-- 1. 车辆保险记录（重点：保险到期日管理）
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS bidb.ops_tms_vehicle_insurance (
  id              BIGINT        NOT NULL AUTO_INCREMENT COMMENT '主键',
  car_key         VARCHAR(64)   NOT NULL                COMMENT '车辆主键，对应 iscemdm.bmcar 主键',
  plate_no        VARCHAR(30)   NOT NULL DEFAULT ''     COMMENT '车牌号冗余（便于列表展示）',
  policy_no       VARCHAR(64)   NOT NULL DEFAULT ''     COMMENT '保单号',
  insurer         VARCHAR(200)  NOT NULL DEFAULT ''     COMMENT '保险公司',
  insurance_type  VARCHAR(50)   NOT NULL DEFAULT ''     COMMENT '险种：交强险/商业险/货运险等',
  start_date      DATE          DEFAULT NULL            COMMENT '投保起始日',
  end_date        DATE          DEFAULT NULL            COMMENT '保险到期日（到期提醒依据）',
  amount          DECIMAL(12,2) DEFAULT NULL            COMMENT '保费（元）',
  attachment_path VARCHAR(500)  NOT NULL DEFAULT ''     COMMENT '保单附件 MinIO object_key',
  remark          VARCHAR(500)  NOT NULL DEFAULT ''     COMMENT '备注',
  created_by      VARCHAR(50)   NOT NULL DEFAULT ''     COMMENT '创建人 usercode',
  created_time    DATETIME      NOT NULL                COMMENT '创建时间',
  updated_time    DATETIME      NOT NULL                COMMENT '更新时间',
  PRIMARY KEY (id),
  KEY idx_car (car_key),
  KEY idx_end_date (end_date),
  KEY idx_plate (plate_no)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='运输管理-车辆保险记录';

-- ------------------------------------------------------------
-- 2. 车辆维修记录
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS bidb.ops_tms_vehicle_repair (
  id              BIGINT        NOT NULL AUTO_INCREMENT COMMENT '主键',
  car_key         VARCHAR(64)   NOT NULL                COMMENT '车辆主键，对应 iscemdm.bmcar 主键',
  plate_no        VARCHAR(30)   NOT NULL DEFAULT ''     COMMENT '车牌号冗余',
  repair_date     DATE          NOT NULL                COMMENT '维修日期',
  repair_shop     VARCHAR(200)  NOT NULL DEFAULT ''     COMMENT '维修单位',
  repair_items    VARCHAR(500)  NOT NULL DEFAULT ''     COMMENT '维修项目',
  mileage         DECIMAL(10,2) DEFAULT NULL            COMMENT '维修时里程（公里）',
  amount          DECIMAL(12,2) DEFAULT NULL            COMMENT '维修费用（元）',
  invoice_no      VARCHAR(64)   NOT NULL DEFAULT ''     COMMENT '发票 / 单据号',
  attachment_path VARCHAR(500)  NOT NULL DEFAULT ''     COMMENT '维修凭证附件 MinIO object_key',
  remark          VARCHAR(500)  NOT NULL DEFAULT ''     COMMENT '备注',
  created_by      VARCHAR(50)   NOT NULL DEFAULT ''     COMMENT '创建人 usercode',
  created_time    DATETIME      NOT NULL                COMMENT '创建时间',
  updated_time    DATETIME      NOT NULL                COMMENT '更新时间',
  PRIMARY KEY (id),
  KEY idx_car (car_key),
  KEY idx_repair_date (repair_date),
  KEY idx_plate (plate_no)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='运输管理-车辆维修记录';

-- ------------------------------------------------------------
-- 3. 若已执行旧版 bidb_tms.sql 建了 ops_tms_vehicle，按下面方式停用：
--    （不删除原表，避免误删历史数据；新代码以 iscemdm.bmcar 为主数据源）
--    ALTER TABLE bidb.ops_tms_vehicle RENAME TO bidb.ops_tms_vehicle_legacy;
-- ------------------------------------------------------------
