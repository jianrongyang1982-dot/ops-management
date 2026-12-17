"""BU-仓库对照服务 —— bidb.wh_perf_bu_warehouse。

一个 BU 可对应多个仓库；同一 (bu_code, warehouse_code) 唯一。
表结构见 仓库计效系统_数据库变更_v1.2.sql（B 段）。
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from app.core import bidb_database as db

from .common import is_missing_table_error, num, row_out, rows_out, s, to_int

T_BW = "bidb.wh_perf_bu_warehouse"
T_BU = "bidb.bu_def"
DEFAULT_ENTID = "X-BEAUTY"


def _normalize(data: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "bu_code": s(data.get("bu_code")),
        "warehouse_code": s(data.get("warehouse_code")),
        "warehouse_name": s(data.get("warehouse_name")) or None,
        "status": to_int(data.get("status"), 1),
        "sort_no": to_int(data.get("sort_no"), 0),
        "remark": s(data.get("remark")) or None,
    }


def list_items(keyword: Optional[str] = None, bu_code: Optional[str] = None,
               status: Optional[int] = None) -> Dict[str, Any]:
    """列表查询：联表带出 BU 名称。表未建立时返回空集并提示。"""
    clauses, params = [], []
    if bu_code:
        clauses.append("w.bu_code=%s")
        params.append(s(bu_code))
    if status is not None:
        clauses.append("w.status=%s")
        params.append(status)
    if keyword:
        kw = f"%{s(keyword)}%"
        clauses.append("(w.bu_code LIKE %s OR w.warehouse_code LIKE %s OR w.warehouse_name LIKE %s)")
        params.extend([kw, kw, kw])
    where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
    sql = (
        "SELECT w.*, b.bu_name, b.bu_name_en "
        f"FROM {T_BW} w LEFT JOIN {T_BU} b ON b.bu_code=w.bu_code{where} "
        "ORDER BY w.bu_code, w.sort_no, w.warehouse_code"
    )
    try:
        rows = db.fetch_all(sql, tuple(params))
    except Exception as exc:  # 表未建立时降级
        if is_missing_table_error(exc):
            return {"items": [], "total": 0, "tableReady": False,
                    "message": "wh_perf_bu_warehouse 表尚未建立，请先执行数据库变更脚本 v1.2"}
        raise
    items = rows_out(rows)
    return {"items": items, "total": len(items), "tableReady": True}


def get(row_id: int) -> Optional[Dict[str, Any]]:
    return row_out(db.fetch_one(f"SELECT * FROM {T_BW} WHERE id=%s", (row_id,)))


def _get_by_key(bu_code: str, warehouse_code: str) -> Optional[Dict[str, Any]]:
    return row_out(db.fetch_one(
        f"SELECT * FROM {T_BW} WHERE bu_code=%s AND warehouse_code=%s",
        (bu_code, warehouse_code),
    ))


def create(data: Dict[str, Any], user: str = "sys") -> Dict[str, Any]:
    d = _normalize(data)
    if not d["bu_code"]:
        raise ValueError("BU 不能为空")
    if not d["warehouse_code"]:
        raise ValueError("仓库编码不能为空")
    if _get_by_key(d["bu_code"], d["warehouse_code"]):
        raise ValueError(f"仓库 {d['warehouse_code']} 已存在于 BU {d['bu_code']}")
    new_id = db.insert(
        f"INSERT INTO {T_BW} (bu_code, warehouse_code, warehouse_name, status, sort_no, remark, "
        "dbsplitcode, creator, modifier) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
        (d["bu_code"], d["warehouse_code"], d["warehouse_name"], d["status"], d["sort_no"],
         d["remark"], "1", user, user),
    )
    return get(new_id)  # type: ignore[return-value]


def update(row_id: int, data: Dict[str, Any], user: str = "sys") -> Optional[Dict[str, Any]]:
    old = get(row_id)
    if not old:
        return None
    merged = dict(old)
    merged.update({k: v for k, v in data.items() if v is not None})
    d = _normalize(merged)
    if not d["bu_code"] or not d["warehouse_code"]:
        raise ValueError("BU 与仓库编码不能为空")
    dup = _get_by_key(d["bu_code"], d["warehouse_code"])
    if dup and dup["id"] != row_id:
        raise ValueError(f"仓库 {d['warehouse_code']} 已存在于 BU {d['bu_code']}")
    db.execute(
        f"UPDATE {T_BW} SET bu_code=%s, warehouse_code=%s, warehouse_name=%s, status=%s, "
        "sort_no=%s, remark=%s, modifier=%s WHERE id=%s",
        (d["bu_code"], d["warehouse_code"], d["warehouse_name"], d["status"], d["sort_no"],
         d["remark"], user, row_id),
    )
    return get(row_id)


def delete(row_id: int) -> Dict[str, Any]:
    affected = db.execute(f"DELETE FROM {T_BW} WHERE id=%s", (row_id,))
    return {"id": row_id, "deleted": affected}
