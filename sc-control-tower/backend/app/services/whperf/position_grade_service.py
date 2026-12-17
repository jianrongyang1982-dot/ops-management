"""岗位级别定义服务 —— bidb.wh_perf_position_grade。

级别决定「岗位工资标准金额（position_wage_std）」与基本工资范围。
不使用编制份额、没有每份额岗位工资（用户 2026-12-13 第 17 条定稿）。
表结构见 仓库计效系统_数据库变更_v1.2.sql（C 段）。
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from app.core import bidb_database as db

from .common import is_missing_table_error, num, row_out, rows_out, s, to_int

T_PG = "bidb.wh_perf_position_grade"


def _normalize(data: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "grade_code": s(data.get("grade_code")),
        "grade_name": s(data.get("grade_name")),
        "grade_name_en": s(data.get("grade_name_en")) or s(data.get("grade_name")),
        "position_wage_std": num(data.get("position_wage_std")),
        "salary_min": num(data.get("salary_min")),
        "salary_max": num(data.get("salary_max")),
        "is_skill": to_int(data.get("is_skill"), 1),
        "sort_no": to_int(data.get("sort_no"), 0),
        "enabled": to_int(data.get("enabled"), 1),
        "remark": s(data.get("remark")) or None,
    }


def list_items(enabled_only: bool = False) -> Dict[str, Any]:
    where = " WHERE enabled=1" if enabled_only else ""
    sql = f"SELECT * FROM {T_PG}{where} ORDER BY sort_no, grade_code"
    try:
        rows = db.fetch_all(sql)
    except Exception as exc:
        if is_missing_table_error(exc):
            return {"items": [], "total": 0, "tableReady": False,
                    "message": "wh_perf_position_grade 表尚未建立，请先执行数据库变更脚本 v1.2"}
        raise
    items = rows_out(rows)
    return {"items": items, "total": len(items), "tableReady": True}


def get(row_id: int) -> Optional[Dict[str, Any]]:
    return row_out(db.fetch_one(f"SELECT * FROM {T_PG} WHERE id=%s", (row_id,)))


def _get_by_code(grade_code: str) -> Optional[Dict[str, Any]]:
    return row_out(db.fetch_one(f"SELECT * FROM {T_PG} WHERE grade_code=%s", (grade_code,)))


def create(data: Dict[str, Any], user: str = "sys") -> Dict[str, Any]:
    d = _normalize(data)
    if not d["grade_code"]:
        raise ValueError("级别编码不能为空")
    if not d["grade_name"]:
        raise ValueError("级别名称不能为空")
    if _get_by_code(d["grade_code"]):
        raise ValueError(f"级别编码 {d['grade_code']} 已存在")
    new_id = db.insert(
        f"INSERT INTO {T_PG} (grade_code, grade_name, grade_name_en, position_wage_std, "
        "salary_min, salary_max, is_skill, sort_no, enabled, remark, dbsplitcode, creator, modifier) "
        "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
        (d["grade_code"], d["grade_name"], d["grade_name_en"], d["position_wage_std"],
         d["salary_min"], d["salary_max"], d["is_skill"], d["sort_no"], d["enabled"],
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
    if not d["grade_code"] or not d["grade_name"]:
        raise ValueError("级别编码与名称不能为空")
    dup = _get_by_code(d["grade_code"])
    if dup and dup["id"] != row_id:
        raise ValueError(f"级别编码 {d['grade_code']} 已存在")
    db.execute(
        f"UPDATE {T_PG} SET grade_code=%s, grade_name=%s, grade_name_en=%s, "
        "position_wage_std=%s, salary_min=%s, salary_max=%s, is_skill=%s, sort_no=%s, "
        "enabled=%s, remark=%s, modifier=%s WHERE id=%s",
        (d["grade_code"], d["grade_name"], d["grade_name_en"], d["position_wage_std"],
         d["salary_min"], d["salary_max"], d["is_skill"], d["sort_no"], d["enabled"],
         d["remark"], user, row_id),
    )
    return get(row_id)


def delete(row_id: int) -> Dict[str, Any]:
    affected = db.execute(f"DELETE FROM {T_PG} WHERE id=%s", (row_id,))
    return {"id": row_id, "deleted": affected}
