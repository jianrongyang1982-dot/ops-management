-- ============================================================
-- 集装箱跟踪：清理「还柜日期(rcvedate) = 提空箱日期(stspdate)」的历史脏数据
-- 目标库：bidb（DBA / 用户手工执行）
--
-- 背景：
--   旧版 parse_tracking() 只覆盖「本次响应里出现的事件字段」，从不清空历史残留值，
--   导致某些票在没有 RCVE(还空箱) / LOBD(装船) 事件时，库里仍保留旧日期，
--   界面链路条因此显示出飞驼并未返回的「还柜 / 装船」日期。
--   典型：柜号 ESDU6092747（bl=NGBK38490），飞驼事件只有
--         STSP 2026-10-19、GITM、DLPT 2026-10-29、… 无 LOBD 无 RCVE，
--         但库里 rcvedate=2026-10-19(=提空箱日)、loaddate=2026-10-29(=离港日)。
--
--   代码已修复为「四个里程碑日期以本次响应为准，缺失即写 NULL」。
--   新数据在下次同步时会自动纠正；本脚本仅用于一次性清理存量错误值。
--
--   ★ 首选做法：在「集装箱跟踪」页对下列 7 条记录逐条点「同步」按钮，
--     用修复后的代码从飞驼实时重取，一次性把 stsp/load/stcs/rcve 全部对齐
--     （同时会回填 booking_status 等）。本脚本是「无法重新查询时」的兜底。
--
--   涉及记录（rcvedate 与 stspdate 相同的 7 条，多为 auto 同步写入）：
--     id=42  ESDU4143260  NGBY30063  stsp=2026-10-14
--     id=43  ESDU4399499  NGBY30072  stsp=2026-10-14
--     id=47  FFAU4572964  NGBK38492  stsp=2026-10-15
--     id=48  ESDU4120670  NGBK38493  stsp=2026-10-16
--     id=52  ESDU6092747  NGBK38490  stsp=2026-10-19
--     id=53  ESDU4232562  NGBK38491  stsp=2026-10-19
--     id=71  ESDU4250864  NGBY30389  stsp=2026-11-09
-- ============================================================

-- 1) 执行前核对（只读）：应返回上述 7 条
SELECT id, bl, container_no, stspdate, loaddate, stcsdate, rcvedate
FROM transit_containers
WHERE rcvedate IS NOT NULL AND stspdate IS NOT NULL AND rcvedate = stspdate
ORDER BY id;

-- 2) 清理：空箱不可能在提空箱同一天就还回，rcvedate=stspdate 必为脏数据
UPDATE transit_containers
SET rcvedate = NULL
WHERE rcvedate IS NOT NULL AND stspdate IS NOT NULL AND rcvedate = stspdate;

-- 3) 执行后复核（只读）：应返回 0 行
SELECT id, bl, container_no, stspdate, loaddate, stcsdate, rcvedate
FROM transit_containers
WHERE rcvedate IS NOT NULL AND stspdate IS NOT NULL AND rcvedate = stspdate
ORDER BY id;

-- 说明：loaddate(装船) 若同样无 LOBD 事件却被写入了离港(DLPT)日期，
--       本脚本不强行置空（缺少逐票 API 证据）；请对该票点「同步」由修复后代码纠正。
