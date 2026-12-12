-- ============================================================
-- 【数据修复】还原 transit_containers.id = 33 (ESDU4078816) 的里程碑日期
-- 目标库：与 transit_containers 同库（本地 dev=ipcmdb；用户手工执行）
--
-- 背景：一次本地校验用例误触发了回写，把该记录 stspdate/loaddate/stcsdate
--       覆盖为空，并把 statusEsti 改成了仅含 RCVE 的映射。以下按误改前的
--       原始值（截图与查询快照确认：提空柜 2026-09-30 / 装船 2026-10-10 /
--       提柜 2026-11-22）精确还原。
--   受影响列：stspdate、loaddate、stcsdate、statusEsti、modifier
--   plandate(2026-11-21)/acdate(2026-11-21)/rcvedate(2026-11-23) 未被破坏，保持不变。
--
-- 执行前可先核对当前值：
--   SELECT stspdate,loaddate,stcsdate,statusEsti,modifier FROM transit_containers WHERE id=33;
-- ============================================================

UPDATE transit_containers
SET stspdate   = '2026-09-30 00:00:00',
    loaddate   = '2026-10-10 00:00:00',
    stcsdate   = '2026-11-22 00:00:00',
    statusEsti = '{"STSP":"N","LOBD":"N","STCS":"N","RCVE":"N","PLAN":"Y","ACTUAL":"N"}',
    modifier   = 'auto'
WHERE id = 33;

-- 验证：
-- SELECT stspdate,loaddate,stcsdate,statusEsti,modifier FROM transit_containers WHERE id=33;
