"""
订货单查询 SQL 专用日志：写入 logs/order_sql.log，按大小轮转。
记录每次查询的耗时、行数、参数、SQL 全文，慢查询用 WARNING 级别单独标记，
便于定位性能瓶颈。
"""
import logging
import os
import re
from logging.handlers import RotatingFileHandler
from typing import Any, Dict, Optional

# 日志目录：与 docker-compose 挂载卷 ./logs:/app/backend/logs 对应
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LOG_DIR = os.path.join(BASE_DIR, "logs")
LOG_FILE = os.path.join(LOG_DIR, "order_sql.log")
os.makedirs(LOG_DIR, exist_ok=True)

# 慢查询阈值（秒）：SQL 执行耗时超过该值记 WARNING
SLOW_SECONDS = 3.0

logger = logging.getLogger("order.sql")
logger.setLevel(logging.INFO)
logger.propagate = False  # 不冒泡到根 logger，避免控制台重复输出

if not logger.handlers:
    _handler = RotatingFileHandler(
        LOG_FILE, maxBytes=10 * 1024 * 1024, backupCount=5, encoding="utf-8"
    )
    _handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
    logger.addHandler(_handler)


def _compact_sql(sql: str, max_len: int = 30000) -> str:
    """SQL 压缩为单行（便于 grep），超长截断。"""
    s = re.sub(r"\s+", " ", (sql or "").strip())
    return s if len(s) <= max_len else s[:max_len] + "...(truncated)"


def _quote(v: Any) -> str:
    """把参数值转成 SQL 字面量。"""
    if v is None:
        return "NULL"
    if isinstance(v, bool):
        return "1" if v else "0"
    if isinstance(v, (int, float)):
        return str(v)
    s = str(v).replace("\\", "\\\\").replace("'", "''")
    return f"'{s}'"


def render_sql(sql: str, params: Dict[str, Any]) -> str:
    """
    把命名参数 %(name)s 替换为实际值，生成可直接在数据库客户端执行的 SQL。
    只匹配 %(name)s 形式，SQL 中其他 % 字符不受影响。
    """
    if not sql:
        return ""

    def _repl(m: "re.Match[str]") -> str:
        return _quote(params.get(m.group(1)))

    try:
        return re.sub(r"%\((\w+)\)s", _repl, sql)
    except Exception:
        return sql


def _fmt_params(params: Dict[str, Any]) -> str:
    """参数格式化为 k=v 形式（跳过 limit）。"""
    try:
        items = [
            f"{k}={v!r}"
            for k, v in sorted(params.items())
            if k != "limit" and v not in (None, "")
        ]
        return "{" + ", ".join(items) + "}"
    except Exception:
        return str(params)


def log_query(
    *,
    user: str,
    sql_elapsed: float,
    total_elapsed: float,
    rows: int,
    params: Dict[str, Any],
    sql: str,
    cached: bool = False,
    error: str = "",
    extra: Optional[Dict[str, Any]] = None,
) -> None:
    """
    记录一次订货单查询。
      sql_elapsed   数据库执行耗时（秒）
      total_elapsed 接口总耗时（含汇总聚合，秒）
      rows          返回明细行数
    """
    slow = sql_elapsed >= SLOW_SECONDS
    if error:
        level, head = logging.ERROR, "QUERY FAIL"
    elif slow:
        level, head = logging.WARNING, "SLOW QUERY"
    elif cached:
        level, head = logging.INFO, "QUERY CACHE"
    else:
        level, head = logging.INFO, "QUERY OK"

    parts = [
        head,
        f"user={user or '-'}",
        f"sql={sql_elapsed:.2f}s",
        f"total={total_elapsed:.2f}s",
        f"rows={rows}",
        f"cached={int(cached)}",
        f"params={_fmt_params(params)}",
    ]
    if extra:
        parts.append("extra=" + ", ".join(f"{k}={v}" for k, v in extra.items()))
    if error:
        parts.append(f"error={error}")
    if not cached:
        # sqlText 记录参数已代入的完整 SQL，可直接复制到数据库客户端执行
        parts.append("sqlText=" + _compact_sql(render_sql(sql, params)))
    logger.log(level, " | ".join(parts))


def read_log(lines: int = 200) -> str:
    """读取日志末尾 N 行（供排查接口使用）。"""
    if not os.path.isfile(LOG_FILE):
        return ""
    try:
        with open(LOG_FILE, "r", encoding="utf-8", errors="replace") as f:
            all_lines = f.readlines()
        return "".join(all_lines[-lines:])
    except Exception:
        return ""
