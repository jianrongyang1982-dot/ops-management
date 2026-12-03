"""
操作日志审计服务。

- write_log：全局中间件调用，记录任意写操作；写入失败只记日志，绝不影响主请求。
- list_logs / export_logs：供前端查询与导出。
- resolve_module：按 URL 前缀归类为中文/英文模块名。
"""
import json
import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

from app.core.database import fetch_all, fetch_one, execute

logger = logging.getLogger(__name__)

T_LOG = "bidb.ops_operation_log"

# URL 前缀 -> (中文模块, 英文模块)
MODULE_MAP = {
    "/api/auth": ("登录认证", "Authentication"),
    "/api/system": ("系统管理", "System"),
    "/api/menu": ("菜单权限", "Menu & Permission"),
    "/api/issue": ("系统报障", "Issue Tracking"),
    "/api/otb": ("OTB测算", "OTB"),
    "/api/bu": ("BU设定", "BU Settings"),
    "/api/performance": ("绩效", "Performance"),
    "/api/containers": ("集装箱", "Containers"),
    "/api/sync": ("数据同步", "Data Sync"),
    "/api/dict": ("数据字典", "Dictionary"),
    "/api/operation-log": ("操作日志", "Operation Log"),
    "/api/request-log": ("日志管理", "Log Management"),
    "/api/announcement": ("公告管理", "Announcement"),
    "/api/api-manage": ("接口管理", "API Management"),
    "/api/notice": ("通知公告", "Notice"),
    "/api/report": ("报表", "Reports"),
}

# 参数中需要脱敏的字段名（不区分大小写）
SENSITIVE_KEYS = {"password", "pwd", "token", "secret", "old_password", "new_password", "password_confirm"}
MASK = "***"


def _table_ready() -> bool:
    try:
        fetch_one(f"SELECT 1 FROM {T_LOG} LIMIT 1")
        return True
    except Exception:
        return False


def resolve_module(path: str, lang: str = "zhCN") -> str:
    p = (path or "").lower()
    for prefix, (zh, en) in MODULE_MAP.items():
        if p.startswith(prefix.lower()):
            return zh if lang != "enUS" else en
    return "其他" if lang != "enUS" else "Other"


def mask_params(raw: Any) -> str:
    """把请求参数序列化为 JSON 字符串，敏感字段打码。"""
    if raw is None:
        return ""
    try:
        if isinstance(raw, (bytes, bytearray)):
            text = raw.decode("utf-8", errors="ignore")
        elif isinstance(raw, str):
            text = raw
        else:
            text = json.dumps(raw, ensure_ascii=False, default=str)

        # 若是 JSON 字符串，解析后按 key 脱敏
        try:
            obj = json.loads(text)
        except Exception:
            return text[:4000]

        def scrub(x: Any) -> Any:
            if isinstance(x, dict):
                return {
                    k: (MASK if str(k).lower() in SENSITIVE_KEYS else scrub(v))
                    for k, v in x.items()
                }
            if isinstance(x, list):
                return [scrub(v) for v in x]
            return x

        scrubbed = scrub(obj)
        return json.dumps(scrubbed, ensure_ascii=False, default=str)[:4000]
    except Exception:
        return ""


def write_log(
    operator: str,
    operator_name: str,
    method: str,
    url: str,
    params: Any,
    ip: str,
    user_agent: str,
    status_code: int,
    success: bool,
    error_msg: str,
    duration_ms: int,
    lang: str = "zhCN",
) -> None:
    """写一条操作日志。任何异常都被吞掉，保证不影响业务请求。"""
    if not _table_ready():
        return
    try:
        module = resolve_module(url, lang)
        execute(
            f"""
            INSERT INTO {T_LOG}
              (operator, operator_name, module, action, method, url, params, ip, user_agent,
               status_code, success, error_msg, duration_ms, created_time)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW())
            """,
            (
                (operator or "")[:64],
                (operator_name or "")[:128],
                module[:64],
                (method or "")[:16],
                (method or "")[:10],
                (url or "")[:500],
                mask_params(params)[:4000],
                (ip or "")[:64],
                (user_agent or "")[:300],
                int(status_code or 0),
                1 if success else 0,
                (error_msg or "")[:500],
                int(duration_ms or 0),
            ),
        )
    except Exception as exc:
        logger.warning("写操作日志失败: %s", exc)


