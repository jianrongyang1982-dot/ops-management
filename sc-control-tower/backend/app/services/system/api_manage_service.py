"""
接口管理服务：从 FastAPI OpenAPI 规范同步接口清单，并支持查询/启用停用/备注维护。
"""
import logging
from typing import Any, Dict, List, Optional

from app.core.database import fetch_all, fetch_one, execute

logger = logging.getLogger(__name__)

T = "bidb.ops_api"


def _table_ready() -> bool:
    try:
        fetch_one(f"SELECT 1 FROM {T} LIMIT 1")
        return True
    except Exception:
        return False


def _row(row: Dict[str, Any]) -> Dict[str, Any]:
    item = dict(row)
    item["status"] = int(item.get("status") or 0)
    for k in ("created_time", "updated_time"):
        if item.get(k):
            item[k] = str(item[k])
    return item


def list_apis(
    keyword: str = "",
    method: str = "",
    module: str = "",
    status: Optional[int] = None,
    page: int = 1,
    page_size: int = 20,
) -> Dict[str, Any]:
    clauses: List[str] = []
    params: List[Any] = []
    if keyword:
        clauses.append("(api_name LIKE %s OR path LIKE %s OR description LIKE %s)")
        params.extend([f"%{keyword}%", f"%{keyword}%", f"%{keyword}%"])
    if method:
        clauses.append("method = %s")
        params.append(method)
    if module:
        clauses.append("module = %s")
        params.append(module)
    if status in (0, 1):
        clauses.append("status = %s")
        params.append(status)
    where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
    total_row = fetch_one(f"SELECT COUNT(*) n FROM {T}{where}", tuple(params))
    total = int((total_row or {}).get("n") or 0)
    page = max(1, int(page or 1))
    page_size = min(500, max(1, int(page_size or 20)))
    offset = (page - 1) * page_size
    rows = fetch_all(
        f"SELECT * FROM {T}{where} ORDER BY module, path, method LIMIT %s OFFSET %s",
        tuple(params) + (page_size, offset),
    )
    return {"items": [_row(r) for r in rows], "total": total, "page": page, "page_size": page_size}


def module_options() -> List[str]:
    try:
        rows = fetch_all(f"SELECT DISTINCT module FROM {T} WHERE module <> '' ORDER BY module")
        return [r.get("module") for r in rows if r.get("module")]
    except Exception:
        return []


def sync_from_openapi(openapi: Dict[str, Any]) -> Dict[str, Any]:
    """把 OpenAPI 的 paths 同步到 ops_api：新增缺失、更新元信息、标记失效。"""
    if not _table_ready():
        raise RuntimeError("接口表尚未创建，请先执行 deploy/sql/bidb_api_manage.sql")

    paths = openapi.get("paths", {}) or {}
    collected: Dict[str, Dict[str, str]] = {}
    for path, methods in paths.items():
        if not isinstance(methods, dict):
            continue
        for method, spec in methods.items():
            m = method.upper()
            if m not in ("GET", "POST", "PUT", "DELETE", "PATCH"):
                continue
            spec = spec if isinstance(spec, dict) else {}
            tags = spec.get("tags") or []
            module = str(tags[0]) if tags else ""
            summary = str(spec.get("summary") or "")
            description = str(spec.get("description") or "")
            api_key = f"{m} {path}"
            collected[api_key] = {
                "method": m,
                "path": str(path),
                "module": module[:100],
                "api_name": summary[:200],
                "description": description[:500],
            }

    added = 0
    updated = 0
    existing_keys = set()
    for row in fetch_all(f"SELECT id, api_key FROM {T}"):
        existing_keys.add(row.get("api_key"))

    for key, info in collected.items():
        if key in existing_keys:
            execute(
                f"""
                UPDATE {T}
                  SET api_name=%s, module=%s, description=%s, updated_time=NOW()
                WHERE api_key=%s
                """,
                (info["api_name"], info["module"], info["description"], key),
            )
            updated += 1
        else:
            execute(
                f"""
                INSERT INTO {T}
                  (api_key, api_name, method, path, module, description, status, created_time, updated_time)
                VALUES (%s, %s, %s, %s, %s, %s, 1, NOW(), NOW())
                """,
                (key, info["api_name"], info["method"], info["path"], info["module"], info["description"]),
            )
            added += 1

    return {"total": len(collected), "added": added, "updated": updated}


def set_status(api_id: int, status: int) -> bool:
    execute(f"UPDATE {T} SET status=%s, updated_time=NOW() WHERE id=%s", (1 if status else 0, api_id))
    return True


def update_remark(api_id: int, remark: str) -> bool:
    execute(f"UPDATE {T} SET remark=%s, updated_time=NOW() WHERE id=%s", ((remark or "")[:500], api_id))
    return True


def delete(api_id: int) -> bool:
    execute(f"DELETE FROM {T} WHERE id=%s", (api_id,))
    return True
