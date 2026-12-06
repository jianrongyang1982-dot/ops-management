"""公告管理接口。"""
import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.core.auth import get_current_user
from app.services.system import announcement_service as svc

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/announcement", tags=["公告管理"])


class AnnouncementPayload(BaseModel):
    title: str = ""
    content: str = ""
    announ_type: str = "notice"
    status: int = 0
    is_top: int = 0


def _guard(exc: Exception):
    if "doesn't exist" in str(exc) or "not exist" in str(exc):
        raise HTTPException(status_code=503, detail="公告表尚未创建，请先执行 deploy/sql/bidb_announcement.sql")
    raise exc


@router.get("/list")
def api_list(
    keyword: str = "",
    status: Optional[int] = None,
    announ_type: str = "",
    page: int = 1,
    page_size: int = 20,
    current_user: dict = Depends(get_current_user),
):
    try:
        return svc.list_announcements(keyword, status, announ_type, page, page_size)
    except Exception as exc:
        _guard(exc)


@router.get("/{ann_id}")
def api_detail(ann_id: int, current_user: dict = Depends(get_current_user)):
    try:
        row = svc.detail(ann_id)
    except Exception as exc:
        _guard(exc)
    if not row:
        raise HTTPException(status_code=404, detail="公告不存在")
    return row


@router.post("/create")
def api_create(payload: AnnouncementPayload, current_user: dict = Depends(get_current_user)):
    try:
        return svc.create(payload.dict(), current_user.get("usercode", ""), current_user.get("accountname", ""))
    except Exception as exc:
        _guard(exc)


@router.put("/{ann_id}")
def api_update(ann_id: int, payload: AnnouncementPayload, current_user: dict = Depends(get_current_user)):
    try:
        return svc.update(ann_id, payload.dict())
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:
        _guard(exc)


@router.post("/{ann_id}/status")
def api_set_status(ann_id: int, status: int, current_user: dict = Depends(get_current_user)):
    try:
        return {"success": svc.set_status(ann_id, status)}
    except Exception as exc:
        _guard(exc)


@router.post("/{ann_id}/top")
def api_toggle_top(ann_id: int, is_top: int, current_user: dict = Depends(get_current_user)):
    try:
        return {"success": svc.toggle_top(ann_id, is_top)}
    except Exception as exc:
        _guard(exc)


@router.delete("/{ann_id}")
def api_delete(ann_id: int, current_user: dict = Depends(get_current_user)):
    try:
        return {"success": svc.delete(ann_id)}
    except Exception as exc:
        _guard(exc)
