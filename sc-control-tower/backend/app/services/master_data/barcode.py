# -*- coding: utf-8 -*-
"""
商品条码查询（mdmgoodsdb.goodsbar）
==================================
注意：条码的真实表名是 goodsbar（mdmgoodsdb.barcode 不存在）。
排序按 (gdid, gdbarid)，保证同一商品下的条码顺序稳定。
"""
from typing import Any, Dict, Optional

from app.services.master_data import common as c

ENTITY = "barcode"

_LABELS: Dict[str, str] = {
    "barcode": "条码", "barcode2": "辅条码", "sku": "SKU",
    "unit": "销售单位", "content": "含量", "origin": "商品产地",
    "gdskuid": "SKU编码", "gdbarid": "条码序号", "gdbarspec": "条码规格",
    "gdbarunit": "条码单位", "gdbarcd": "条码类别", "gdbarmemo": "条码备注",
    "gdbarpknum": "整箱数量", "gdbarspknum": "散装数量",
    "gdbariszpict": "有条码图", "gdbarismbar": "主条码", "gdbarispurbar": "采购条码",
    "flag": "标志",
}
c.register_labels(_LABELS)


def query(params: Dict[str, Any], page: int = 1, page_size: int = 50) -> Dict[str, Any]:
    """分页查询商品条码。"""
    raw_cols = c._raw_columns(ENTITY)
    cols = c._inject_virtual_columns(ENTITY, c._order_columns(ENTITY, raw_cols))
    where, args = c._build_where(ENTITY, params, raw_cols)
    return c.run_paged_query(
        table=c.TABLES[ENTITY],
        cols=cols,
        where=where,
        args=args,
        order_sql=c._order_by(ENTITY, raw_cols),
        page=page,
        page_size=page_size,
        entity=ENTITY,
    )


def get_row(pk_field: str, pk_value: Any) -> Optional[Dict[str, Any]]:
    """按主键字段取单条条码记录。"""
    return c.run_single_row(ENTITY, pk_field, pk_value)


c.register_entity(ENTITY, __name__, query, get_row)
