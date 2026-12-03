-- ============================================================
-- 运营管理系统 - 运输管理 建表脚本
-- 目标库：bidb
-- 10 张表：调度单 / 车辆保险 / 车辆维修 / 司机 / 导入批次 / 调度单门店明细 / 配送执行状态 / 轨迹 / 附件 / 消息 / 序号表
-- 主从结构：ops_tms_trip（调度单主表）1 : N ops_tms_trip_store（调度单门店明细表）
--   一张调度单关联 N 家门店，停靠顺序由 ops_tms_trip_store.stop_seq 唯一维护；
--   ops_tms_delivery_exec 粒度是「一张外部配送单」，同一门店可挂多张，故不再重复存 stop_seq。
-- 车辆基础档案以外部表 iscemdm.bmcar 为主数据源（本期查询+修改，允许直接回写，不新增/删除，不改原表结构，不建主表；主键与可写字段白名单待确认）；
-- 车辆线路复用 iscemdmdb.osline / iscemdmdb.linecust（只读，不建表、不做增删改）；
-- 配送单复用 iscewmsdb.omdeliver / iscewmsdb.omdeliveritem（主信息与明细只读，关联成功回写 omdeliver.WhFlag=100，不建配送单主表/明细表）；
--   本库只保留轻量执行状态表 ops_tms_delivery_exec，业务键 = 外部 sheetid，不再生成本地 TN- 单号。
-- 执行方式：用 bidb 库的执行权限手工执行本脚本（可重复执行）
-- 对应文档：deploy/现场服务工单与运输管理_数据库文档.md（v1.9）
-- ============================================================

