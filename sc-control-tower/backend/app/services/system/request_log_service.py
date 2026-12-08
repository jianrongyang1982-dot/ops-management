"""
请求日志服务。

- write_log：全局中间件调用，记录所有 API 请求（含 GET）；写入失败只记日志，绝不影响主请求。
- list_logs / export_logs / clear_logs：供前端查询、导出与清空。
- 与 operation_log_service（仅写操作审计）并存。
"""
import json
import logging
from typing import Any, Dict, List, Optional

from app.core.database import fetch_all, fetch_one, execute

logger = logging.getLogger(__name__)

T_LOG = "bidb.ops_request_log"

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


def mask_query(raw: str) -> str:
    """对查询串做敏感字段打码，避免明文密码出现在日志。"""
    if not raw:
        return ""
    text = raw
    try:
        # ?q={"password":"x"} 形式：整体解析 JSON 后打码
        from urllib.parse import parse_qsl, urlencode, unquote
        pairs = parse_qsl(text, keep_blank_values=True)
        out = []
        for k, v in pairs:
            if k.lower() in SENSITIVE_KEYS:
                out.append((k, MASK))
                continue
            if k == "q":
                try:
                    obj = json.loads(v)

                    def scrub(x: Any) -> Any:
                        if isinstance(x, dict):
                            return {kk: (MASK if str(kk).lower() in SENSITIVE_KEYS else scrub(vv)) for kk, vv in x.items()}
                        if isinstance(x, list):
                            return [scrub(i) for i in x]
                        return x

                    out.append((k, json.dumps(scrub(obj), ensure_ascii=False)))
                except Exception:
                    out.append((k, MASK))
            else:
                out.append((k, v))
        return urlencode(out)[:1000]
    except Exception:
        return text[:1000]


def write_log(
    operator: str,
    operator_name: str,
    method: str,
    path: str,
    query_string: str,
    ip: str,
    user_agent: str,
    status_code: int,
    success: bool,
    duration_ms: int,
    error_msg: str = "",
    lang: str = "zhCN",
) -> None:
    """写一条请求日志。任何异常都被吞掉，保证不影响业务请求。"""
    if not _table_ready():
        return
    try:
        module = resolve_module(path, lang)
        description = f"{module} · {method}"
        execute(
            f"""
            INSERT INTO {T_LOG}
              (operator, operator_name, module, path, method, query_string, ip, user_agent,
               status_code, success, duration_ms, description, error_msg, created_time)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW())
            """,
            (
                (operator or "")[:64],
                (operator_name or "")[:128],
                module[:64],
                (path or "")[:500],
                (method or "")[:10],
                mask_query(query_string)[:1000],
                (ip or "")[:64],
                (user_agent or "")[:300],
                int(status_code or 0),
                1 if success else 0,
                int(duration_ms or 0),
                (description or "")[:500],
                (error_msg or "")[:500],
            ),
        )
    except Exception as exc:
        logger.warning("写请求日志失败: %s", exc)


def _row_to_item(row: Dict[str, Any]) -> Dict[str, Any]:
    item = dict(row)
    item["success"] = bool(item.get("success"))
    item["duration_ms"] = int(item.get("duration_ms") or 0)
    item["status_code"] = int(item.get("status_code") or 0)
    for k in ("created_time",):
        if item.get(k):
            item[k] = str(item[k])
    return item


def _build_where(
    path: str = "",
    ip: str = "",
    method: str = "",
    status_code: Optional[int] = None,
    date_from: str = "",
    date_to: str = "",
):
    clauses: List[str] = []
    params: List[Any] = []
    if path:
        clauses.append("path LIKE %s")
        params.append(f"%{path}%")
    if ip:
        clauses.append("ip LIKE %s")
        params.append(f"%{ip}%")
    if method:
        clauses.append("method = %s")
        params.append(method)
    if status_code:
        clauses.append("status_code = %s")
        params.append(int(status_code))
    if date_from:
        clauses.append("created_time >= %s")
        params.append(f"{date_from} 00:00:00")
    if date_to:
        clauses.append("created_time <= %s")
        params.append(f"{date_to} 23:59:59")
    return ((" WHERE " + " AND ".join(clauses)) if clauses else ""), params


def list_logs(
    path: str = "",
    ip: str = "",
    method: str = "",
    status_code: Optional[int] = None,
    date_from: str = "",
    date_to: str = "",
    page: int = 1,
    page_size: int = 20,
) -> Dict[str, Any]:
    where, params = _build_where(path, ip, method, status_code, date_from, date_to)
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
    path: str = "",
    ip: str = "",
    method: str = "",
    status_code: Optional[int] = None,
    date_from: str = "",
    date_to: str = "",
    max_rows: int = 5000,
) -> List[Dict[str, Any]]:
    where, params = _build_where(path, ip, method, status_code, date_from, date_to)
    rows = fetch_all(
        f"SELECT * FROM {T_LOG}{where} ORDER BY id DESC LIMIT %s",
        tuple(params) + (min(20000, max(1, int(max_rows))),),
    )
    return [_row_to_item(r) for r in rows]


def clear_logs() -> int:
    """清空请求日志，返回删除行数。"""
    try:
        return execute(f"DELETE FROM {T_LOG}")
    except Exception as exc:
        logger.warning("清空请求日志失败: %s", exc)
        return 0


def method_options() -> List[str]:
    return ["GET", "POST", "PUT", "DELETE", "PATCH"]
