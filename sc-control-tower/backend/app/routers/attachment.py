# -*- coding: utf-8 -*-
"""
附件路由（MinIO 对象存储）
==========================
- POST /api/attachments/upload   上传（multipart；public=true 落公共桶走直链）
- GET  /api/attachments          列表（xc-attach + xc-public 的 attachments/ 前缀）
- GET  /api/attachments/url      取下载地址（私有桶返回预签名；公共桶返回直链）
- DELETE /api/attachments        删除对象

均需登录。仅允许操作 attachments/ 命名空间，避免误删其它模块数据。
"""
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile

from app.core.auth import get_current_user
from app.core.config import settings
from app.services.system import attachment_service as svc

router = APIRouter(prefix=f"{settings.API_PREFIX}/attachments", tags=["附件"])

MAX_UPLOAD_BYTES = 100 * 1024 * 1024  # 100MB


def _fail(exc: Exception) -> None:
    from minio.error import S3Error
    if isinstance(exc, ValueError):
        raise HTTPException(status_code=400, detail=str(exc))
    if isinstance(exc, S3Error):
        raise HTTPException(status_code=502, detail=f"对象存储错误：{exc}")
    raise HTTPException(status_code=500, detail=str(exc))


@router.post("/upload")
async def api_upload(
    file: UploadFile = File(...),
    public: bool = Form(False),
    current_user: dict = Depends(get_current_user),
):
    """上传附件。public=true 时存公共桶（图片直链），否则存私有桶（预签名下载）。"""
    try:
        data = await file.read()
        if not data:
            raise ValueError("空文件")
        if len(data) > MAX_UPLOAD_BYTES:
            raise ValueError("文件超过 100MB 限制")
        return svc.upload(file.filename or "file", data, file.content_type, public)
    except Exception as exc:  # noqa: BLE001
        _fail(exc)


@router.get("")
def api_list(
    keyword: str = Query("", description="按文件名过滤"),
    current_user: dict = Depends(get_current_user),
):
    try:
        return {"items": svc.list_attachments(keyword)}
    except Exception as exc:  # noqa: BLE001
        _fail(exc)


@router.get("/url")
def api_url(
    key: str = Query(..., description="对象键"),
    public: bool = Query(False),
    expire: int | None = Query(None, ge=60, le=86400),
    current_user: dict = Depends(get_current_user),
):
    try:
        return {"url": svc.presigned_url(key, public, expire)}
    except Exception as exc:  # noqa: BLE001
        _fail(exc)


@router.delete("")
def api_delete(
    key: str = Query(..., description="对象键"),
    public: bool = Query(False),
    current_user: dict = Depends(get_current_user),
):
    try:
        svc.delete(key, public)
        return {"ok": True}
    except Exception as exc:  # noqa: BLE001
        _fail(exc)
