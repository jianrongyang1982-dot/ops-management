# -*- coding: utf-8 -*-
"""
类别资料查询（mdmbasedb.category）
=================================
特点：
  - 表内存在仅自增 id 不同的重复业务记录，按 categoryid 去重
  - 类别树：支持点击节点显示该节点及其所有子孙类别（TREE_NODE_FILTER）
  - 类别树接口：按真实字段识别编码/名称/上级编码，可选返回含子孙的商品 SKU 数
"""
from typing import Any, Dict, List, Optional, Tuple
import time

from app.core import database as db
from app.services.master_data import common as c

ENTITY = "category"

_LABELS: Dict[str, str] = {
    "categoryid": "类别编码", "categoryname": "类别名称", "categoryename": "类别英文名",
    "headcatid": "上级类别编码", "headcatidlist": "上级类别链", "catetorydepart": "类别部门",
    "categorystatus": "类别状态", "addrate": "加价率", "taxrate": "税率",
    "demanddays": "需求天数", "minstockdays": "最小库存天数", "maxstockdays": "最大库存天数",
    "salequota": "销售配额", "dmsvalue": "DMS值", "standardpinnumber": "标准品数",
    "ctrydays": "周转天数", "ctrycode": "国家代码", "evaluatingdays": "评估天数",
    "plangross": "计划毛利率", "accflag": "核算标志", "categoryrole": "类别角色",
    "categoryroletagref": "类别角色标签", "ismaterial": "是否物料",
}
c.register_labels(_LABELS)

# 隐藏字段：类别英文名（表内为空；中文名存于 note，英文名存于 categoryname）
#           类别部门/数据拆分码/国家代码/核算标志/类别角色/类别角色标签/机构层级/是否末级
#           加价率/税率/需求天数/库存天数/销售配额/DMS值/标准品数/周转天数/评估天数/计划毛利率
c.HIDE_FIELDS_BY_ENTITY[ENTITY] = {
    "id", "entid", "dbsplitcode",
    "categoryename",
    "catetorydepart", "ctrycode", "accflag",
    "categoryrole", "categoryroletagref", "deptlevelid", "lastflag",
    "addrate", "taxrate", "demanddays", "minstockdays", "maxstockdays",
    "salequota", "dmsvalue", "standardpinnumber",
    "ctrydays", "evaluatingdays", "plangross",
}

# 树节点过滤：点某节点时显示该节点及其所有子孙节点
c.TREE_NODE_FILTER[ENTITY] = ("categoryid", "headcatidlist")


def query(params: Dict[str, Any], page: int = 1, page_size: int = 50) -> Dict[str, Any]:
    """分页查询类别资料（按 categoryid 去重）。"""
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
    """按主键字段取单条类别记录。"""
    return c.run_single_row(ENTITY, pk_field, pk_value)


# ---------------------------------------------------------------------------
# 类别映射缓存（5 分钟），避免每次查询都全量加载
# 商品模块的类别层级名称也复用此缓存
# ---------------------------------------------------------------------------
_CAT_CACHE: Dict[str, Any] = {"ts": 0.0, "map": {}}


def category_map() -> Dict[str, Tuple[str, str]]:
    """categoryid -> (categoryname, headcatid)，按业务键去重，缓存 5 分钟。"""
    now = time.time()
    if _CAT_CACHE["map"] and now - _CAT_CACHE["ts"] < 300:
        return _CAT_CACHE["map"]
    rows = db.fetch_all(
        "SELECT categoryid, categoryname, headcatid FROM mdmbasedb.category "
        "WHERE dbsplitcode = %s AND `id` IN "
        "(SELECT MIN(`id`) FROM mdmbasedb.category WHERE dbsplitcode = %s GROUP BY categoryid)",
        (c.DB_SPLIT_CODE, c.DB_SPLIT_CODE),
    )
    m = {
        str(r["categoryid"]): (str(r["categoryname"] or ""), str(r["headcatid"] or ""))
        for r in rows
    }
    _CAT_CACHE["ts"] = now
    _CAT_CACHE["map"] = m
    return m


