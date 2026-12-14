# -*- coding: utf-8 -*-
"""
品牌资料查询（mdmbasedb.brand）
==============================
标准档案例子：隐藏内部字段与「品牌类别/上级品牌编码」，无虚拟列、无树、无去重。
品牌状态通过 glsdb.lookupitem(UIBRANDSTATUS0) 编码转名称。
"""
from typing import Any, Dict, Optional

from app.core import database as db
from app.services.master_data import common as c

ENTITY = "brand"

_LABELS: Dict[str, str] = {
    "brandid": "品牌编码", "brandname": "品牌名称", "brandclass": "品牌类别",
    "headbrandid": "上级品牌编码", "brandstatus": "品牌状态", "brandurl": "品牌图片地址",
    "brandimportusername": "引入用户", "brandimportarea": "引入区域", "asid": "AS编码",
}
c.register_labels(_LABELS)

# 隐藏字段：内部字段 + 品牌类别 / 上级品牌编码
c.HIDE_FIELDS_BY_ENTITY[ENTITY] = {
    "id", "entid", "dbsplitcode",
    "brandclass", "headbrandid",
}


def query(params: Dict[str, Any], page: int = 1, page_size: int = 50) -> Dict[str, Any]:
    """分页查询品牌资料。"""
    raw_cols = c._raw_columns("brand")
    cols = c._inject_virtual_columns("brand", c._order_columns("brand", raw_cols))
    where, args = c._build_where("brand", params, raw_cols)
    return c.run_paged_query(
        table=c.TABLES["brand"],
        cols=cols,
        where=where,
        args=args,
        order_sql=c._order_by("brand", raw_cols),
        page=page,
        page_size=page_size,
    )


def get_row(pk_field: str, pk_value: Any) -> Optional[Dict[str, Any]]:
    """按主键字段取单条品牌记录。"""
    return c.run_single_row("brand", pk_field, pk_value)


# ---------------------------------------------------------------------------
# 品牌字典：编码 -> 名称
# ---------------------------------------------------------------------------
def brand_lookups() -> Dict[str, Dict[str, str]]:
    """
    品牌编码字段 -> {code: name} 映射，供前端把编码显示为名称。
      brandstatus  品牌状态   glsdb.lookupitem UIBRANDSTATUS0
    """
    out: Dict[str, Dict[str, str]] = {}
    try:
        rows = db.fetch_all(
            "SELECT fieldvalue AS c, lookup AS n FROM glsdb.lookupitem "
            "WHERE lookupid = 'UIBRANDSTATUS0' AND locale = 'en-US' AND dbsplitcode = %s "
            "ORDER BY fieldvalue",
            (c.DB_SPLIT_CODE,),
        )
        m: Dict[str, str] = {}
        for r in rows:
            code = str(r.get("c") or "").strip()
            if code and code not in m:
                m[code] = str(r.get("n") or code).strip() or code
        if m:
            out["brandstatus"] = m
    except Exception:
        pass
    return out


c.register_entity("brand", __name__, query, get_row)
