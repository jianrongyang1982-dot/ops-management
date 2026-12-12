-- ============================================================
-- 集装箱跟踪：新增「离港日期」字段
-- 目标库：与 transit_containers 同库（本地 dev=ipcmdb，生产按实际 schema；用户手工执行）
--
-- 说明：
--   飞驼海运查询返回中的 DLPT（离港）事件时间会回写到 departdate 列；
--   若某票无 DLPT 事件，则回退取首段航线的 polAtd（实际离港）/ polEtd（预计离港）。
--   页「集装箱跟踪」新增「离港日期」列/卡片信息/链路节点即读取该字段。
--
-- 注意：OceanBase 不支持 ALTER TABLE ... ADD COLUMN IF NOT EXISTS。
--   若字段已存在，重复执行会报「Duplicate column」——可忽略，说明已添加。
--   执行前可先查：SHOW COLUMNS FROM transit_containers LIKE 'departdate';
-- ============================================================

ALTER TABLE transit_containers
  ADD COLUMN departdate DATE NULL COMMENT '离港日期(DLPT离港事件,回退首段polAtd/polEtd)';

-- 验证：
-- SHOW COLUMNS FROM transit_containers LIKE 'departdate';
