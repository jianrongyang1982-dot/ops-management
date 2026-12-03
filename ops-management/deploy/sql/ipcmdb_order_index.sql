-- ============================================================
-- 订货单查询 性能优化索引建议（ipcmdb 库）
-- ------------------------------------------------------------
-- 背景：
--   订货单查询（purchasechk → purchaseaskpool → prepurchaseref →
--   boxtrack → purchaseref → receipt → voucher）涉及多张大表聚合，
--   实测 7 天范围约 9-13 秒。经检查索引发现以下关联键无索引：
--     · purchaseaskpool.refsheetid      无索引（14.6 万行全表扫描）
--     · boxtrackitem.prepursheetid      无索引（35.4 万行全表扫描 + 临时表分组）
--     · boxtrack.refsheetid / containerno  无索引（条件过滤无法走索引）
--     · purchaseref(refsheetid,gdid)    仅有 refsheetid 单列索引，分组仍需临时表
--     · prepurchaseref(refsheetid,gdid,sheetid)  同上
--   表有 0 结尾的历史分表（如 purchaseaskpool0），同样需要加。
--
-- ⚠️ 执行前请与 DBA 评估：
--   1. 这些表为业务写入表，加索引会增加写入开销与存储占用。
--   2. 建议在业务低峰期执行，大表加索引可能锁表（MySQL 8 支持 Online DDL）。
--   3. 建议先在测试库验证效果再上生产。
-- ============================================================

-- 1) 审批池：按 refsheetid 过滤（配合 SQL 中的下推条件）
ALTER TABLE ipcmdb.purchaseaskpool  ADD INDEX idx_refsheetid (refsheetid);
ALTER TABLE ipcmdb.purchaseaskpool0 ADD INDEX idx_refsheetid (refsheetid);

-- 2) 箱单明细：按预采单号 + 商品分组
ALTER TABLE ipcmdb.boxtrackitem  ADD INDEX idx_prepursheetid_gdid (prepursheetid, gdid);
ALTER TABLE ipcmdb.boxtrackitem0 ADD INDEX idx_prepursheetid_gdid (prepursheetid, gdid);

-- 3) 箱单头：按 OB 单号 / 集装箱号过滤
ALTER TABLE ipcmdb.boxtrack  ADD INDEX idx_refsheetid (refsheetid);
ALTER TABLE ipcmdb.boxtrack  ADD INDEX idx_containerno (containerno);
ALTER TABLE ipcmdb.boxtrack0 ADD INDEX idx_refsheetid (refsheetid);
ALTER TABLE ipcmdb.boxtrack0 ADD INDEX idx_containerno (containerno);

-- 4) 采购通知单：按 refsheetid + gdid 分组（覆盖索引，避免回表）
ALTER TABLE ipcmdb.purchaseref  ADD INDEX idx_ref_gdid_sheet (refsheetid, gdid, sheetid);
ALTER TABLE ipcmdb.purchaseref0 ADD INDEX idx_ref_gdid_sheet (refsheetid, gdid, sheetid);

-- 5) 预采单参照：按 refsheetid + gdid + sheetid 分组
ALTER TABLE ipcmdb.prepurchaseref  ADD INDEX idx_ref_gdid_sheet (refsheetid, gdid, sheetid);
ALTER TABLE ipcmdb.prepurchaseref0 ADD INDEX idx_ref_gdid_sheet (refsheetid, gdid, sheetid);

-- 6) 验收单：按 checkdate 范围 + refsheetid 关联
ALTER TABLE ipcmdb.receipt  ADD INDEX idx_checkdate (checkdate);
ALTER TABLE ipcmdb.receipt0 ADD INDEX idx_checkdate (checkdate);

-- 验证索引是否生效（执行计划应出现 Using index / ref）：
-- EXPLAIN SELECT ... ;   -- 粘贴订货单查询 SQL

-- 回滚（如需）：
-- ALTER TABLE ipcmdb.purchaseaskpool DROP INDEX idx_refsheetid;
-- ALTER TABLE ipcmdb.boxtrackitem   DROP INDEX idx_prepursheetid_gdid;
-- ALTER TABLE ipcmdb.boxtrack       DROP INDEX idx_refsheetid;
-- ALTER TABLE ipcmdb.boxtrack       DROP INDEX idx_containerno;
-- ALTER TABLE ipcmdb.purchaseref    DROP INDEX idx_ref_gdid_sheet;
-- ALTER TABLE ipcmdb.prepurchaseref DROP INDEX idx_ref_gdid_sheet;
-- ALTER TABLE ipcmdb.receipt        DROP INDEX idx_checkdate;