def _row_to_item(row: Dict[str, Any]) -> Dict[str, Any]:
    item = dict(row)
    for k in ("success",):
        item[k] = bool(item.get(k))
    item["duration_ms"] = int(item.get("duration_ms") or 0)
    item["status_code"] = int(item.get("status_code") or 0)
    if item.get("created_time"):
        item["created_time"] = str(item["created_time"])
    return item


def list_logs(
    operator: str = "",
    module: str = "",
    action: str = "",
    success: Optional[int] = None,
    date_from: str = "",
    date_to: str = "",
    page: int = 1,
    page_size: int = 20,
) -> Dict[str, Any]:
    clauses: List[str] = []
    params: List[Any] = []
    if operator:
        clauses.append("(operator LIKE %s OR operator_name LIKE %s)")
        params.extend([f"%{operator}%", f"%{operator}%"])
    if module:
        clauses.append("module = %s")
        params.append(module)
    if action:
        clauses.append("action = %s")
        params.append(action)
    if success in (0, 1):
        clauses.append("success = %s")
        params.append(success)
    if date_from:
        clauses.append("created_time >= %s")
        params.append(f"{date_from} 00:00:00")
    if date_to:
        clauses.append("created_time <= %s")
        params.append(f"{date_to} 23:59:59")
    where = (" WHERE " + " AND ".join(clauses)) if clauses else ""

    total_row = fetch_one(f"SELECT COUNT(*) n FROM {T_LOG}{where}", tuple(params))
    total = int((total_row or {}).get("n") or 0)

    page = max(1, int(page or 1))
    page_size = min(500, max(1, int(page_size or 20)))
    offset = (page - 1) * page_size
    rows = fetch_all(
        f"SELECT * FROM {T_LOG}{where} ORDER BY id DESC LIMIT %s OFFSET %s",
        tuple(params) + (page_size, offset),
    )
    return {
        "items": [_row_to_item(r) for r in rows],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


def export_logs(
    operator: str = "",
    module: str = "",
    action: str = "",
    success: Optional[int] = None,
    date_from: str = "",
    date_to: str = "",
    max_rows: int = 5000,
) -> List[Dict[str, Any]]:
    clauses: List[str] = []
    params: List[Any] = []
    if operator:
        clauses.append("(operator LIKE %s OR operator_name LIKE %s)")
        params.extend([f"%{operator}%", f"%{operator}%"])
    if module:
        clauses.append("module = %s")
        params.append(module)
    if action:
        clauses.append("action = %s")
        params.append(action)
    if success in (0, 1):
        clauses.append("success = %s")
        params.append(success)
    if date_from:
        clauses.append("created_time >= %s")
        params.append(f"{date_from} 00:00:00")
    if date_to:
        clauses.append("created_time <= %s")
        params.append(f"{date_to} 23:59:59")
    where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
    rows = fetch_all(
        f"SELECT * FROM {T_LOG}{where} ORDER BY id DESC LIMIT %s",
        tuple(params) + (min(20000, max(1, int(max_rows))),),
    )
    return [_row_to_item(r) for r in rows]


def module_options() -> List[str]:
    """返回库中已出现的模块，供下拉筛选。"""
    if not _table_ready():
        return [v[0] for v in MODULE_MAP.values()] + ["其他"]
    try:
        rows = fetch_all(f"SELECT DISTINCT module FROM {T_LOG} ORDER BY module")
        mods = [r.get("module") for r in rows if r.get("module")]
        return mods or [v[0] for v in MODULE_MAP.values()] + ["其他"]
    except Exception:
        return [v[0] for v in MODULE_MAP.values()] + ["其他"]