# ---------------------------------------------------------------------------
# 类别树
# ---------------------------------------------------------------------------
# 类别商品数缓存（5 分钟）
_GOODS_COUNT_CACHE: Dict[str, Any] = {"ts": 0.0, "map": {}}


def _category_goods_counts() -> Dict[str, int]:
    """
    每个类别（含所有子孙类别）下的商品 SKU 数。
    商品只挂末级类别（catid=L5），因此先把末级数量向上累加到全部祖先。
    """
    now = time.time()
    if _GOODS_COUNT_CACHE["map"] and now - _GOODS_COUNT_CACHE["ts"] < 300:
        return _GOODS_COUNT_CACHE["map"]

    rows = db.fetch_all(
        "SELECT catid, COUNT(*) AS n FROM mdmgoodsdb.goods "
        "WHERE dbsplitcode = %s AND catid IS NOT NULL AND catid <> '' GROUP BY catid",
        (c.DB_SPLIT_CODE,),
    )
    catmap = category_map()
    out: Dict[str, int] = {}
    for r in rows:
        cid = str(r["catid"])
        n = int(r["n"] or 0)
        out[cid] = out.get(cid, 0) + n
        cur = catmap.get(cid, ("", ""))[1]
        guard = 0
        while cur and cur in catmap and guard < 20:
            out[cur] = out.get(cur, 0) + n
            cur = catmap[cur][1]
            guard += 1

    _GOODS_COUNT_CACHE["ts"] = now
    _GOODS_COUNT_CACHE["map"] = out
    return out


def category_tree(with_goods_count: bool = False) -> List[Dict[str, Any]]:
    """
    类别树：按真实字段识别编码/名称/上级编码。
    with_goods_count=True 时，每个节点额外返回 count（含子孙类别的商品 SKU 数）。
    """
    cols = c._raw_columns(ENTITY)
    table = c.TABLES[ENTITY]
    id_f = c._find_field(cols, ("categoryid", "id", "code")) or cols[0]["field"]
    name_f = c._find_field(cols, ("categoryname", "name", "desc")) or (cols[1]["field"] if len(cols) > 1 else id_f)
    parent_f = c._find_field(cols, ("headcatid", "parent", "parentid", "upper", "father", "superior"))
    field_names = {x["field"] for x in cols}
    where = " WHERE `dbsplitcode` = %s" if "dbsplitcode" in field_names else ""
    args: Tuple[Any, ...] = (c.DB_SPLIT_CODE,) if where else ()
    dedup = c.DEDUP_KEY_BY_ENTITY.get(ENTITY)
    if where and dedup:
        # 按业务键去重，避免树上出现重复节点
        sql = (
            f"SELECT `{id_f}` AS cid, `{name_f}` AS cname"
            + (f", `{parent_f}` AS cparent" if parent_f else "")
            + f" FROM {table}{where} AND `id` IN "
            f"(SELECT MIN(`id`) FROM {table}{where} GROUP BY `{dedup}`) "
            f"ORDER BY `{id_f}`"
        )
        rows = db.fetch_all(sql, args + args)
    else:
        cols_sql = f"`{id_f}` AS cid, `{name_f}` AS cname" + (
            f", `{parent_f}` AS cparent" if parent_f else "")
        rows = db.fetch_all(f"SELECT {cols_sql} FROM {table}{where} ORDER BY `{id_f}`", args)

    counts = _category_goods_counts() if with_goods_count else {}
    items: List[Dict[str, Any]] = []
    for r in rows:
        cid = str(r.get("cid") or "")
        item: Dict[str, Any] = {
            "id": cid,
            "name": str(r.get("cname") or cid),
            "parent_id": str(r.get("cparent") or ""),
        }
        if with_goods_count:
            item["count"] = counts.get(cid, 0)
        items.append(item)
    return items


c.register_entity(ENTITY, __name__, query, get_row)
