"""日志管理接口：请求日志查询、导出、清空。"""
import csv
import io
import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from app.core.auth import get_current_user
from app.services.system import request_log_service as svc

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/request-log", tags=["日志管理"])


@router.get("/list")
def api_list(
    path: str = "",
    ip: str = "",
    method: str = "",
    status_code: Optional[int] = None,
    date_from: str = "",
    date_to: str = "",
    page: int = 1,
    page_size: int = 20,
    current_user: dict = Depends(get_current_user),
):
    try:
        return svc.list_logs(path, ip, method, status_code, date_from, date_to, page, page_size)
    except Exception as exc:
        if "doesn't exist" in str(exc) or "not exist" in str(exc):
            raise HTTPException(status_code=503, detail="请求日志表尚未创建，请先执行 deploy/sql/bidb_request_log.sql")
        raise


@router.get("/methods")
def api_methods(current_user: dict = Depends(get_current_user)):
    return {"items": svc.method_options()}


@router.delete("/clear")
def api_clear(current_user: dict = Depends(get_current_user)):
    n = svc.clear_logs()
    return {"deleted": n}


@router.get("/export")
def api_export(
    path: str = "",
    ip: str = "",
    method: str = "",
    status_code: Optional[int] = None,
    date_from: str = "",
    date_to: str = "",
    current_user: dict = Depends(get_current_user),
):
    try:
        rows = svc.export_logs(path, ip, method, status_code, date_from, date_to)
    except Exception:
        raise HTTPException(status_code=503, detail="请求日志表尚未创建，请先执行 deploy/sql/bidb_request_log.sql")

    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow([
        "ID", "请求路径", "请求方法", "状态码", "请求IP", "耗时(ms)", "描述", "结果", "错误信息", "操作人", "请求时间",
    ])
    for r in rows:
        writer.writerow([
            r.get("id"), r.get("path"), r.get("method"), r.get("status_code"), r.get("ip"),
            r.get("duration_ms"), r.get("description"), "成功" if r.get("success") else "失败",
            r.get("error_msg"), r.get("operator"), r.get("created_time"),
        ])
    content = "\ufeff" + out.getvalue()
    return StreamingResponse(
        iter([content.encode("utf-8")]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=request_log.csv"},
    )
