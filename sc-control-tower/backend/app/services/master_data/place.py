# -*- coding: utf-8 -*-
"""
存货地资料查询（mdmbasedb.place）
================================
特点：
  - 只取配送中心机构下的存货地（EXTRA_WHERE_BY_ENTITY 已在 common 中登记）
  - 表内存在仅自增 id 不同的重复业务记录，按 placeid 去重
"""
from typing import Any, Dict, Optional

from app.services.master_data import common as c

_LABELS: Dict[str, str] = {
    "placeid": "存货地编码", "placename": "存货地名称", "placetypeid": "存货地类型",
}
c.register_labels(_LABELS)

ENTITY = "place"

# 隐藏字段：标志 / 是否核算品类 / 核算品类编码 不展示（表格列、右侧详情、关键词搜索均不参与）
c.HIDE_FIELDS_BY_ENTITY[ENTITY] = {
    "id", "entid", "dbsplitcode",
    "flag", "isaccmcat", "accmcatid",
}


def query(params: Dict[str, Any], page: int = 1, page_size: int = 50) -> Dict[str, Any]:
    """分页查询存货地资料（按 placeid 去重）。"""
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
        dedup_key=c.DEDUP_KEY_BY_ENTITY.get(ENTITY),
    )


def get_row(pk_field: str, pk_value: Any) -> Optional[Dict[str, Any]]:
    """按主键字段取单条存货地记录。"""
    return c.run_single_row(ENTITY, pk_field, pk_value)


c.register_entity(ENTITY, __name__, query, get_row)
