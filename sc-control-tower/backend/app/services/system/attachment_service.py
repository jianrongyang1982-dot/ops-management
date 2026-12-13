# -*- coding: utf-8 -*-
"""
附件存储（MinIO）
==================
基于 MinIO 的对象存储服务，供系统内各业务模块上传/下载附件。

桶分工（固定名，不做环境变量覆盖）：
  xc-attach  私有附件桶：默认落这里，下载走预签名 URL（有时效、需登录换签）。
  xc-public  公共桶：仅用于需要图片/静态资源直链的场景（匿名可读）。

对象键规则（仅在 KEY_PREFIX 命名空间内操作，防止误删其它模块的数据）：
  attachments/<YYYY>/<MM>/<12位随机>_<原文件名>

配置来源：app.core.config.settings 的 XUANCHEN_MINIO_* 字段。
"""
from __future__ import annotations

import re
import uuid
from datetime import datetime, timedelta
from io import BytesIO
from typing import Any, Dict, List, Optional

from app.core.config import settings

try:  # 延迟导入，避免未安装 minio 时影响其它模块启动
    from minio import Minio
    from minio.error import S3Error
except Exception:  # pragma: no cover
    Minio = None  # type: ignore
    S3Error = Exception  # type: ignore

PRIVATE_BUCKET = "xc-attach"
PUBLIC_BUCKET = "xc-public"
KEY_PREFIX = "attachments/"

_client_singleton: Optional["Minio"] = None


def _client() -> "Minio":
    """返回 MinIO 客户端（单例）。endpoint 允许带 http:// / https:// 前缀。"""
    global _client_singleton
    if Minio is None:
        raise RuntimeError("服务器未安装 minio 依赖，请先 pip install minio")
    if _client_singleton is not None:
        return _client_singleton
    ep = (settings.XUANCHEN_MINIO_ENDPOINT or "").strip()
    secure = ep.lower().startswith("https://")
    host = ep.split("://", 1)[-1].rstrip("/")
    if not host:
        raise RuntimeError("XUANCHEN_MINIO_ENDPOINT 未配置")
    _client_singleton = Minio(
        host,
        access_key=settings.XUANCHEN_MINIO_AK,
        secret_key=settings.XUANCHEN_MINIO_SK,
        secure=secure,
    )
    return _client_singleton


def _safe_name(filename: str) -> str:
    name = (filename or "file").replace("\\", "/").rsplit("/", 1)[-1]
    name = re.sub(r"[\r\n\t]", "", name).strip() or "file"
    name = re.sub(r"[^0-9A-Za-z._\u4e00-\u9fa5()（）\- ]+", "_", name)
    return name[:180]


def _build_key(filename: str) -> str:
    now = datetime.now()
    return f"{KEY_PREFIX}{now:%Y/%m}/{uuid.uuid4().hex[:12]}_{_safe_name(filename)}"


def _display_name(key: str) -> str:
    base = key.rsplit("/", 1)[-1]
    parts = base.split("_", 1)
    return parts[1] if len(parts) == 2 and len(parts[0]) == 12 else base


def _check_key(key: str) -> str:
    k = (key or "").strip()
    if not k.startswith(KEY_PREFIX) or ".." in k:
        raise ValueError("非法的对象键")
    return k


def _presign(bucket: str, key: str, expire: Optional[int] = None) -> str:
    exp = int(expire or settings.XUANCHEN_MINIO_PRESIGN_EXPIRE or 600)
    return _client().presigned_get_object(bucket, key, timedelta(seconds=exp))


def _public_url(key: str) -> str:
    return f"{settings.XUANCHEN_MINIO_ENDPOINT.rstrip('/')}/{PUBLIC_BUCKET}/{key}"


def _item(object_key: str, bucket: str, size: int, content_type: Optional[str], last_modified: Optional[datetime]) -> Dict[str, Any]:
    public = bucket == PUBLIC_BUCKET
    return {
        "object_key": object_key,
        "bucket": bucket,
        "public": public,
        "filename": _display_name(object_key),
        "size": int(size or 0),
        "content_type": content_type or "application/octet-stream",
        "last_modified": last_modified.isoformat() if last_modified else None,
    }


def upload(filename: str, data: bytes, content_type: Optional[str], public: bool = False) -> Dict[str, Any]:
    """上传文件；public=True 落 xc-public（直链），否则 xc-attach（预签名下载）。"""
    if not data:
        raise ValueError("空文件")
    bucket = PUBLIC_BUCKET if public else PRIVATE_BUCKET
    key = _build_key(filename)
    client = _client()
    if not client.bucket_exists(bucket):
        client.make_bucket(bucket)
    client.put_object(
        bucket, key, BytesIO(data), len(data),
        content_type=content_type or "application/octet-stream",
    )
    item = _item(key, bucket, len(data), content_type, datetime.now())
    item["url"] = _public_url(key) if public else _presign(bucket, key)
    return item


def list_attachments(keyword: str = "") -> List[Dict[str, Any]]:
    """列出两个桶中 attachments/ 前缀下的对象，按时间倒序。"""
    client = _client()
    kw = (keyword or "").strip().lower()
    items: List[Dict[str, Any]] = []
    for bucket in (PRIVATE_BUCKET, PUBLIC_BUCKET):
        try:
            if not client.bucket_exists(bucket):
                continue
            for obj in client.list_objects(bucket, prefix=KEY_PREFIX, recursive=True):
                name = _display_name(obj.object_name)
                if kw and kw not in name.lower() and kw not in obj.object_name.lower():
                    continue
                items.append(_item(obj.object_name, bucket, obj.size, getattr(obj, "content_type", None), obj.last_modified))
        except S3Error:
            continue
    items.sort(key=lambda x: x.get("last_modified") or "", reverse=True)
    return items


def presigned_url(key: str, public: bool = False, expire: Optional[int] = None) -> str:
    k = _check_key(key)
    if public:
        return _public_url(k)
    return _presign(PRIVATE_BUCKET, k, expire)


def delete(key: str, public: bool = False) -> None:
    k = _check_key(key)
    bucket = PUBLIC_BUCKET if public else PRIVATE_BUCKET
    _client().remove_object(bucket, k)