-- ------------------------------------------------------------
-- 1. 调度单（趟次）
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS bidb.ops_tms_trip (
  id                    BIGINT        NOT NULL AUTO_INCREMENT COMMENT '主键',
  trip_no               VARCHAR(32)   NOT NULL                COMMENT '调度单号 TC-YYYYMMDD-NNNN',
  vehicle_id            BIGINT        NOT NULL                COMMENT '车辆ID',
  vehicle_no            VARCHAR(30)   NOT NULL DEFAULT ''     COMMENT '车牌号冗余',
  driver_id             BIGINT        NOT NULL                COMMENT '司机档案ID',
  driver_name           VARCHAR(100)  NOT NULL DEFAULT ''     COMMENT '司机姓名冗余',
  driver_phone          VARCHAR(30)   NOT NULL DEFAULT ''     COMMENT '司机手机冗余',
  scheduled_depart_time DATETIME      DEFAULT NULL            COMMENT '计划出车时间',
  route_id              VARCHAR(50)   NOT NULL DEFAULT ''     COMMENT '线路ID（iscemdmdb.osline，只读引用）',
  status                TINYINT       NOT NULL DEFAULT 10     COMMENT '状态：10待接单 20已接单待绑定 30已绑定待出车 40出车在途 50待关单 60已关单 90异常/取消',
  total_stops           INT           NOT NULL DEFAULT 0      COMMENT '本趟门店数（= ops_tms_trip_store 行数）',
  completed_stops       INT           NOT NULL DEFAULT 0      COMMENT '已送达门店数（该门店下所有 exec 均为 40/51 才计 1）',
  accept_time           DATETIME      DEFAULT NULL            COMMENT '司机接单时间',
  accept_by             VARCHAR(50)   NOT NULL DEFAULT ''     COMMENT '接单人 usercode',
  bind_time             DATETIME      DEFAULT NULL            COMMENT '批量绑定配送单完成时间',
  depart_time           DATETIME      DEFAULT NULL            COMMENT '实际出车时间',
  depart_lng            DECIMAL(10,6) DEFAULT NULL            COMMENT '出车经度',
  depart_lat            DECIMAL(10,6) DEFAULT NULL            COMMENT '出车纬度',
  close_time            DATETIME      DEFAULT NULL            COMMENT '关单时间',
  closed_by             VARCHAR(50)   NOT NULL DEFAULT ''     COMMENT '关单人 usercode（司机）',
  close_remark          VARCHAR(500)  NOT NULL DEFAULT ''     COMMENT '关单备注',
  exception_remark      VARCHAR(500)  NOT NULL DEFAULT ''     COMMENT '作废/整趟异常原因',
  created_time          DATETIME      NOT NULL                COMMENT '创建时间',
  updated_time          DATETIME      NOT NULL                COMMENT '更新时间',
  PRIMARY KEY (id),
  UNIQUE KEY uk_trip_no (trip_no),
  KEY idx_driver_status (driver_id, status),
  KEY idx_status (status),
  KEY idx_depart_time (scheduled_depart_time)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='运输管理-调度单（趟次）';

-- ------------------------------------------------------------
-- 2. 车辆：基础档案以 iscemdm.bmcar 为主数据源（查询+修改，不新增/删除，不建表、不改原表结构）
--    以下两张扩展表承载保险到期日与维修记录，原外部表结构不变
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS bidb.ops_tms_vehicle_insurance (
  id              BIGINT        NOT NULL AUTO_INCREMENT COMMENT '主键',
  car_key         VARCHAR(64)   NOT NULL                COMMENT '车辆主键，对应 iscemdm.bmcar 主键',
  plate_no        VARCHAR(30)   NOT NULL DEFAULT ''     COMMENT '车牌号冗余',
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
-- 3. 司机档案（usercode 必须存在于 ucsdb.account）
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS bidb.ops_tms_driver (
  id                BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
  usercode          VARCHAR(50)  NOT NULL                COMMENT 'ERP账号，必填唯一',
  name              VARCHAR(100) NOT NULL                COMMENT '姓名',
  phone             VARCHAR(30)  NOT NULL DEFAULT ''     COMMENT '手机',
  license_no        VARCHAR(50)  NOT NULL DEFAULT ''     COMMENT '驾驶证号',
  license_expire    DATE         DEFAULT NULL            COMMENT '驾驶证有效期',
  ownership         TINYINT      NOT NULL DEFAULT 1      COMMENT '归属：1=自有 2=外协',
  emergency_contact VARCHAR(100) NOT NULL DEFAULT ''     COMMENT '紧急联系人/电话',
  status            TINYINT      NOT NULL DEFAULT 1      COMMENT '状态：1=在岗 2=停岗',
  created_time      DATETIME     NOT NULL                COMMENT '创建时间',
  updated_time      DATETIME     NOT NULL                COMMENT '更新时间',
  PRIMARY KEY (id),
  UNIQUE KEY uk_usercode (usercode),
  KEY idx_phone (phone),
  KEY idx_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='运输管理-司机档案';

-- ------------------------------------------------------------
-- 4. 月度配送计划导入批次
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS bidb.ops_tms_import_batch (
  id           BIGINT        NOT NULL AUTO_INCREMENT COMMENT '主键',
  batch_no     VARCHAR(50)   NOT NULL                COMMENT '批次号',
  plan_month   CHAR(7)       NOT NULL                COMMENT '计划月份 YYYY-MM',
  file_name    VARCHAR(255)  NOT NULL DEFAULT ''     COMMENT '文件名',
  source       TINYINT       NOT NULL DEFAULT 1      COMMENT '来源：1=Excel 2=手工',
  total_rows   INT           NOT NULL DEFAULT 0      COMMENT '总行数',
  valid_rows   INT           NOT NULL DEFAULT 0      COMMENT '有效行数',
  error_rows   INT           NOT NULL DEFAULT 0      COMMENT '错误行数',
  import_by    VARCHAR(50)   NOT NULL DEFAULT ''     COMMENT '导入人 usercode',
  import_time  DATETIME      DEFAULT NULL            COMMENT '导入时间',
  status       TINYINT       NOT NULL DEFAULT 1      COMMENT '状态：1=成功 2=部分成功 3=失败',
  error_detail TEXT                                  COMMENT '错误明细',
  PRIMARY KEY (id),
  UNIQUE KEY uk_batch_no (batch_no),
  KEY idx_import_time (import_time),
  KEY idx_plan_month (plan_month)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='运输管理-月度配送计划导入批次';

-- ------------------------------------------------------------
-- 5. 调度单门店明细表（v1.8 新增，v1.9 定名）
--    ops_tms_trip 主表 + ops_tms_trip_store 明细表，一张调度单 = N 行门店
--    调度单新增/修改时按运输计划带出并调整门店；停靠顺序只在本表 stop_seq 维护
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

-- ------------------------------------------------------------
-- 6. 配送执行状态（v1.8 新增，替代原 ops_tms_order）
--    配送单主信息/箱数/明细一律实时读 iscewmsdb.omdeliver / omdeliveritem
--    本表只存本系统产生的状态与留痕，业务键 = 外部 sheetid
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

-- ------------------------------------------------------------
-- 7. 轨迹 / 节点记录
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS bidb.ops_tms_track (
  id            BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
  trip_id       BIGINT       NOT NULL                COMMENT '调度单ID',
  exec_id       BIGINT       DEFAULT NULL            COMMENT '配送执行记录ID（门店级动作时填）',
  sheetid       VARCHAR(64)  NOT NULL DEFAULT ''     COMMENT '外部配送单号（门店级动作时填）',
  action        VARCHAR(30)  NOT NULL                COMMENT '动作：dispatch/update-dispatch/accept/bind-deliveries/depart/deliver/close/exception/resolve/void',
  action_name   VARCHAR(50)  NOT NULL DEFAULT ''     COMMENT '动作显示名',
  level         VARCHAR(10)  NOT NULL DEFAULT 'TRIP' COMMENT '层级：TRIP/ORDER',
  from_status   TINYINT      DEFAULT NULL            COMMENT '变更前状态',
  to_status     TINYINT      DEFAULT NULL            COMMENT '变更后状态',
  operator      VARCHAR(50)  NOT NULL DEFAULT ''     COMMENT '操作人 usercode',
  operator_name VARCHAR(200) NOT NULL DEFAULT ''     COMMENT '操作人姓名',
  lng           DECIMAL(10,6) DEFAULT NULL           COMMENT '经度',
  lat           DECIMAL(10,6) DEFAULT NULL           COMMENT '纬度',
  content       TEXT                                 COMMENT '内容',
  created_time  DATETIME     NOT NULL                COMMENT '操作时间',
  PRIMARY KEY (id),
  KEY idx_trip_time (trip_id, created_time),
  KEY idx_exec_time (exec_id, created_time),
  KEY idx_sheet (sheetid)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='运输管理-轨迹与节点记录';

-- ------------------------------------------------------------
-- 8. 凭证附件
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS bidb.ops_tms_attachment (
  id           BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
  exec_id      BIGINT       DEFAULT NULL            COMMENT '配送执行记录ID',
  sheetid      VARCHAR(64)  NOT NULL DEFAULT ''     COMMENT '外部配送单号',
  trip_id      BIGINT       DEFAULT NULL            COMMENT '调度单ID',
  file_kind    VARCHAR(20)  NOT NULL                COMMENT '类型：SIGN签收凭证 PHOTO现场照片 EXCEPTION异常凭证',
  file_name    VARCHAR(255) NOT NULL                COMMENT '原始文件名',
  file_path    VARCHAR(500) NOT NULL                COMMENT 'MinIO object_key：tms/{YYYYMM}/{trip_no}/{sheetid}/{kind}/{uuid}',
  file_size    INT          NOT NULL DEFAULT 0      COMMENT '文件大小（字节）',
  file_type    VARCHAR(50)  NOT NULL DEFAULT ''     COMMENT 'MIME类型',
  uploader     VARCHAR(50)  NOT NULL DEFAULT ''     COMMENT '上传人 usercode',
  is_valid     TINYINT      NOT NULL DEFAULT 1      COMMENT '是否有效：1是 0否',
  created_time DATETIME     NOT NULL                COMMENT '上传时间',
  PRIMARY KEY (id),
  KEY idx_exec_kind (exec_id, file_kind),
  KEY idx_trip_kind (trip_id, file_kind),
  KEY idx_sheet (sheetid)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='运输管理-凭证附件';

-- ------------------------------------------------------------
-- 9. 站内消息
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS bidb.ops_tms_message (
  id           BIGINT        NOT NULL AUTO_INCREMENT COMMENT '主键',
  receiver     VARCHAR(50)   NOT NULL                COMMENT '接收人 usercode',
  trip_id      BIGINT        DEFAULT NULL            COMMENT '调度单ID',
  exec_id      BIGINT        DEFAULT NULL            COMMENT '配送执行记录ID',
  sheetid      VARCHAR(64)   NOT NULL DEFAULT ''     COMMENT '外部配送单号',
  type         VARCHAR(30)   NOT NULL                COMMENT '类型：DISPATCHED/ACCEPTED/BOUND/DEPARTED/DELIVERED/CLOSED/EXCEPTION',
  title        VARCHAR(200)  NOT NULL                COMMENT '标题',
  content      VARCHAR(1000) NOT NULL DEFAULT ''     COMMENT '内容',
  is_read      TINYINT       NOT NULL DEFAULT 0      COMMENT '是否已读：1是 0否',
  created_time DATETIME      NOT NULL                COMMENT '创建时间',
  PRIMARY KEY (id),
  KEY idx_receiver_read (receiver, is_read)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='运输管理-站内消息';

-- ------------------------------------------------------------
-- 10. 单号序号表（v1.8 起仅 TC 发号；TN 前缀停用但保留）
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS bidb.ops_tms_seq (
  seq_date DATE        NOT NULL COMMENT '日期',
  prefix   VARCHAR(2)  NOT NULL COMMENT '前缀：TC（调度单）；TN 已停用保留',
  next_no  INT         NOT NULL DEFAULT 0 COMMENT '当日下一个序号',
  PRIMARY KEY (seq_date, prefix)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='运输管理-单号序号表';
