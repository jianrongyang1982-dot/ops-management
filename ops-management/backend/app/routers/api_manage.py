"""接口管理接口。"""
import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

from app.core.auth import get_current_user
from app.services.system import api_manage_service as svc

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/api-manage", tags=["接口管理"])


class ApiUpdatePayload(BaseModel):
    remark: str = ""


def _guard(exc: Exception):
    if "doesn't exist" in str(exc) or "not exist" in str(exc) or "尚未创建" in str(exc):
        raise HTTPException(status_code=503, detail="接口表尚未创建，请先执行 deploy/sql/bidb_api_manage.sql")
    raise exc


@router.get("/list")
def api_list(
    keyword: str = "",
    method: str = "",
    module: str = "",
    status: Optional[int] = None,
    page: int = 1,
    page_size: int = 20,
    current_user: dict = Depends(get_current_user),
):
    try:
        return svc.list_apis(keyword, method, module, status, page, page_size)
    except Exception as exc:
        _guard(exc)


@router.get("/modules")
def api_modules(current_user: dict = Depends(get_current_user)):
    try:
        return {"items": svc.module_options()}
    except Exception as exc:
        _guard(exc)


@router.post("/sync")
def api_sync(request: Request, current_user: dict = Depends(get_current_user)):
    """从当前应用的 OpenAPI 规范同步接口清单。"""
    try:
        return svc.sync_from_openapi(request.app.openapi())
    except Exception as exc:
        _guard(exc)


@router.post("/{api_id}/status")
def api_set_status(api_id: int, status: int, current_user: dict = Depends(get_current_user)):
    try:
        return {"success": svc.set_status(api_id, status)}
    except Exception as exc:
        _guard(exc)


@router.put("/{api_id}")
def api_update(api_id: int, payload: ApiUpdatePayload, current_user: dict = Depends(get_current_user)):
    try:
        return {"success": svc.update_remark(api_id, payload.remark)}
    except Exception as exc:
        _guard(exc)


@router.delete("/{api_id}")
def api_delete(api_id: int, current_user: dict = Depends(get_current_user)):
    try:
        return {"success": svc.delete(api_id)}
    except Exception as exc:
        _guard(exc)
