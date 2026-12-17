"""whperf 通用工具。"""
from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional


def s(val: Any) -> str:
    """安全转字符串并去空白。"""
    if val is None:
        return ""
    return str(val).strip()


def num(val: Any, default: float = 0.0) -> float:
    """安全转浮点。"""
    if val is None or val == "":
        return default
    if isinstance(val, Decimal):
        return float(val)
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


def to_int(val: Any, default: int = 0) -> int:
    try:
        return int(float(s(val)))
    except (TypeError, ValueError):
        return default


def row_out(row: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """把 Decimal / date / datetime 转成 JSON 友好类型。"""
    if row is None:
        return None
    out = dict(row)
    for k, v in list(out.items()):
        if isinstance(v, Decimal):
            out[k] = float(v)
        elif isinstance(v, datetime):
            out[k] = v.strftime("%Y-%m-%d %H:%M:%S")
        elif isinstance(v, date):
            out[k] = v.strftime("%Y-%m-%d")
    return out


def rows_out(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return [row_out(r) for r in rows]


def is_missing_table_error(exc: Exception) -> bool:
    """判断异常是否为「表不存在」（表尚未按 SQL 建立时降级用）。"""
    msg = str(exc).lower()
    return ("doesn't exist" in msg) or ("does not exist" in msg) or ("1146" in msg)


def ci_get(row: Optional[Dict[str, Any]], key: str, default: Any = None) -> Any:
    """大小写不敏感地取字典字段。

    某些库/驱动会把结果集列名改成全大写（如 k0 -> K0 / K），
    用本函数读取可避免 row.get("k0") 取不到值。
    """
    if not row:
        return default
    if key in row:
        return row[key]
    lower = key.lower()
    for k, v in row.items():
        if isinstance(k, str) and k.lower() == lower:
            return v
    return default


# 列名解析缓存： (schema, table, candidates) -> 真实列名 / None
_COL_CACHE: Dict[tuple, Optional[str]] = {}


def resolve_column(schema: str, table: str, candidates: List[str],
                   default: Optional[str] = None) -> Optional[str]:
    """从 information_schema 解析真实列名（大小写不敏感匹配候选）。

    场景：DDL 在不同库/模式下可能把 `k0` 折叠成 `K`/`K0`，写死列名会报
    「Unknown column」。本函数查询真实列名并缓存，供 SQL 拼装使用。
    解析失败（无权限/异常）时返回 default。
    """
    cache_key = (schema.lower(), table.lower(), tuple(c.lower() for c in candidates))
    if cache_key in _COL_CACHE:
        return _COL_CACHE[cache_key]
    result: Optional[str] = default
    try:
        from app.core import bidb_database as db  # 延迟导入，避免循环依赖
        rows = db.fetch_all(
            "SELECT COLUMN_NAME FROM information_schema.COLUMNS "
            "WHERE TABLE_SCHEMA=%s AND TABLE_NAME=%s",
            (schema, table),
        )
        lowered = {}
        for r in rows:
            name = ci_get(r, "COLUMN_NAME") or ci_get(r, "column_name")
            if name:
                lowered[str(name).lower()] = str(name)
        for cand in candidates:
            if cand.lower() in lowered:
                result = lowered[cand.lower()]
                break
    except Exception:
        result = default
    _COL_CACHE[cache_key] = result
    return result


def clear_column_cache() -> None:
    _COL_CACHE.clear()
