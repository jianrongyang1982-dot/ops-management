# -*- coding: utf-8 -*-
"""
订货单查询服务（只读）
======================
数据源：ipcmdb 库的采购/验收/箱单/凭证相关表（含 0 结尾的历史分表）。

说明：
  1. 本模块只有查询，无任何写操作。
  2. 查询条件全部参数化（命名参数），无注入风险。
  3. 服务端分页：用窗口函数一次查询同时拿到总记录数、全量合计和当前页数据，
     不设 10000 行硬上限，也不跑第二遍重查询。
"""
from typing import Any, Dict, List, Tuple
import time

from app.core import database as db
from app.core import order_sql_logger as flog

# 每页条数白名单
PAGE_SIZES = (20, 50, 100, 200)
DEFAULT_PAGE_SIZE = 50

# 合计字段（用窗口函数在全量结果上求和，不受分页影响）
DETAIL_TOTAL_FIELDS = ("request_qty", "approve_qty", "order_qty", "ship_qty", "receive_qty")
SUMMARY_TOTAL_FIELDS = ("sku_count",) + DETAIL_TOTAL_FIELDS

# 全量结果缓存：按查询条件缓存（不含分页参数）。
# CTE 涉及大表聚合，LIMIT 无法减少计算量，逐页重查每页都要 6-8 秒；
# 首次取全量后翻页直接从内存切片，毫秒级返回。
_CACHE: Dict[tuple, Tuple[float, List[Dict[str, Any]], Dict[str, float]]] = {}
_CACHE_TTL = 300
_CACHE_MAX = 10                 # 最多缓存 10 组条件（每组按 TAB 区分）
_FULL_CACHE_MAX_ROWS = 100000   # 超过此行数不缓存，避免内存占用过大

# 条件字段 -> (SQL 表达式, 参数名)
# 注意：chk_sheetid（验收单号）不放这里，改在最终 SELECT 外层过滤，
#       放在 CTE 内部会触发 OceanBase 4016 Internal error。
_T1_FIELDS = (
    ("gdid", "b.gdid"),
    ("barcode", "b.barcode"),
    ("shopid", "b.shopid"),
    ("venderid", "a.venderid"),
)


def _w(conds: List[str]) -> str:
    """拼 WHERE 片段，空条件时保持 1=1。"""
    return "1=1" + (" AND " + " AND ".join(conds) if conds else "")


