-- ============================================================
-- 供应链控制塔 - 现场服务工单 建表脚本
-- 目标库：bidb
-- 5 张表：工单主表 / 流转记录 / 附件 / 站内消息 / 工单号序号表
-- 执行方式：用 bidb 库的执行权限手工执行本脚本（可重复执行）
-- 对应文档：deploy/现场服务工单与运输管理_数据库文档.md
-- ============================================================

-- ------------------------------------------------------------
-- 1. 工单主表
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS bidb.ops_wo_order (
  id              BIGINT        NOT NULL AUTO_INCREMENT COMMENT '主键',
  wo_no           VARCHAR(32)   NOT NULL                COMMENT '工单号 FS-YYYYMMDD-NNNN',
  wo_type         TINYINT       NOT NULL DEFAULT 1      COMMENT '服务类型：1=安装 2=维修 3=保养 4=其它',
  wo_type_other   VARCHAR(100)  NOT NULL DEFAULT ''     COMMENT '其它类型说明（wo_type=4 时必填）',
  title           VARCHAR(200)  NOT NULL                COMMENT '标题',
  description     TEXT                                  COMMENT '问题描述 / 安装或保养要求',
  brand           VARCHAR(128)  NOT NULL DEFAULT ''     COMMENT '门店品牌字典值（/api/dict/brands 的 value）',
  brand_name      VARCHAR(128)  NOT NULL DEFAULT ''     COMMENT '品牌显示名冗余',
  brand_id        VARCHAR(64)   NOT NULL DEFAULT ''     COMMENT '品牌主数据 brandid，可选',
  site_type       TINYINT       NOT NULL DEFAULT 1      COMMENT '服务地点类型：1=门店 2=办公室',
  store_no        VARCHAR(50)   NOT NULL DEFAULT ''     COMMENT '门店店号（site_type=1 必填，系统按店号带出名称/地址/联系人/电话）',
  store_name      VARCHAR(200)  NOT NULL DEFAULT ''     COMMENT '门店名称，系统自动带出并冗余',
  office_name     VARCHAR(200)  NOT NULL DEFAULT ''     COMMENT '办公室名称（site_type=2 手工录入）',
  office_address  VARCHAR(300)  NOT NULL DEFAULT ''     COMMENT '办公室地址（site_type=2 手工录入）',
  service_address VARCHAR(300)  NOT NULL                COMMENT '上门地址（必填）：门店自动带出 / 办公室手工录入',
  contact_name    VARCHAR(50)   NOT NULL                COMMENT '现场联系人（必填）：门店自动带出 / 办公室手工录入',
  contact_phone   VARCHAR(30)   NOT NULL                COMMENT '现场电话（必填）：门店自动带出 / 办公室手工录入',
  customer_name   VARCHAR(200)  NOT NULL DEFAULT ''     COMMENT '客户 / 门店 / 单位',
  device_info     VARCHAR(300)  NOT NULL DEFAULT ''     COMMENT '设备型号 / 资产编号',
  expected_date   DATE          DEFAULT NULL            COMMENT '期望上门日期',
  priority        TINYINT       NOT NULL DEFAULT 3      COMMENT '优先级：1=紧急 2=高 3=中 4=低',
  status          TINYINT       NOT NULL DEFAULT 1      COMMENT '状态：1待派工 2已派工 3服务中 4待关单 5已关单 6已取消',
  reporter        VARCHAR(50)   NOT NULL                COMMENT '申请人 usercode',
  reporter_name   VARCHAR(200)  NOT NULL DEFAULT ''     COMMENT '申请人姓名冗余',
  assignee        VARCHAR(50)   NOT NULL DEFAULT ''     COMMENT '改造师傅 usercode',
  assignee_name   VARCHAR(200)  NOT NULL DEFAULT ''     COMMENT '改造师傅姓名冗余',
  assigned_by     VARCHAR(50)   NOT NULL DEFAULT ''     COMMENT '派工人 usercode',
  assigned_time   DATETIME      DEFAULT NULL            COMMENT '派工时间',
  scheduled_date  DATE          DEFAULT NULL            COMMENT '派工上门日期',
  scheduled_slot  VARCHAR(20)   NOT NULL DEFAULT ''     COMMENT '上门时间段',
  dispatch_remark VARCHAR(500)  NOT NULL DEFAULT ''     COMMENT '派工备注',
  checkin_time    DATETIME      DEFAULT NULL            COMMENT '到场打卡时间（服务端）',
  checkin_lng     DECIMAL(10,6) DEFAULT NULL            COMMENT '打卡经度',
  checkin_lat     DECIMAL(10,6) DEFAULT NULL            COMMENT '打卡纬度',
  checkin_accuracy DECIMAL(10,2) DEFAULT NULL           COMMENT '定位精度（米）',
  checkin_address VARCHAR(300)  NOT NULL DEFAULT ''     COMMENT '定位附带地址描述',
  checkin_remark  VARCHAR(500)  NOT NULL DEFAULT ''     COMMENT '到场备注',
  finish_time     DATETIME      DEFAULT NULL            COMMENT '标记完成时间',
  finish_remark   VARCHAR(1000) NOT NULL DEFAULT ''     COMMENT '完成说明 / 处理结果',
  finish_lng      DECIMAL(10,6) DEFAULT NULL            COMMENT '完成经度',
  finish_lat      DECIMAL(10,6) DEFAULT NULL            COMMENT '完成纬度',
  photo_count     INT           NOT NULL DEFAULT 0      COMMENT '有效成果照片数',
  closed_by       VARCHAR(50)   NOT NULL DEFAULT ''     COMMENT '关单人 usercode',
  closed_time     DATETIME      DEFAULT NULL            COMMENT '关单时间',
  close_remark    VARCHAR(500)  NOT NULL DEFAULT ''     COMMENT '关单备注',
  created_time    DATETIME      NOT NULL                COMMENT '创建时间',
  updated_time    DATETIME      NOT NULL                COMMENT '更新时间',
  PRIMARY KEY (id),
  UNIQUE KEY uk_wo_no (wo_no),
  KEY idx_status (status),
  KEY idx_wo_type (wo_type),
  KEY idx_brand (brand),
  KEY idx_store_no (store_no),
  KEY idx_reporter (reporter),
  KEY idx_assignee (assignee),
  KEY idx_scheduled (scheduled_date),
  KEY idx_created (created_time),
  KEY idx_assignee_status (assignee, status),
  KEY idx_status_date (status, scheduled_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='现场服务工单-工单主表';

-- ------------------------------------------------------------
-- 2. 流转记录
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS bidb.ops_wo_log (
  id           BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
  wo_id        BIGINT       NOT NULL                COMMENT '工单ID',
  action       VARCHAR(30)  NOT NULL                COMMENT '动作：create/assign/reassign/checkin/finish/close/reject/cancel/void/upload_photo',
  action_name  VARCHAR(50)  NOT NULL DEFAULT ''     COMMENT '动作显示名',
  from_status  TINYINT      DEFAULT NULL            COMMENT '变更前状态',
  to_status    TINYINT      DEFAULT NULL            COMMENT '变更后状态',
  operator     VARCHAR(50)  NOT NULL DEFAULT ''     COMMENT '操作人 usercode',
  operator_name VARCHAR(200) NOT NULL DEFAULT ''    COMMENT '操作人姓名',
  content      TEXT                                 COMMENT '内容（含打卡坐标摘要 / 水印文本）',
  created_time DATETIME     NOT NULL                COMMENT '操作时间',
  PRIMARY KEY (id),
  KEY idx_wo_time (wo_id, created_time)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='现场服务工单-流转记录';

-- ------------------------------------------------------------
-- 3. 附件 / 照片
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS bidb.ops_wo_attachment (
  id              BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
  wo_id           BIGINT       NOT NULL                COMMENT '工单ID',
  file_kind       VARCHAR(20)  NOT NULL                COMMENT '类型：APPLY申请附件 RESULT成果照片',
  file_name       VARCHAR(255) NOT NULL                COMMENT '原始文件名',
  file_path       VARCHAR(500) NOT NULL                COMMENT 'MinIO object_key（水印图或压缩图）',
  file_size       INT          NOT NULL DEFAULT 0      COMMENT '文件大小（字节）',
  file_type       VARCHAR(50)  NOT NULL DEFAULT ''     COMMENT 'MIME类型',
  raw_path        VARCHAR(500) NOT NULL DEFAULT ''     COMMENT '原始未加水印图 MinIO object_key',
  is_watermarked  TINYINT      NOT NULL DEFAULT 0      COMMENT '是否已叠加水印：1是 0否',
  watermark_text  VARCHAR(500) NOT NULL DEFAULT ''     COMMENT '水印内容快照',
  photo_lng       DECIMAL(10,6) DEFAULT NULL           COMMENT '拍摄经度',
  photo_lat       DECIMAL(10,6) DEFAULT NULL           COMMENT '拍摄纬度',
  photo_taken_at  DATETIME     DEFAULT NULL            COMMENT '服务端记录的拍摄时间',
  capture_source  VARCHAR(20)  NOT NULL DEFAULT 'camera' COMMENT '来源：camera/album',
  uploader        VARCHAR(50)  NOT NULL DEFAULT ''     COMMENT '上传人 usercode',
  is_valid        TINYINT      NOT NULL DEFAULT 1      COMMENT '是否有效：1有效 0作废留痕',
  created_time    DATETIME     NOT NULL                COMMENT '上传时间',
  PRIMARY KEY (id),
  KEY idx_wo_kind (wo_id, file_kind),
  KEY idx_wo_valid (wo_id, is_valid)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='现场服务工单-附件与成果照片';

-- ------------------------------------------------------------
-- 4. 站内消息
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS bidb.ops_wo_message (
  id           BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
  receiver     VARCHAR(50)  NOT NULL                COMMENT '接收人 usercode',
  wo_id        BIGINT       NOT NULL                COMMENT '工单ID',
  type         VARCHAR(30)  NOT NULL                COMMENT '类型：NEW/ASSIGNED/REASSIGNED/CHECKED_IN/COMPLETED/CLOSED/REJECTED/CANCELLED/VOIDED',
  title        VARCHAR(200) NOT NULL                COMMENT '标题',
  content      VARCHAR(1000) NOT NULL DEFAULT ''    COMMENT '内容',
  is_read      TINYINT      NOT NULL DEFAULT 0      COMMENT '是否已读：1是 0否',
  created_time DATETIME     NOT NULL                COMMENT '创建时间',
  PRIMARY KEY (id),
  KEY idx_receiver_read (receiver, is_read)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='现场服务工单-站内消息';

-- ------------------------------------------------------------
-- 5. 工单号序号表
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS bidb.ops_wo_seq (
  seq_date DATE NOT NULL                COMMENT '日期',
  next_no  INT  NOT NULL DEFAULT 0      COMMENT '当日下一个序号',
  PRIMARY KEY (seq_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='现场服务工单-工单号序号表';
