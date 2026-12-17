"""主体（BU）k0 服务 —— 复用 bidb.bu_def，仅围绕「主体系数 k0」读写。

不新建主体表（用户 2026-12-14 明确：主体复用 bidb.bu_def）。
k0 字段由 SQL v1.2 的 ALTER 添加；未添加前本服务只读降级、写入给出明确提示。

⚠️ 列名兼容（2026-12-17）：部分库把 `k0` 折叠成 `K`/`K0`，导致写死 `k0` 会报
   「Unknown column」。本服务通过 information_schema 动态解析真实列名，并用
   `AS k0` 别名 + 大小写不敏感读取统一结果键，兼容 k0 / K0 / K 三种情况。
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from app.core import bidb_database as db

from .common import ci_get, num, resolve_column, s

T_BU = "bidb.bu_def"
# 候选列名，按优先级排列（真实列可能是 k0 / K0 / K）
_K0_CANDIDATES = ["k0", "K0", "K"]


def _k0_col() -> Optional[str]:
    """解析 bu_def 中主体系数字段的真实列名。"""
    return resolve_column("bidb", "bu_def", _K0_CANDIDATES)


def options(enabled_only: bool = True) -> Dict[str, Any]:
    """返回 BU 下拉（含 k0）。k0 列不存在时降级为 k0=0 并给出提示。"""
    where = " WHERE status=1" if enabled_only else ""
    col = _k0_col()
    if col:
        rows = db.fetch_all(
            f"SELECT bu_code, bu_name, bu_name_en, `{col}` AS k0 FROM {T_BU}{where} "
            "ORDER BY bu_code"
        )
        has_k0 = True
    else:
        rows = db.fetch_all(
            f"SELECT bu_code, bu_name, bu_name_en FROM {T_BU}{where} ORDER BY bu_code"
        )
        has_k0 = False
    items = [{
        "bu_code": s(r.get("bu_code")),
        "bu_name": s(r.get("bu_name")),
        "bu_name_en": s(r.get("bu_name_en")),
        "label": s(r.get("bu_name")) or s(r.get("bu_name_en")) or s(r.get("bu_code")),
        "k0": num(ci_get(r, "k0")) if has_k0 else 0,
    } for r in rows]
    return {"items": items, "total": len(items), "k0Ready": has_k0,
            "k0Column": col,
            "message": None if has_k0 else "bu_def.k0 字段尚未建立，请先执行数据库变更脚本 v1.2"}


def set_k0(bu_code: str, k0: float, user: str = "sys") -> Dict[str, Any]:
    """设置某 BU 的主体系数 k0（不设金额封顶）。"""
    code = s(bu_code)
    if not code:
        raise ValueError("BU 不能为空")
    if num(k0) < 0:
        raise ValueError("k0 不能为负数")
    col = _k0_col()
    if not col:
        raise ValueError("bu_def.k0 字段尚未建立，请先执行数据库变更脚本 v1.2")
    try:
        affected = db.execute(
            f"UPDATE {T_BU} SET `{col}`=%s, modifier=%s WHERE bu_code=%s",
            (num(k0), user, code),
        )
    except Exception as exc:
        msg = str(exc).lower()
        if "unknown column" in msg or "1054" in msg:
            raise ValueError("bu_def 中未找到主体系数字段（已尝试 k0/K0/K）")
        raise
    if not affected:
        raise ValueError(f"BU {code} 不存在")
    row = db.fetch_one(
        f"SELECT bu_code, bu_name, `{col}` AS k0 FROM {T_BU} WHERE bu_code=%s", (code,)
    )
    return {"bu_code": s(row.get("bu_code")), "bu_name": s(row.get("bu_name")),
            "k0": num(ci_get(row, "k0"))} if row else {"bu_code": code, "k0": num(k0)}