def _build_sql(p: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
    """构建完整明细 SQL（不含 ORDER BY / LIMIT）与命名参数。"""
    args: Dict[str, Any] = {}

    # t1：验收单 + 明细（两段 UNION 共用同一组条件）
    t1 = ["a.checkdate >= %(date_from)s", "a.checkdate <= %(date_to)s"]
    args["date_from"] = p.get("date_from")
    args["date_to"] = p.get("date_to")
    for key, expr in _T1_FIELDS:
        val = p.get(key)
        if not val:
            continue
        # shopid 与库存查询一致支持多选：前端序列化为逗号分隔字符串，
        # 后端展开为 IN (...)；单个编码时语义与原来的等值查询完全一致。
        # 所有值都走命名占位符，不直接拼进 SQL。
        if key == "shopid":
            if isinstance(val, (list, tuple, set)):
                codes = [str(x).strip() for x in val if str(x).strip()]
            else:
                codes = [x.strip() for x in str(val).split(",") if x.strip()]
            codes = list(dict.fromkeys(codes))  # 去重且保持顺序
            if not codes:
                continue
            placeholders = ", ".join(f"%(shopid_{i})s" for i in range(len(codes)))
            t1.append(f"{expr} IN ({placeholders})")
            for i, code in enumerate(codes):
                args[f"shopid_{i}"] = code
        else:
            t1.append(f"{expr} = %({key})s")
            args[key] = val

    # t4：箱单（OB 单号 / 集装箱号）
    bx: List[str] = []
    if p.get("ob_sheetid"):
        bx.append("bx.refsheetid = %(ob_sheetid)s")
        args["ob_sheetid"] = p["ob_sheetid"]
    if p.get("containerno"):
        bx.append("bx.containerno = %(containerno)s")
        args["containerno"] = p["containerno"]

    # t3+t4：PO 单号
    t34: List[str] = []
    if p.get("po_sheetid"):
        t34.append("t3.sheetid = %(po_sheetid)s")
        args["po_sheetid"] = p["po_sheetid"]

    # t5：采购通知单号
    pn: List[str] = []
    if p.get("notice_sheetid"):
        pn.append("sheetid = %(notice_sheetid)s")
        args["notice_sheetid"] = p["notice_sheetid"]

    # t6：物流验收单号
    wh: List[str] = ["checker <> '切换导入'"]
    if p.get("wh_sheetid"):
        wh.append("a.sheetid = %(wh_sheetid)s")
        args["wh_sheetid"] = p["wh_sheetid"]

    # t8：凭证号
    vc: List[str] = []
    if p.get("voucher_code"):
        vc.append("v1.sheetid = %(voucher_code)s")
        args["voucher_code"] = p["voucher_code"]

    # 下游条件（箱单/PO/通知单/验收单/凭证）：指定了就必须命中，否则主表行仍会保留
    final: List[str] = []
    if p.get("chk_sheetid"):
        final.append("t_main.sheetid = %(chk_sheetid)s")
        args["chk_sheetid"] = p["chk_sheetid"]
    if p.get("ob_sheetid"):
        final.append("t34.OB_sheet_id IS NOT NULL")
    if p.get("containerno"):
        final.append("t34.containerno IS NOT NULL")
    if p.get("po_sheetid"):
        final.append("t34.SBHB_code IS NOT NULL")
    if p.get("notice_sheetid"):
        final.append("t5.refsheetid IS NOT NULL")
    if p.get("wh_sheetid"):
        final.append("t6.refsheetid IS NOT NULL")
    if p.get("voucher_code"):
        final.append("t8.refsheetid IS NOT NULL")
    final_where = _w(final)

    t1_where = _w(t1)
    bx_where = _w(bx)
    t34_where = _w(t34)
    pn_where = _w(pn)
    wh_where = _w(wh)
    vc_where = _w(vc)

    # 审批池下推：与 Pre_Pur_Ref 下推同时存在时，若再叠加验收单号过滤，
    # OceanBase 会报 4016 Internal error（CTE 链式引用的优化器缺陷）。
    # 有单号条件时跳过此下推（该场景主表只剩少量单据，下推收益也很小）。
    t2_push = (
        "" if p.get("chk_sheetid")
        else "WHERE refsheetid IN (SELECT sheetid FROM Po_Chk_Item)"
    )

    sql = f"""
WITH Po_Chk_Item AS (
    SELECT a.sheetid, a.venderid, a.vendername, b.brandname, b.shopid, b.shopname,
           b.gdid, b.barcode, b.gdname, b.vldqty AS request_qty,
           a.checkdate, a.deliverydate, a.editor, a.note AS remark
    FROM ipcmdb.purchasechk a
    LEFT JOIN ipcmdb.purchasechkitem b ON a.sheetid = b.sheetid AND a.entid = b.entid
    WHERE {t1_where}
    UNION
    SELECT a.sheetid, a.venderid, a.vendername, b.brandname, b.shopid, b.shopname,
           b.gdid, b.barcode, b.gdname, b.vldqty AS request_qty,
           a.checkdate, a.deliverydate, a.editor, a.note AS remark
    FROM ipcmdb.purchasechk0 a
    LEFT JOIN ipcmdb.purchasechkitem0 b ON a.sheetid = b.sheetid AND a.entid = b.entid
    WHERE {t1_where}
),
Po_Ask_Pool AS (
    SELECT gdid, GROUP_CONCAT(sheetid) AS sheetid, refsheetid, shopid, SUM(vldqty) AS approve_qty
    FROM ipcmdb.purchaseaskpool0
    {t2_push}
    GROUP BY gdid, shopid, refsheetid
    UNION
    SELECT gdid, GROUP_CONCAT(sheetid) AS sheetid, refsheetid, shopid, SUM(vldqty) AS approve_qty
    FROM ipcmdb.purchaseaskpool
    {t2_push}
    GROUP BY gdid, shopid, refsheetid
),
T_Main AS (
    SELECT t1.*, t2.approve_qty, t2.sheetid AS SBHB_code
    FROM Po_Chk_Item t1
    LEFT JOIN Po_Ask_Pool t2
        ON t1.sheetid = t2.refsheetid AND t1.gdid = t2.gdid AND t1.shopid = t2.shopid
),
Pre_Pur_Ref AS (
    SELECT refsheetid, gdid, sheetid, SUM(refvldqty) AS order_qty
    FROM ipcmdb.prepurchaseref
    WHERE refsheetid IN (SELECT sheetid FROM Po_Ask_Pool)
    GROUP BY refsheetid, gdid, sheetid
    UNION ALL
    SELECT refsheetid, gdid, sheetid, SUM(refvldqty) AS order_qty
    FROM ipcmdb.prepurchaseref0
    WHERE refsheetid IN (SELECT sheetid FROM Po_Ask_Pool)
    GROUP BY refsheetid, gdid, sheetid
),
Box_Track_Agg AS (
    SELECT x.prepursheetid, x.gdid,
           GROUP_CONCAT(DISTINCT x.sheetid) AS logistic_track_order,
           GROUP_CONCAT(DISTINCT x.warehousebinno) AS warehousebinno,
           GROUP_CONCAT(DISTINCT x.containerno) AS containerno,
           GROUP_CONCAT(DISTINCT x.refsheetid) AS OB_sheet_id,
           SUM(x.qty) AS ship_qty,
           SUM(x.receive_qty) AS box_qty
    FROM (
        SELECT tr.prepursheetid, tr.gdid, tr.qty, bx.sheetid, tr.warehousebinno, bx.containerno,
               CASE WHEN bx.flag = 100 AND containerstatus = 100 THEN tr.qty ELSE 0 END AS receive_qty,
               bx.refsheetid
        FROM ipcmdb.boxtrackitem tr
        INNER JOIN ipcmdb.boxtrack bx ON tr.sheetid = bx.sheetid AND tr.entId = bx.entId
        WHERE {bx_where}
        UNION ALL
        SELECT tr.prepursheetid, tr.gdid, tr.qty, bx.sheetid, tr.warehousebinno, bx.containerno,
               CASE WHEN bx.flag = 100 AND containerstatus = 100 THEN tr.qty ELSE 0 END AS receive_qty,
               bx.refsheetid
        FROM ipcmdb.boxtrackitem0 tr
        INNER JOIN ipcmdb.boxtrack0 bx ON tr.sheetid = bx.sheetid AND tr.entId = bx.entId
        WHERE {bx_where}
    ) x
    GROUP BY x.prepursheetid, x.gdid
),
T34 AS (
    SELECT t3.refsheetid AS SBHB_code, t3.gdid,
           GROUP_CONCAT(t3.sheetid) AS PO_Sheet_code,
           SUM(t3.order_qty) AS order_qty,
           GROUP_CONCAT(DISTINCT t4.logistic_track_order) AS logistic_track_order,
           GROUP_CONCAT(DISTINCT t4.warehousebinno) AS warehousebinno,
           GROUP_CONCAT(DISTINCT t4.containerno) AS containerno,
           GROUP_CONCAT(DISTINCT t4.OB_sheet_id) AS OB_sheet_id,
           SUM(t4.ship_qty) AS ship_qty,
           SUM(t4.box_qty) AS boxqty
    FROM Pre_Pur_Ref t3
    LEFT JOIN Box_Track_Agg t4 ON t3.sheetid = t4.prepursheetid AND t3.gdid = t4.gdid
    WHERE {t34_where}
    GROUP BY t3.refsheetid, t3.gdid
),
Purchase_Notice AS (
    SELECT refsheetid, gdid, GROUP_CONCAT(DISTINCT sheetid) AS purchase_notice_sheet
    FROM ipcmdb.purchaseref WHERE {pn_where} GROUP BY refsheetid, gdid
    UNION
    SELECT refsheetid, gdid, GROUP_CONCAT(DISTINCT sheetid) AS purchase_notice_sheet
    FROM ipcmdb.purchaseref0 WHERE {pn_where} GROUP BY refsheetid, gdid
),
Wh_Receipt AS (
    SELECT a.refsheetid, b.gdid, MAX(checkdate) AS WH_check_date,
           GROUP_CONCAT(DISTINCT a.sheetid) AS WH_sheet_id, MAX(flag) AS WH_flag,
           SUM(qty) AS WH_receive_qty,
           SUM(CASE WHEN b.placeid <> '000000' THEN qty ELSE 0 END) AS other_location_receive
    FROM ipcmdb.receipt a
    LEFT JOIN ipcmdb.receiptitem b ON a.sheetid = b.sheetid
    WHERE {wh_where}
    GROUP BY a.refsheetid, b.gdid
    UNION ALL
    SELECT a.refsheetid, b.gdid, MAX(checkdate) AS WH_check_date,
           GROUP_CONCAT(DISTINCT a.sheetid) AS WH_sheet_id, MAX(flag) AS WH_flag,
           SUM(qty) AS WH_receive_qty,
           SUM(CASE WHEN b.placeid <> '000000' THEN qty ELSE 0 END) AS other_location_receive
    FROM ipcmdb.receipt0 a
    LEFT JOIN ipcmdb.receiptitem0 b ON a.sheetid = b.sheetid
    WHERE {wh_where}
    GROUP BY a.refsheetid, b.gdid
),
Voucher_Agg AS (
    SELECT v1.refsheetid, GROUP_CONCAT(v1.sheetid) AS voucher_code,
           GROUP_CONCAT(v2.cwaccountno) AS voucher_sheetid
    FROM accdb.voucherex0 v1 LEFT JOIN accdb.voucher0 v2 ON v1.sheetid = v2.sheetid
    WHERE {vc_where} GROUP BY v1.refsheetid
    UNION
    SELECT v1.refsheetid, GROUP_CONCAT(v1.sheetid) AS voucher_code,
           GROUP_CONCAT(v2.cwaccountno) AS voucher_sheetid
    FROM accdb.voucherex v1 LEFT JOIN accdb.voucher v2 ON v1.sheetid = v2.sheetid
    WHERE {vc_where} GROUP BY v1.refsheetid
)
SELECT
    t_main.*,
    t34.PO_Sheet_code, t34.order_qty, t34.logistic_track_order,
    t34.warehousebinno, t34.containerno,
    IFNULL(t34.ship_qty, 0) AS ship_qty,
    IFNULL(t6.WH_receive_qty, 0) AS receive_qty,
    t6.other_location_receive, t34.OB_sheet_id,
    CASE
        WHEN t34.ship_qty IS NULL OR t34.ship_qty = 0 THEN 'un_shipped'
        WHEN t34.ship_qty >= t34.order_qty THEN 'full_shipped'
        ELSE 'part_shipped'
    END AS ship_status,
    CASE
        WHEN t6.WH_receive_qty IS NULL OR t6.WH_receive_qty = 0 THEN 'un_received'
        WHEN t6.WH_receive_qty >= t34.ship_qty THEN 'fully_received'
        ELSE 'part_received'
    END AS received_status,
    t5.purchase_notice_sheet, t6.WH_check_date, t6.WH_sheet_id, t7.sub_brand,
    t8.voucher_code, t8.voucher_sheetid, NULL AS yiwu_outbound_date
FROM T_Main t_main
LEFT JOIN T34 t34 ON t_main.SBHB_code = t34.SBHB_code AND t_main.gdid = t34.gdid
LEFT JOIN Purchase_Notice t5 ON t_main.SBHB_code = t5.refsheetid AND t_main.gdid = t5.gdid
LEFT JOIN Wh_Receipt t6 ON t5.purchase_notice_sheet = t6.refsheetid AND t5.gdid = t6.gdid
LEFT JOIN bidb.dim_goods_category_detail t7 ON t_main.gdid = t7.gdid
LEFT JOIN Voucher_Agg t8 ON t6.WH_sheet_id = t8.refsheetid
WHERE {final_where}
"""
    return sql, args


def _num(v: Any) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


def _merge_set(store: Dict[str, set], key: str, val: Any) -> None:
    if val in (None, ""):
        return
    for part in str(val).split(","):
        part = part.strip()
        if part:
            store.setdefault(key, set()).add(part)


def _aggregate(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """按验收单号汇总（TAB1：只到单据 + 数量，不含商品明细）。"""
    out: Dict[str, Dict[str, Any]] = {}
    for r in rows:
        sid = str(r.get("sheetid") or "")
        if not sid:
            continue
        s = out.get(sid)
        if s is None:
            s = {
                "sheetid": sid,
                "venderid": r.get("venderid"),
                "vendername": r.get("vendername"),
                "checkdate": r.get("checkdate"),
                "deliverydate": r.get("deliverydate"),
                "editor": r.get("editor"),
                "remark": r.get("remark"),
                "sku_count": 0,
                "request_qty": 0.0,
                "approve_qty": 0.0,
                "order_qty": 0.0,
                "ship_qty": 0.0,
                "receive_qty": 0.0,
                "_skus": set(),
                "_containerno": set(),
                "_ob": set(),
                "_po": set(),
                "_notice": set(),
                "_wh": set(),
            }
            out[sid] = s
        s["_skus"].add(str(r.get("gdid") or ""))
        s["request_qty"] += _num(r.get("request_qty"))
        s["approve_qty"] += _num(r.get("approve_qty"))
        s["order_qty"] += _num(r.get("order_qty"))
        s["ship_qty"] += _num(r.get("ship_qty"))
        s["receive_qty"] += _num(r.get("receive_qty"))
        _merge_set(s, "_containerno", r.get("containerno"))
        _merge_set(s, "_ob", r.get("OB_sheet_id"))
        _merge_set(s, "_po", r.get("PO_Sheet_code"))
        _merge_set(s, "_notice", r.get("purchase_notice_sheet"))
        _merge_set(s, "_wh", r.get("WH_sheet_id"))

    result = []
    for s in out.values():
        s["sku_count"] = len([x for x in s.pop("_skus") if x])
        s["containerno"] = ",".join(sorted(s.pop("_containerno")))
        s["OB_sheet_id"] = ",".join(sorted(s.pop("_ob")))
        s["PO_Sheet_code"] = ",".join(sorted(s.pop("_po")))
        s["purchase_notice_sheet"] = ",".join(sorted(s.pop("_notice")))
        s["WH_sheet_id"] = ",".join(sorted(s.pop("_wh")))
        result.append(s)
    result.sort(key=lambda x: x["sheetid"])
    return result


def _summary_core_sql(base_sql: str) -> str:
    """单据汇总核心 SQL：按验收单号聚合（与旧版 Python 聚合口径一致）。"""
    return f"""
    SELECT z.sheetid,
           MAX(z.venderid) AS venderid, MAX(z.vendername) AS vendername,
           MAX(z.checkdate) AS checkdate, MAX(z.deliverydate) AS deliverydate,
           MAX(z.editor) AS editor, MAX(z.remark) AS remark,
           COUNT(DISTINCT z.gdid) AS sku_count,
           SUM(z.request_qty) AS request_qty,
           SUM(z.approve_qty) AS approve_qty,
           SUM(z.order_qty) AS order_qty,
           SUM(z.ship_qty) AS ship_qty,
           SUM(z.receive_qty) AS receive_qty,
           GROUP_CONCAT(DISTINCT z.containerno ORDER BY z.containerno SEPARATOR ',') AS containerno,
           GROUP_CONCAT(DISTINCT z.OB_sheet_id ORDER BY z.OB_sheet_id SEPARATOR ',') AS OB_sheet_id,
           GROUP_CONCAT(DISTINCT z.PO_Sheet_code ORDER BY z.PO_Sheet_code SEPARATOR ',') AS PO_Sheet_code,
           GROUP_CONCAT(DISTINCT z.purchase_notice_sheet ORDER BY z.purchase_notice_sheet SEPARATOR ',') AS purchase_notice_sheet,
           GROUP_CONCAT(DISTINCT z.WH_sheet_id ORDER BY z.WH_sheet_id SEPARATOR ',') AS WH_sheet_id
    FROM ({base_sql}) z
    GROUP BY z.sheetid"""


def _build_full_sql(base_sql: str, tab: str) -> str:
    """不分页的完整查询（首次取数与导出共用）。"""
    if tab == "summary":
        return _summary_core_sql(base_sql) + "\nORDER BY sheetid"
    return f"SELECT z.* FROM ({base_sql}) z ORDER BY sheetid, gdid"


def _compute_totals(rows: List[Dict[str, Any]], tab: str) -> Dict[str, float]:
    """在 Python 中对全量结果求合计（已取全量，无需窗口函数）。"""
    fields = DETAIL_TOTAL_FIELDS if tab == "detail" else SUMMARY_TOTAL_FIELDS
    return {f: sum(_num(r.get(f)) for r in rows) for f in fields}


def _cache_key(params: Dict[str, Any], tab: str) -> tuple:
    """缓存 key 只含查询条件与 TAB，不含分页参数与强制刷新标记。"""
    return (
        tab,
        tuple(sorted(
            (k, str(v)) for k, v in params.items()
            if k not in ("page", "page_size", "_nocache", "tab") and v not in (None, "")
        )),
    )


def _get_full_rows(params: Dict[str, Any], tab: str, user: str = "",
                   force: bool = False, t_start: float = None):
    """
    取全量结果：首次查库，之后命中缓存直接复用。
    返回 (rows_all, totals, cached, sql_elapsed, full_sql)。
    """
    t_start = t_start if t_start is not None else time.time()
    ck = _cache_key(params, tab)
    now = time.time()
    hit = _CACHE.get(ck)
    if hit and not force and now - hit[0] < _CACHE_TTL:
        return hit[1], hit[2], True, 0.0, ""

    base_sql, args = _build_sql(params)
    full_sql = _build_full_sql(base_sql, tab)
    t_sql = time.time()
    try:
        rows_all = db.fetch_all(full_sql, args)
    except Exception as exc:
        flog.log_query(
            user=user, sql_elapsed=time.time() - t_sql,
            total_elapsed=time.time() - t_start,
            rows=0, params=params, sql=full_sql, error=str(exc),
        )
        raise
    sql_elapsed = time.time() - t_sql
    totals = _compute_totals(rows_all, tab)

    # 缓存全量结果（超出上限时淘汰最早一组），数据量过大则不缓存
    if len(rows_all) <= _FULL_CACHE_MAX_ROWS:
        if len(_CACHE) >= _CACHE_MAX:
            oldest = min(_CACHE.items(), key=lambda kv: kv[1][0])
            _CACHE.pop(oldest[0], None)
        _CACHE[ck] = (now, rows_all, totals)
    return rows_all, totals, False, sql_elapsed, full_sql


def _parse_paging(params: Dict[str, Any]) -> tuple:
    """解析并校验分页参数。"""
    try:
        page = max(1, int(params.get("page") or 1))
    except (TypeError, ValueError):
        page = 1
    try:
        page_size = int(params.get("page_size") or DEFAULT_PAGE_SIZE)
    except (TypeError, ValueError):
        page_size = DEFAULT_PAGE_SIZE
    if page_size not in PAGE_SIZES:
        page_size = DEFAULT_PAGE_SIZE
    return page, page_size


def query_purchase_order(params: Dict[str, Any], user: str = "") -> Dict[str, Any]:
    """
    订货单查询：按条件缓存全量结果，翻页从内存切片（毫秒级）。
    返回 { rows, total, page, page_size, totals, tab, cached }
    每次调用都会写入 logs/order_sql.log（含耗时/SQL/参数，慢查询标记 WARNING）。
    """
    t_start = time.time()
    tab = "detail" if params.get("tab") == "detail" else "summary"
    page, page_size = _parse_paging(params)

    force = bool(params.get("_nocache"))
    rows_all, totals, cached, sql_elapsed, full_sql = _get_full_rows(
        params, tab, user=user, force=force, t_start=t_start
    )

    total = len(rows_all)
    start = (page - 1) * page_size
    page_rows = rows_all[start:start + page_size]
    result = {
        "rows": page_rows,
        "total": total,
        "page": page,
        "page_size": page_size,
        "totals": totals,
        "tab": tab,
    }

    flog.log_query(
        user=user, sql_elapsed=sql_elapsed, total_elapsed=time.time() - t_start,
        rows=len(page_rows), params=params, sql=full_sql, cached=cached,
        extra={"total": total, "tab": tab, "page": page, "cache_rows": len(rows_all)},
    )
    return {**result, "cached": cached}


def query_both(params: Dict[str, Any], user: str = "") -> Dict[str, Any]:
    """
    一次查询同时返回两个 TAB 的首页数据。
    明细全量只查一遍，单据汇总由明细在 Python 聚合（口径与 SQL GROUP BY 版一致）；
    两个结果都写入缓存，后续切 TAB / 翻页直接命中缓存秒回。
    """
    t_start = time.time()
    _, page_size = _parse_paging(params)
    force = bool(params.get("_nocache"))

    detail_rows, detail_totals, cached, sql_elapsed, full_sql = _get_full_rows(
        params, "detail", user=user, force=force, t_start=t_start
    )

    ck_summary = _cache_key(params, "summary")
    hit_summary = _CACHE.get(ck_summary)
    if cached and hit_summary and not force and time.time() - hit_summary[0] < _CACHE_TTL:
        summary_rows, summary_totals = hit_summary[1], hit_summary[2]
    else:
        summary_rows = _aggregate(detail_rows)
        summary_totals = _compute_totals(summary_rows, "summary")
        if len(summary_rows) <= _FULL_CACHE_MAX_ROWS and (force or ck_summary not in _CACHE):
            if len(_CACHE) >= _CACHE_MAX:
                oldest = min(_CACHE.items(), key=lambda kv: kv[1][0])
                _CACHE.pop(oldest[0], None)
            _CACHE[ck_summary] = (time.time(), summary_rows, summary_totals)

    result = {
        "summary": {
            "rows": summary_rows[:page_size],
            "total": len(summary_rows),
            "totals": summary_totals,
        },
        "detail": {
            "rows": detail_rows[:page_size],
            "total": len(detail_rows),
            "totals": detail_totals,
        },
        "page": 1,
        "page_size": page_size,
        "cached": cached,
    }

    flog.log_query(
        user=user, sql_elapsed=sql_elapsed, total_elapsed=time.time() - t_start,
        rows=len(detail_rows), params=params, sql=full_sql, cached=cached,
        extra={"total": len(detail_rows), "tab": "both", "page": 1,
               "summary_total": len(summary_rows)},
    )
    return result


# ===== 导出 =====
SUMMARY_EXPORT_COLUMNS = (
    ("sheetid", "验收单号"), ("vendername", "供应商"),
    ("checkdate", "验收日期"), ("deliverydate", "交货日期"),
    ("editor", "制单人"), ("sku_count", "商品数"),
    ("request_qty", "申请数量"), ("approve_qty", "审核数量"),
    ("order_qty", "订单数量"), ("ship_qty", "发货数量"),
    ("receive_qty", "收货数量"), ("containerno", "集装箱号"),
    ("OB_sheet_id", "OB单号"), ("PO_Sheet_code", "PO单号"),
    ("purchase_notice_sheet", "采购通知单"), ("remark", "备注"),
)
DETAIL_EXPORT_COLUMNS = (
    ("sheetid", "验收单号"), ("gdid", "商品编码"), ("barcode", "条码"),
    ("gdname", "商品名称"), ("brandname", "品牌"), ("shopname", "门店"),
    ("request_qty", "申请数量"), ("approve_qty", "审核数量"),
    ("order_qty", "订单数量"), ("ship_qty", "发货数量"),
    ("receive_qty", "收货数量"), ("ship_status", "发货状态"),
    ("received_status", "收货状态"), ("containerno", "集装箱号"),
    ("OB_sheet_id", "OB单号"), ("PO_Sheet_code", "PO单号"),
    ("purchase_notice_sheet", "采购通知单"), ("WH_sheet_id", "物流验收单"),
    ("voucher_code", "凭证号"), ("sub_brand", "子品牌"), ("remark", "备注"),
)
_EXPORT_DATE_FIELDS = {"checkdate", "deliverydate"}
_EXPORT_STATUS_MAPS = {
    "ship_status": {"un_shipped": "未发货", "part_shipped": "部分发货", "full_shipped": "已发货"},
    "received_status": {"un_received": "未收货", "part_received": "部分收货", "fully_received": "已收货"},
}


def export_columns(tab: str) -> tuple:
    return DETAIL_EXPORT_COLUMNS if tab == "detail" else SUMMARY_EXPORT_COLUMNS


def format_export_value(prop: str, value: Any) -> Any:
    if value is None:
        return ""
    if prop in _EXPORT_DATE_FIELDS:
        return str(value)[:10]
    if prop in _EXPORT_STATUS_MAPS:
        return _EXPORT_STATUS_MAPS[prop].get(str(value), str(value))
    return value


def export_rows(params: Dict[str, Any], tab: str = "detail", user: str = "") -> List[Dict[str, Any]]:
    """导出：按当前查询条件取全量数据（可直接复用查询缓存）。"""
    tab = "detail" if tab == "detail" else "summary"
    rows_all, _, _, _, _ = _get_full_rows(params, tab, user=user)
    return rows_all


def export_all_rows(params: Dict[str, Any], user: str = ""):
    """导出全部：只查一遍明细，汇总由明细聚合，返回 (detail_rows, summary_rows)。"""
    detail_rows = export_rows(params, "detail", user=user)
    return detail_rows, _aggregate(detail_rows)
