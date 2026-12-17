"""岗位系数服务 —— 只读 ucsdb.ent_post.coefficient。

用户口径（2026-12-14）：
    岗位系数直接取 Posts 主数据 ucsdb.ent_post.coefficient，不新建系数表。
    原文：SELECT postcode, postname, t1.coefficient FROM ent_post t1 WHERE postcode LIKE 'P06'

说明：
  - 仓库挂 P06 岗位树；此处默认取 postcode LIKE 'P06%'（含下级），如需仅精确匹配可传 prefix='P06'。
  - coefficient 是否即「岗位系数 kᵢ」以及是否需归一化，仍需业务确认（见开发文档 P0 待确认）。
  - 本服务只读，不提供写接口。
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from app.core import bidb_database as db

from .common import num, rows_out, s

T_POST = "ucsdb.ent_post"


def list_items(keyword: Optional[str] = None, prefix: str = "P06",
               include_children: bool = True) -> Dict[str, Any]:
    """查询 P06 岗位树的岗位系数（只读）。

    include_children=True 时使用 LIKE 'P06%'，否则精确匹配 prefix。
    """
    like = f"{s(prefix)}%" if include_children else s(prefix)
    clauses = ["postcode LIKE %s"]
    params: list = [like]
    if keyword:
        kw = f"%{s(keyword)}%"
        clauses.append("(postcode LIKE %s OR postname LIKE %s)")
        params.extend([kw, kw])
    where = " WHERE " + " AND ".join(clauses)
    sql = f"SELECT postcode, postname, coefficient FROM {T_POST}{where} ORDER BY postcode"
    rows = db.fetch_all(sql, tuple(params))
    items = []
    for r in rows:
        items.append({
            "postcode": s(r.get("postcode")),
            "postname": s(r.get("postname")),
            "coefficient": num(r.get("coefficient")),
        })
    return {"items": items, "total": len(items), "prefix": like,
            "message": None if items else "未取到 P06 岗位系数，请确认 ucsdb.ent_post 数据与只读授权"}
