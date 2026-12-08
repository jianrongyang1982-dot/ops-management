"""通知公告接口：发布通知 / 通知管理 / 通知列表。"""
import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.core.auth import get_current_user
from app.services.order import notice_service as svc

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/notice", tags=["通知公告"])


class ScopeItem(BaseModel):
    scope_type: str = ""
    scope_value: str = ""
    scope_name: str = ""


class NoticePayload(BaseModel):
    title: str = ""
    content: str = ""
    publish_mode: int = 1
    scheduled_time: Optional[str] = None
    scopes: List[ScopeItem] = []


def _guard(exc: Exception):
    msg = str(exc)
    if "尚未创建" in msg or "doesn't exist" in msg or "not exist" in msg:
        raise HTTPException(status_code=503, detail="通知公告表尚未创建，请先执行 deploy/sql/bidb_notice.sql")
    if isinstance(exc, ValueError):
        raise HTTPException(status_code=400, detail=msg)
    raise exc


def _publish_due() -> None:
    """惰性触发到点的定时发布。"""
    try:
        svc.publish_scheduled()
    except Exception as exc:
        logger.warning("定时发布检查失败: %s", exc)


# ---- 接收范围数据源 ----
@router.get("/departments")
def api_departments(current_user: dict = Depends(get_current_user)):
    return {"items": svc.departments()}


@router.get("/roles")
def api_roles(current_user: dict = Depends(get_current_user)):
    return {"items": svc.roles()}


@router.get("/users")
def api_users(keyword: str = "", limit: int = 200, current_user: dict = Depends(get_current_user)):
    return {"items": svc.users(keyword, limit)}


# ---- 发布 / 编辑 ----
@router.post("/create")
def api_create(payload: NoticePayload, current_user: dict = Depends(get_current_user)):
    try:
        return svc.create_notice(
            payload.dict(), current_user.get("usercode", ""), current_user.get("accountname", "")
        )
    except Exception as exc:
        _guard(exc)


@router.put("/{notice_id}")
def api_update(notice_id: int, payload: NoticePayload, current_user: dict = Depends(get_current_user)):
    try:
        return svc.update_notice(notice_id, payload.dict())
    except Exception as exc:
        _guard(exc)


@router.delete("/{notice_id}")
def api_delete(notice_id: int, current_user: dict = Depends(get_current_user)):
    try:
        return {"success": svc.delete_notice(notice_id)}
    except Exception as exc:
        _guard(exc)


# ---- 通知管理（发布者视角）----
@router.get("/manage/list")
def api_manage_list(
    title: str = "", status: Optional[int] = None,
    page: int = 1, page_size: int = 20,
    current_user: dict = Depends(get_current_user),
):
    _publish_due()
    try:
        return svc.manage_list(title, status, page, page_size)
    except Exception as exc:
        _guard(exc)


@router.get("/manage/{notice_id}")
def api_manage_detail(notice_id: int, current_user: dict = Depends(get_current_user)):
    try:
        row = svc.notice_detail(notice_id)
    except Exception as exc:
        _guard(exc)
    if not row:
        raise HTTPException(status_code=404, detail="通知不存在")
    row["receipt_stats"] = svc.receipt_stats(notice_id)
    return row


@router.get("/manage/{notice_id}/receipts")
def api_receipts(notice_id: int, is_read: Optional[int] = None, current_user: dict = Depends(get_current_user)):
    try:
        return {"items": svc.receipt_list(notice_id, is_read), "stats": svc.receipt_stats(notice_id)}
    except Exception as exc:
        _guard(exc)


# ---- 通知列表（接收者视角）----
@router.get("/my/list")
def api_my_list(
    title: str = "", is_read: Optional[int] = None,
    page: int = 1, page_size: int = 20,
    current_user: dict = Depends(get_current_user),
):
    _publish_due()
    try:
        return svc.user_notice_list(current_user.get("usercode", ""), title, is_read, page, page_size)
    except Exception as exc:
        _guard(exc)


@router.get("/my/unread-count")
def api_unread_count(current_user: dict = Depends(get_current_user)):
    return {"count": svc.unread_count(current_user.get("usercode", ""))}


@router.get("/my/{notice_id}")
def api_my_detail(notice_id: int, current_user: dict = Depends(get_current_user)):
    try:
        row = svc.user_notice_detail(current_user.get("usercode", ""), notice_id)
    except Exception as exc:
        _guard(exc)
    if not row:
        raise HTTPException(status_code=404, detail="通知不存在或未发送给您")
    return row


@router.post("/my/{notice_id}/read")
def api_mark_read(notice_id: int, current_user: dict = Depends(get_current_user)):
    try:
        return {"success": svc.mark_read(current_user.get("usercode", ""), notice_id)}
    except Exception as exc:
        _guard(exc)


@router.post("/my/read-all")
def api_mark_all_read(current_user: dict = Depends(get_current_user)):
    try:
        return {"success": True, "count": svc.mark_all_read(current_user.get("usercode", ""))}
    except Exception as exc:
        _guard(exc)
