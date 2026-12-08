"""操作日志审计接口。"""
import csv
import io
import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from app.core.auth import get_current_user
from app.services.system import operation_log_service as svc

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/operation-log", tags=["操作日志"])


@router.get("/list")
def api_list(
    operator: str = "",
    module: str = "",
    action: str = "",
    success: Optional[int] = None,
    date_from: str = "",
    date_to: str = "",
    page: int = 1,
    page_size: int = 20,
    current_user: dict = Depends(get_current_user),
):
    try:
        return svc.list_logs(operator, module, action, success, date_from, date_to, page, page_size)
    except Exception as exc:
        if "doesn't exist" in str(exc) or "not exist" in str(exc):
            raise HTTPException(status_code=503, detail="操作日志表尚未创建，请先执行 deploy/sql/bidb_operation_log.sql")
        raise


@router.get("/modules")
def api_modules(current_user: dict = Depends(get_current_user)):
    return {"items": svc.module_options()}


@router.get("/export")
def api_export(
    operator: str = "",
    module: str = "",
    action: str = "",
    success: Optional[int] = None,
    date_from: str = "",
    date_to: str = "",
    current_user: dict = Depends(get_current_user),
):
    try:
        rows = svc.export_logs(operator, module, action, success, date_from, date_to)
    except Exception as exc:
        raise HTTPException(status_code=503, detail="操作日志表尚未创建，请先执行 deploy/sql/bidb_operation_log.sql")

    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow([
        "ID", "操作人", "姓名", "模块", "操作", "方法", "URL", "参数", "IP",
        "状态码", "结果", "错误信息", "耗时(ms)", "操作时间",
    ])
    for r in rows:
        writer.writerow([
            r.get("id"), r.get("operator"), r.get("operator_name"), r.get("module"),
            r.get("action"), r.get("method"), r.get("url"), r.get("params"), r.get("ip"),
            r.get("status_code"), "成功" if r.get("success") else "失败",
            r.get("error_msg"), r.get("duration_ms"), r.get("created_time"),
        ])
    content = "\ufeff" + out.getvalue()
    return StreamingResponse(
        iter([content.encode("utf-8")]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=operation_log.csv"},
    )
