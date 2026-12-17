-- =====================================================================
-- 通知「232」接收范围纠偏：仅保留 yjr(杨建荣) 一名接收人（2026-12-17）
-- 背景：
--   该通知原有接收范围「部门 IT DEPT + 角色 普通员工 + 人员 yjr」，
--   旧逻辑取并集 -> 34 人收到；但业务上应仅 yjr 收到。
--   已将后端规则改为「指定人员时仅发给所选人员，忽略部门/角色」。
-- 本脚本修复历史数据：
--   1) 删除该通知除 yjr 外的全部回执；
--   2) 接收范围明细只保留「人员 yjr」，去掉部门/角色；
--   3) 通知表 scope_text 更正为「人员:杨建荣」。
-- 目标库：bidb。按标题 '232' 定位（如标题唯一性不足，请改用 id 定位）。
-- 执行：由用户手工执行；AI 不落库。**执行前建议先备份/确认下影响行数。**
-- =====================================================================

-- 0) 预览：确认命中的通知及其 id
-- SELECT id, title, scope_text FROM bidb.ops_notice WHERE title = '232';

-- 1) 回执：仅保留 yjr
DELETE FROM bidb.ops_notice_receipt
 WHERE notice_id IN (SELECT id FROM bidb.ops_notice WHERE title = '232')
   AND usercode <> 'yjr';

-- 2) 接收范围明细：仅保留 user 类型（yjr），删除部门/角色
DELETE FROM bidb.ops_notice_scope
 WHERE notice_id IN (SELECT id FROM bidb.ops_notice WHERE title = '232')
   AND scope_type <> 'user';

-- 3) 通知表冗余范围文案同步
UPDATE bidb.ops_notice
   SET scope_text = '人员:杨建荣', updated_time = NOW()
 WHERE title = '232';

-- 4) 校验：回执应仅剩 1 条(yjr)，范围应仅 1 条(user)
-- SELECT r.notice_id, r.usercode, r.username FROM bidb.ops_notice_receipt r
--   JOIN bidb.ops_notice n ON n.id=r.notice_id WHERE n.title='232';
-- SELECT s.notice_id, s.scope_type, s.scope_value, s.scope_name FROM bidb.ops_notice_scope s
--   JOIN bidb.ops_notice n ON n.id=s.notice_id WHERE n.title='232';
