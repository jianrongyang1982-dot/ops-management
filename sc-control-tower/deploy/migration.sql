-- 数据库变更脚本
-- 1. 新增 voyage 字段（存飞驼返回的航次）
ALTER TABLE transit_containers
ADD COLUMN IF NOT EXISTS voyage varchar(50) DEFAULT NULL COMMENT '航次' AFTER ship_name;

-- 2. creator 字段确认为字符串类型（用户已改，此处仅为记录，若未改可执行）
-- ALTER TABLE transit_containers MODIFY COLUMN creator varchar(50) DEFAULT NULL COMMENT '创建人登录账号';

-- 3. 审计字段：更新人员 / 更新时间
--    飞驼请求成功后由 freightower_service.writeback 回写；定时任务等自动请求写 modifier='auto'，
--    人工单行「调用」写当前登录 usercode，人工编辑(PUT)同样回写。
--    MySQL 8 不支持 ADD COLUMN IF NOT EXISTS，如报错请去掉 IF NOT EXISTS 后单独执行。
ALTER TABLE transit_containers
ADD COLUMN IF NOT EXISTS modifier varchar(50) DEFAULT NULL COMMENT '更新人员(auto=自动请求)' AFTER createtime;
ALTER TABLE transit_containers
ADD COLUMN IF NOT EXISTS modifytime datetime DEFAULT NULL COMMENT '更新时间' AFTER modifier;

-- 4. 货物类型口径变更（2026-12-09）：cargotype 0=非商(非商品)、1=商品，与每周更新 Excel 的「商品/非商」列一致。
--    旧口径是 0=商品、1=非商品；历史存量数据若按旧口径写入，需要人工确认后再决定是否翻转：
--    UPDATE transit_containers SET cargotype = 1 - cargotype WHERE cargotype IN (0,1);
--    更稳妥的做法是重新导入每周更新 Excel：同一 BL+集装箱号+品牌 的记录只会覆盖 cargotype。
--    执行变更脚本后需重启后端（container_service.COLUMNS 在进程启动时读取一次）。

-- 5. 起运港统一存港区代码（2026-12-09）
--    数据库 pol 存飞驼 UN/LOCODE（CNSHA/CNNGB/CNSHK...），页面显示英文城市名（Shanghai/NINGBO/Shenzhen）。
--    历史数据可能是城市名（Excel 导入或人工录入），下面把常见城市名统一改成代码；
--    已是代码的行不受影响（LIKE 前缀匹配不到）。确认后再执行。
UPDATE transit_containers SET pol='CNSHA' WHERE UPPER(TRIM(pol)) LIKE 'SHANGHAI%';
UPDATE transit_containers SET pol='CNNGB' WHERE UPPER(TRIM(pol)) LIKE 'NINGBO%';
UPDATE transit_containers SET pol='CNYTN' WHERE UPPER(TRIM(pol)) LIKE 'YANTIAN%';
UPDATE transit_containers SET pol='CNSHK' WHERE UPPER(TRIM(pol)) LIKE 'SHENZHEN%';
UPDATE transit_containers SET pol='CNCWN' WHERE UPPER(TRIM(pol)) LIKE 'CHIWAN%';
UPDATE transit_containers SET pol='CNDCB' WHERE UPPER(TRIM(pol)) LIKE 'DACHAN%';
UPDATE transit_containers SET pol='CNNSA' WHERE UPPER(TRIM(pol)) LIKE 'NANSHA%';
UPDATE transit_containers SET pol='CNTAO' WHERE UPPER(TRIM(pol)) LIKE 'QINGDAO%';
UPDATE transit_containers SET pol='CNTXG' WHERE UPPER(TRIM(pol)) LIKE 'TIANJIN%';
UPDATE transit_containers SET pol='CNXMN' WHERE UPPER(TRIM(pol)) LIKE 'XIAMEN%';
UPDATE transit_containers SET pol='CNDLC' WHERE UPPER(TRIM(pol)) LIKE 'DALIAN%';
UPDATE transit_containers SET pol='CNWUH' WHERE UPPER(TRIM(pol)) LIKE 'WUHAN%';
UPDATE transit_containers SET pol='CNFOC' WHERE UPPER(TRIM(pol)) LIKE 'FUZHOU%';
UPDATE transit_containers SET pol='CNQZH' WHERE UPPER(TRIM(pol)) LIKE 'QINZHOU%';
UPDATE transit_containers SET pol='CNYIK' WHERE UPPER(TRIM(pol)) LIKE 'YINGKOU%';
UPDATE transit_containers SET pol='CNHMN' WHERE UPPER(TRIM(pol)) LIKE 'HAIMEN%';
