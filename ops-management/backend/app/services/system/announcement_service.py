"""
公告管理服务：公告的增删改查、发布/撤回、置顶。
"""
import logging
from typing import Any, Dict, List, Optional

from app.core.database import fetch_all, fetch_one, execute

logger = logging.getLogger(__name__)

T = "bidb.ops_announcement"


def _table_ready() -> bool:
    try:
        fetch_one(f"SELECT 1 FROM {T} LIMIT 1")
        return True
    except Exception:
        return False


def _row(row: Dict[str, Any]) -> Dict[str, Any]:
    item = dict(row)
    item["status"] = int(item.get("status") or 0)
    item["is_top"] = int(item.get("is_top") or 0)
    for k in ("publish_time", "created_time", "updated_time"):
        if item.get(k):
            item[k] = str(item[k])
    return item


def list_announcements(
    keyword: str = "",
    status: Optional[int] = None,
    announ_type: str = "",
    page: int = 1,
    page_size: int = 20,
) -> Dict[str, Any]:
    clauses: List[str] = []
    params: List[Any] = []
    if keyword:
        clauses.append("(title LIKE %s OR content LIKE %s)")
        params.extend([f"%{keyword}%", f"%{keyword}%"])
    if status in (0, 1):
        clauses.append("status = %s")
        params.append(status)
    if announ_type:
        clauses.append("announ_type = %s")
        params.append(announ_type)
    where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
    total_row = fetch_one(f"SELECT COUNT(*) n FROM {T}{where}", tuple(params))
    total = int((total_row or {}).get("n") or 0)
    page = max(1, int(page or 1))
    page_size = min(500, max(1, int(page_size or 20)))
    offset = (page - 1) * page_size
    rows = fetch_all(
        f"SELECT * FROM {T}{where} ORDER BY is_top DESC, publish_time DESC, id DESC LIMIT %s OFFSET %s",
        tuple(params) + (page_size, offset),
    )
    return {"items": [_row(r) for r in rows], "total": total, "page": page, "page_size": page_size}


def detail(ann_id: int) -> Optional[Dict[str, Any]]:
    row = fetch_one(f"SELECT * FROM {T} WHERE id = %s", (ann_id,))
    return _row(row) if row else None


def create(data: Dict[str, Any], operator: str, operator_name: str) -> Dict[str, Any]:
    status = int(data.get("status") or 0)
    publish_time = "NOW()" if status == 1 else "NULL"
    execute(
        f"""
        INSERT INTO {T}
          (title, content, announ_type, status, is_top, publisher, publisher_name, publish_time, created_time, updated_time)
        VALUES (%s, %s, %s, %s, %s, %s, %s, {publish_time}, NOW(), NOW())
        """,
        (
            (data.get("title") or "")[:200],
            data.get("content") or "",
            (data.get("announ_type") or "notice")[:20],
            status,
            1 if data.get("is_top") else 0,
            (operator or "")[:64],
            (operator_name or "")[:128],
        ),
    )
    row = fetch_one(f"SELECT * FROM {T} ORDER BY id DESC LIMIT 1")
    return _row(row) if row else {}


def update(ann_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
    old = fetch_one(f"SELECT status FROM {T} WHERE id = %s", (ann_id,))
    if not old:
        raise ValueError("公告不存在")
    old_status = int(old.get("status") or 0)
    new_status = int(data.get("status", old_status))
    # 首次从草稿变已发布时写入发布时间
    if new_status == 1 and old_status != 1:
        execute(
            f"""
            UPDATE {T} SET title=%s, content=%s, announ_type=%s, status=%s, is_top=%s,
              publish_time=NOW(), updated_time=NOW() WHERE id=%s
            """,
            (
                (data.get("title") or "")[:200],
                data.get("content") or "",
                (data.get("announ_type") or "notice")[:20],
                new_status,
                1 if data.get("is_top") else 0,
                ann_id,
            ),
        )
    else:
        execute(
            f"""
            UPDATE {T} SET title=%s, content=%s, announ_type=%s, status=%s, is_top=%s,
              updated_time=NOW() WHERE id=%s
            """,
            (
                (data.get("title") or "")[:200],
                data.get("content") or "",
                (data.get("announ_type") or "notice")[:20],
                new_status,
                1 if data.get("is_top") else 0,
                ann_id,
            ),
        )
    return detail(ann_id) or {}


def set_status(ann_id: int, status: int) -> bool:
    if status == 1:
        execute(f"UPDATE {T} SET status=1, publish_time=COALESCE(publish_time, NOW()), updated_time=NOW() WHERE id=%s", (ann_id,))
    else:
        execute(f"UPDATE {T} SET status=0, updated_time=NOW() WHERE id=%s", (ann_id,))
    return True


def toggle_top(ann_id: int, is_top: int) -> bool:
    execute(f"UPDATE {T} SET is_top=%s, updated_time=NOW() WHERE id=%s", (1 if is_top else 0, ann_id))
    return True


def delete(ann_id: int) -> bool:
    execute(f"DELETE FROM {T} WHERE id=%s", (ann_id,))
    return True
