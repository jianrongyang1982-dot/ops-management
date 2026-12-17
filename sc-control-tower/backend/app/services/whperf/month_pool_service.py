"""月度绩效池服务 —— bidb.wh_perf_month_pool。

核心公式（v1.2，不设金额封顶）：
    pool_amount = delivery_amount × k0
其中 k0 为「主体系数快照」，取自 bidb.bu_def.k0（执行时点值，写入后不随调价追溯）。

数据来源（用户 2026-12-13 明确）：
    配送额由 WMS 配送数据自动生成（APScheduler 定时取数），无需手工录入；
    在 WMS 取数 SQL 未提供前，sync 返回「未配置」提示，可由人工先录入试运行。
表结构见 仓库计效系统_数据库变更_v1.2.sql（D 段）。
"""
from __future__ import annotations

import uuid
from typing import Any, Dict, List, Optional

from app.core import bidb_database as db

from .common import (ci_get, is_missing_table_error, num, resolve_column,
                     row_out, rows_out, s, to_int)

T_MP = "bidb.wh_perf_month_pool"
T_BU = "bidb.bu_def"
# 主体系数字段候选列名（真实列可能是 k0 / K0 / K）
_K0_CANDIDATES = ["k0", "K0", "K"]


def _get_bu_k0(bu_code: str) -> Optional[float]:
    """读取 BU 的主体系数 k0（字段可能尚未 ALTER 添加，异常时降级为 None）。

    列名通过 information_schema 动态解析，兼容 k0 / K0 / K。
    """
    col = resolve_column("bidb", "bu_def", _K0_CANDIDATES)
    if not col:
        return None
    try:
        row = db.fetch_one(f"SELECT `{col}` AS k0 FROM {T_BU} WHERE bu_code=%s", (s(bu_code),))
    except Exception:
        return None
    if not row:
        return None
    return num(ci_get(row, "k0"))


def compute_pool(delivery_amount: float, k0: float) -> float:
    """绩效池 = 配送额 × k0（不封顶）。四舍五入到分。"""
    return round(num(delivery_amount) * num(k0), 2)


def preview(bu_code: str, delivery_amount: float, k0: Optional[float] = None) -> Dict[str, Any]:
    """试算（不落库）：给定配送额与 k0（缺省取 bu_def.k0）计算绩效池。"""
    if k0 is None:
        k0 = _get_bu_k0(bu_code)
    if k0 is None:
        raise ValueError("未取到该 BU 的主体系数 k0，请先在「主体」维护 k0")
    return {
        "bu_code": s(bu_code),
        "delivery_amount": num(delivery_amount),
        "k0": num(k0),
        "pool_amount": compute_pool(delivery_amount, k0),
    }


def list_items(period: Optional[str] = None, bu_code: Optional[str] = None,
               year: Optional[int] = None) -> Dict[str, Any]:
    clauses, params = [], []
    if period:
        clauses.append("p.period=%s")
        params.append(s(period))
    if bu_code:
        clauses.append("p.bu_code=%s")
        params.append(s(bu_code))
    if year:
        clauses.append("p.period_year=%s")
        params.append(year)
    where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
    sql = (
        "SELECT p.*, b.bu_name, b.bu_name_en "
        f"FROM {T_MP} p LEFT JOIN {T_BU} b ON b.bu_code=p.bu_code{where} "
        "ORDER BY p.period DESC, p.bu_code"
    )
    try:
        rows = db.fetch_all(sql, tuple(params))
    except Exception as exc:
        if is_missing_table_error(exc):
            return {"items": [], "total": 0, "tableReady": False,
                    "message": "wh_perf_month_pool 表尚未建立，请先执行数据库变更脚本 v1.2"}
        raise
    items = rows_out(rows)
    # 兼容 k0 列被折叠成 K/K0：统一归一化为 k0 键
    for r in items:
        r["k0"] = num(ci_get(r, "k0"))
    total_pool = sum(num(ci_get(r, "pool_amount")) for r in items)
    return {"items": items, "total": len(items), "tableReady": True,
            "total_pool": round(total_pool, 2)}


def upsert_manual(data: Dict[str, Any], user: str = "sys") -> Dict[str, Any]:
    """人工录入 / 更新某月某 BU 的配送额并重算绩效池（calc_source=MANUAL）。"""
    bu_code = s(data.get("bu_code"))
    period = s(data.get("period"))
    if not bu_code or not period:
        raise ValueError("BU 与期间(YYYY-MM)不能为空")
    if len(period) != 7 or period[4] != "-":
        raise ValueError("期间格式应为 YYYY-MM")
    year, month = int(period[:4]), int(period[5:7])
    k0 = data.get("k0")
    snapshot = num(k0) if k0 is not None else _get_bu_k0(bu_code)
    if snapshot is None:
        raise ValueError("未取到该 BU 的主体系数 k0，请先维护")
    delivery = num(data.get("delivery_amount"))
    pool = compute_pool(delivery, snapshot)

    # wh_perf_month_pool 的 k0 列名同样动态解析，兼容 k0/K0/K
    mp_col = resolve_column("bidb", "wh_perf_month_pool", _K0_CANDIDATES) or "k0"
    exist = db.fetch_one(f"SELECT id FROM {T_MP} WHERE bu_code=%s AND period=%s", (bu_code, period))
    if exist:
        db.execute(
            f"UPDATE {T_MP} SET delivery_amount=%s, `{mp_col}`=%s, pool_amount=%s, "
            "calc_source='MANUAL', modifier=%s WHERE id=%s",
            (delivery, snapshot, pool, user, exist["id"]),
        )
        row_id = exist["id"]
    else:
        row_id = db.insert(
            f"INSERT INTO {T_MP} (bu_code, period, period_year, period_month, delivery_amount, "
            f"`{mp_col}`, pool_amount, calc_source, status, dbsplitcode, creator, modifier) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s,'MANUAL','草稿','1',%s,%s)",
            (bu_code, period, year, month, delivery, snapshot, pool, user, user),
        )
    result = row_out(db.fetch_one(f"SELECT * FROM {T_MP} WHERE id=%s", (row_id,)))
    if result:
        result["k0"] = num(ci_get(result, "k0"))
    return result  # type: ignore[return-value]


def sync_from_wms(period: str, user: str = "sys") -> Dict[str, Any]:
    """从 WMS 配送数据自动生成某月绩效池。

    ⚠️ WMS 配送额取数 SQL 尚未提供（P0 待确认），此处返回未配置提示，不落库。
    待用户提供「连接 + 语句 + BU/仓库字段 + 取数时点」后在此实现：
        for bu in bu_def: delivery = wms_query(bu, period); upsert(delivery × k0, calc_source='WMS')
    """
    return {
        "ok": False,
        "configured": False,
        "period": s(period),
        "message": "WMS 配送额取数 SQL 尚未配置，暂不能自动生成；可先人工录入试算。",
    }
