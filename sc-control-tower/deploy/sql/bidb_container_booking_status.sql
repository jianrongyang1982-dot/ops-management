-- ============================================================
-- 集装箱跟踪：新增「订舱状态」字段（飞驼 booking 返回）
-- 目标库：bidb（DBA / 用户手工执行）
--
-- 说明：
--   飞驼海运查询返回若含 booking.bookingStatus == 'Cancelled'（bookingStatusCn='订舱已取消'），
--   系统会把该状态回写到这两列，页面据此标注「订舱已取消」并提醒人员去修改新的订舱单号。
--   1. booking_status    ：英文状态码（Cancelled 等）
--   2. booking_status_cn ：中文描述（订舱已取消 等）
--
-- 注意：OceanBase 不支持 ALTER TABLE ... ADD COLUMN IF NOT EXISTS。
--   若字段已存在，重复执行会报「Duplicate column」——可忽略，说明已添加。
--   执行前可先查：SHOW COLUMNS FROM transit_containers LIKE 'booking_status%';
-- ============================================================

ALTER TABLE transit_containers
  ADD COLUMN booking_status VARCHAR(32) NULL COMMENT '订舱状态码(Cancelled=已取消)';

ALTER TABLE transit_containers
  ADD COLUMN booking_status_cn VARCHAR(64) NULL COMMENT '订舱状态中文(订舱已取消)';

-- 验证：
-- SHOW COLUMNS FROM transit_containers LIKE 'booking_status%';
