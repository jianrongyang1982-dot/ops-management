# -*- coding: utf-8 -*-
"""
供应商资料查询（mdmbasedb.vender）
==================================
特点：
  - 只读；仅展示需求指定的 10 列（编码/名称/别名/英文名/上级供应商/审计字段）
  - 只取 entid = '1'
  - 查询条件：供应商编码(vendercode) / 供应商名称(vendername)，两框独立模糊匹配
  - 直接在 SQL 里 SELECT 指定列，不依赖 SHOW COLUMNS 动态列（避免展示大量无关字段）
"""
import json
from typing import Any, Dict, List, Optional, Tuple

from app.core import database as db
from app.services.master_data import common as c

ENTITY = "vender"

# 注册到白名单（register_entity 会校验 key 是否在 TABLES）
c.TABLES[ENTITY] = "mdmbasedb.vender"

# 供应商编码 / 名称 分离搜索参数（对齐 common._build_where 约定；本实体用自定义 SQL 直接读取）
c.CODE_FIELD_BY_ENTITY[ENTITY] = "vendercode"
c.NAME_FIELD_BY_ENTITY[ENTITY] = "vendername"

# 展示列（顺序即页面列顺序；审计字段固定在后）
_COLUMNS: List[Dict[str, str]] = [
    {"field": "venderid", "label": "供应商ID"},
    {"field": "vendercode", "label": "供应商编码"},
    {"field": "vendername", "label": "供应商名称"},
    {"field": "venderlname", "label": "供应商英文名"},
    {"field": "venderename", "label": "供应商别名"},
    {"field": "headvenderid", "label": "上级供应商"},
    {"field": "creator", "label": "引入人"},
    {"field": "createtime", "label": "引入时间"},
    {"field": "modifier", "label": "修改人"},
    {"field": "modifytime", "label": "修改时间"},
]
_SELECT_COLS = [col["field"] for col in _COLUMNS]


def _filters(params: Dict[str, Any]) -> Dict[str, Any]:
    f = params.get("filters")
    if isinstance(f, str):
        try:
            f = json.loads(f)
        except (ValueError, TypeError):
            f = {}
    return f or {}


def _build_where(params: Dict[str, Any]) -> Tuple[str, tuple]:
    """构造 WHERE：entid='1' + 供应商编码/名称 模糊匹配。"""
    clauses: List[str] = ["entid = %s"]
    args: List[Any] = ["1"]

    filters = _filters(params)
    code_kw = str(
        params.get("code_kw")
        or filters.get("vendercode__like")
        or filters.get("vendercode")
        or ""
    ).strip()
    if code_kw:
        clauses.append("vendercode LIKE %s")
        args.append(f"%{code_kw}%")

    name_kw = str(
        params.get("name_kw")
        or filters.get("vendername__like")
        or filters.get("vendername")
        or ""
    ).strip()
    if name_kw:
        clauses.append("vendername LIKE %s")
        args.append(f"%{name_kw}%")

    return " AND ".join(clauses), tuple(args)


def query(params: Dict[str, Any], page: int = 1, page_size: int = 50) -> Dict[str, Any]:
    """分页查询供应商资料（只返回指定 10 列）。"""
    page = max(1, int(page or 1))
    page_size = min(500, max(1, int(page_size or 50)))
    where, args = _build_where(params)

    total_row = db.fetch_one(
        f"SELECT COUNT(*) AS n FROM mdmbasedb.vender WHERE {where}", args
    )
    total = int(total_row["n"]) if total_row else 0

    rows = db.fetch_all(
        f"SELECT {', '.join(_SELECT_COLS)} FROM mdmbasedb.vender "
        f"WHERE {where} ORDER BY vendercode, venderid LIMIT %s OFFSET %s",
        args + (page_size, (page - 1) * page_size),
    )
    c._format_datetimes(rows)
    return {
        "columns": [dict(col) for col in _COLUMNS],
        "items": rows,
        "total": total,
        "page": page,
        "page_size": page_size,
    }


def get_row(pk_field: str, pk_value: Any) -> Optional[Dict[str, Any]]:
    """按主键取单条供应商记录（仅指定列）。"""
    if pk_field not in _SELECT_COLS:
        return None
    row = db.fetch_one(
        f"SELECT {', '.join(_SELECT_COLS)} FROM mdmbasedb.vender "
        f"WHERE `{pk_field}` = %s AND entid = %s LIMIT 1",
        (pk_value, "1"),
    )
    if row:
        c._format_datetimes([row])
    return row


c.register_entity(ENTITY, __name__, query, get_row)
