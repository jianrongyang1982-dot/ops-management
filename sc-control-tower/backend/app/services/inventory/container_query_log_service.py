"""
集装箱查询日志服务（只记录「集装箱查询」页的检索行为）

- write_log：每次调用 /containers/track 时写入一条日志，记录人员、时间、请求参数(JSON)、
  结果摘要等；**写日志失败只记应用日志，绝不影响查询主流程**。
- list_logs：供前端「查询日志」查看，按人员/单号/日期检索，只读。

注意：日志表由 deploy/sql/bidb_container_query_log.sql 创建，需用户手工执行；
表不存在时 write_log 自动跳过（仅做一次只读探测），list_logs 抛出可读错误。
"""
import json
import logging
import time
from datetime import date, datetime
from typing import Any, Dict, List, Optional

from app.core.database import fetch_all, fetch_one, execute

logger = logging.getLogger(__name__)

T_LOG = "bidb.ops_container_query_log"

# 表是否就绪的短期缓存：(ok, 时间戳)，避免每次查询都探测
_ready: Dict[str, Any] = {"ok": False, "ts": 0.0}


def _table_ready() -> bool:
    now = time.time()
    if _ready["ok"] and now - _ready["ts"] < 300:
        return True
    if not _ready["ok"] and now - _ready["ts"] < 30:
        return False
    try:
        fetch_one(f"SELECT 1 FROM {T_LOG} LIMIT 1")
        _ready["ok"] = True
        _ready["ts"] = now
        return True
    except Exception:
        _ready["ok"] = False
        _ready["ts"] = now
        return False


def _s(v: Any, n: int) -> str:
    return ("" if v is None else str(v))[:n]


def write_log(
    operator: str = "",
    operator_name: str = "",
    ip: str = "",
    user_agent: str = "",
    bl: str = "",
    container_no: str = "",
    pol: str = "",
    ship_co: str = "",
    mode: str = "",
    success: bool = False,
    message: str = "",
    result_summary: Optional[Dict[str, Any]] = None,
    request_payload: Optional[Dict[str, Any]] = None,
    status_code: Optional[int] = None,
) -> None:
    """写入一条查询日志（表不存在或任何异常都静默跳过，不影响主流程）。

    request_payload：**实际发送给飞驼的完整报文**（9 字段），一并落库便于排查；
    request_json 同时保留用户输入(bl/container_no/pol/ship_co)与 sent(实际报文)、status_code。
    """
    try:
        if not _table_ready():
            return
        request_json = json.dumps(
            {
                "bl": bl,
                "container_no": container_no,
                "pol": pol,
                "ship_co": ship_co,
                "status_code": status_code,
                "sent": request_payload or {},
            },
            ensure_ascii=False,
        )
        result_json = json.dumps(result_summary or {}, ensure_ascii=False) if result_summary else ""
        execute(
            f"""INSERT INTO {T_LOG}
                (operator, operator_name, ip, user_agent, bl, container_no, pol, ship_co,
                 request_json, mode, success, message, result_json, created_time)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,NOW())""",
            (
                _s(operator, 64), _s(operator_name, 128), _s(ip, 64), _s(user_agent, 300),
                _s(bl, 100), _s(container_no, 50), _s(pol, 50), _s(ship_co, 64),
                request_json, _s(mode, 20), 1 if success else 0, _s(message, 500), result_json,
            ),
        )
    except Exception as exc:  # noqa: BLE001
        logger.warning("写入集装箱查询日志失败(已忽略): %s", exc)


def _row_out(row: Dict[str, Any]) -> Dict[str, Any]:
    out = dict(row)
    for k, v in list(out.items()):
        if isinstance(v, (datetime, date)):
            out[k] = v.strftime("%Y-%m-%d %H:%M:%S" if isinstance(v, datetime) else "%Y-%m-%d")
    # 解析 JSON 串，便于前端直接展示
    for jk in ("request_json", "result_json"):
        if out.get(jk):
            try:
                out[jk] = json.loads(out[jk])
            except Exception:
                pass
    return out


def list_logs(
    operator: str = "",
    bl: str = "",
    container_no: str = "",
    success: str = "",
    date_from: str = "",
    date_to: str = "",
    page: int = 1,
    page_size: int = 20,
) -> Dict[str, Any]:
    if not _table_ready():
        raise RuntimeError("集装箱查询日志表尚未创建，请先执行 deploy/sql/bidb_container_query_log.sql")

    where: List[str] = []
    args: List[Any] = []
    if operator:
        where.append("operator LIKE %s")
        args.append(f"%{operator}%")
    if bl:
        where.append("bl LIKE %s")
        args.append(f"%{bl}%")
    if container_no:
        where.append("container_no LIKE %s")
        args.append(f"%{container_no}%")
    if success in ("0", "1"):
        where.append("success = %s")
        args.append(int(success))
    if date_from:
        where.append("created_time >= %s")
        args.append(f"{date_from} 00:00:00")
    if date_to:
        where.append("created_time <= %s")
        args.append(f"{date_to} 23:59:59")
    clause = (" WHERE " + " AND ".join(where)) if where else ""

    total_row = fetch_one(f"SELECT COUNT(*) AS n FROM {T_LOG}{clause}", tuple(args))
    total = int((total_row or {}).get("n") or 0)

    page = max(1, int(page or 1))
    size = min(max(1, int(page_size or 20)), 200)
    offset = (page - 1) * size
    rows = fetch_all(
        f"SELECT * FROM {T_LOG}{clause} ORDER BY id DESC LIMIT %s OFFSET %s",
        tuple(args) + (size, offset),
    )
    return {"total": total, "page": page, "page_size": size, "items": [_row_out(r) for r in rows]}
