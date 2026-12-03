# -*- coding: utf-8 -*-
"""
订单管理路由：只读查询。
"""
import csv
import io
import logging
from typing import Any, Dict
from urllib.parse import quote

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from openpyxl import Workbook

from app.core.auth import get_current_user
from app.core import order_sql_logger as flog
from app.services.order import order_service as svc

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/order", tags=["订单管理"])

_EMPTY: Dict[str, Any] = {
    "rows": [], "total": 0, "page": 1, "page_size": 50, "totals": {},
}
_EMPTY_BOTH: Dict[str, Any] = {
    "summary": {"rows": [], "total": 0, "totals": {}},
    "detail": {"rows": [], "total": 0, "totals": {}},
    "page": 1, "page_size": 50,
}


@router.get("/purchase-order/query")
def api_purchase_order_query(request: Request, current_user: dict = Depends(get_current_user)):
    """
    订货单查询（服务端分页）。
    参数：date_from/date_to（必填）、gdid、barcode、chk_sheetid、shopid、venderid、
          ob_sheetid、containerno、po_sheetid、notice_sheetid、wh_sheetid、voucher_code、
          tab=summary|detail、page、page_size
    返回：rows（当前页）+ total（总记录数）+ totals（全量合计）+ page/page_size
    """
    params: Dict[str, Any] = dict(request.query_params)
    if not params.get("date_from") or not params.get("date_to"):
        return {**_EMPTY, "error": "请选择验收日期范围"}
    user = (current_user or {}).get("usercode") or ""
    try:
        return svc.query_purchase_order(params, user=user)
    except Exception as exc:
        logger.exception("订货单查询失败: %s", exc)
        return {**_EMPTY, "error": f"查询失败：{exc}"}


@router.get("/purchase-order/query-both")
def api_purchase_order_query_both(request: Request, current_user: dict = Depends(get_current_user)):
    """一次查询同时返回单据汇总与单据明细的首页数据（只为明细跑一遍重 SQL）。"""
    params: Dict[str, Any] = dict(request.query_params)
    if not params.get("date_from") or not params.get("date_to"):
        return {**_EMPTY_BOTH, "error": "请选择验收日期范围"}
    user = (current_user or {}).get("usercode") or ""
    try:
        return svc.query_both(params, user=user)
    except Exception as exc:
        logger.exception("订货单双表查询失败: %s", exc)
        return {**_EMPTY_BOTH, "error": f"查询失败：{exc}"}


@router.get("/purchase-order/export")
def api_purchase_order_export(request: Request, current_user: dict = Depends(get_current_user)):
    """按当前查询条件导出全量 CSV（不带分页参数）。"""
    params: Dict[str, Any] = dict(request.query_params)
    tab = "detail" if params.get("tab") == "detail" else "summary"
    user = (current_user or {}).get("usercode") or ""

    out = io.StringIO()
    writer = csv.writer(out)
    cols = svc.export_columns(tab)
    writer.writerow([label for _, label in cols])
    if params.get("date_from") and params.get("date_to"):
        try:
            for r in svc.export_rows(params, tab, user=user):
                writer.writerow([svc.format_export_value(prop, r.get(prop)) for prop, _ in cols])
        except Exception as exc:
            logger.exception("订货单导出失败: %s", exc)
            writer.writerow([f"导出失败：{exc}"])

    content = "\ufeff" + out.getvalue()  # BOM，Excel 打开中文不乱码
    name = f"订货单{'明细' if tab == 'detail' else '汇总'}_{params.get('date_from', '')}_{params.get('date_to', '')}.csv"
    return StreamingResponse(
        iter([content.encode("utf-8")]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(name)}"},
    )


@router.get("/purchase-order/export-all")
def api_purchase_order_export_all(request: Request, current_user: dict = Depends(get_current_user)):
    """导出全部查询结果：双 sheet Excel（单据汇总 + 单据明细）。"""
    params: Dict[str, Any] = dict(request.query_params)
    user = (current_user or {}).get("usercode") or ""

    wb = Workbook()
    ws_sum = wb.active
    ws_sum.title = "单据汇总"
    ws_det = wb.create_sheet("单据明细")

    detail_rows, summary_rows = [], []
    error = ""
    if params.get("date_from") and params.get("date_to"):
        try:
            detail_rows, summary_rows = svc.export_all_rows(params, user=user)
        except Exception as exc:
            logger.exception("订货单导出全部失败: %s", exc)
            error = f"导出失败：{exc}"

    for tab, ws, rows in (
        ("summary", ws_sum, summary_rows),
        ("detail", ws_det, detail_rows),
    ):
        cols = svc.export_columns(tab)
        ws.append([label for _, label in cols])
        if error:
            ws.append([error])
            continue
        for r in rows:
            ws.append([svc.format_export_value(prop, r.get(prop)) for prop, _ in cols])

    buf = io.BytesIO()
    wb.save(buf)
    name = f"订货单全部_{params.get('date_from', '')}_{params.get('date_to', '')}.xlsx"
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(name)}"},
    )


@router.get("/purchase-order/sql-log")
def api_sql_log(lines: int = 200, current_user: dict = Depends(get_current_user)):
    """查看订货单查询 SQL 日志末尾若干行（排查慢查询用）。"""
    n = min(2000, max(1, int(lines or 200)))
    return {"file": "logs/order_sql.log", "lines": n, "content": flog.read_log(n)}
