# -*- coding: utf-8 -*-
"""
品牌资料查询（mdmbasedb.brand）
==============================
纯标准档案例子：隐藏字段只有默认的内部字段，无虚拟列、无树、无去重。
"""
from typing import Any, Dict, Optional

from app.services.master_data import common as c

_LABELS: Dict[str, str] = {
    "brandid": "品牌编码", "brandname": "品牌名称", "brandclass": "品牌类别",
    "headbrandid": "上级品牌编码", "brandstatus": "品牌状态", "brandurl": "品牌图片地址",
    "brandimportusername": "引入用户", "brandimportarea": "引入区域", "asid": "AS编码",
}
c.register_labels(_LABELS)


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


c.register_entity("brand", __name__, query, get_row)
