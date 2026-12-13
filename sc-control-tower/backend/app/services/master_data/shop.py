# -*- coding: utf-8 -*-
"""
门店资料查询（mdmbasedb.shop）
=============================
特点：
  - 数据分两块（互斥）：scope=shop 门店（排除配送中心）/ scope=dc 配送中心
    机构业态 shoptype：11=Store、22=Distribution warehouse、0=Headquarters
  - 门店树：国家 → 城市 → 品牌（配送中心块只到国家）
  - 门店字典：把门店等级/店型/品牌/业态/状态/商圈/国家/城市的编码转成名称
"""
from typing import Any, Dict, List, Tuple

from app.core import database as db
from app.services.master_data import common as c

ENTITY = "shop"

_LABELS: Dict[str, str] = {
    "shopid": "机构编码", "shopname": "机构全称", "shoplname": "机构英文名",
    "headshopid": "上级机构", "headshopidlist": "上级机构链", "deptlevelid": "机构层级",
    "lastflag": "是否末级", "shopstatus": "状态", "shoptype": "机构业态",
    "dctypeid": "配送中心", "shopform": "门店形式", "sizeclass": "面积等级",
    "shopclass": "门店等级", "shoplevel": "门店店型", "commercecircle": "商圈",
    "league": "加盟类型", "brand": "品牌", "pricegroup": "店群",
    "dcshopid": "配送中心编码", "fdcshopid": "前置仓编码", "workingfloor": "工作楼层",
    "openingtime": "开业时间", "closetime": "闭店时间", "businesshours": "营业时间",
    "isdelivery": "是否配送", "tobaccocounter": "烟柜数", "floorcount": "楼层数",
    "syjcnt": "收银机数", "workforce": "员工数", "acreage": "面积",
    "showsize": "陈列面积", "manager": "店长", "telephone": "电话", "email": "邮箱",
    "zipcode": "阿拉伯文地址", "deliveryaddress": "英文收货地址", "deliveryphone": "送货电话",
    "note": "备注", "fax": "城市编码", "entname": "公司名称",
    "country": "国家", "city": "阿拉伯文机构名称", "listedflag": "上市标志",
    "saletaxrate": "销售税率", "isagent": "是否代理", "acccurrency": "结算币种",
    "currencyprecision": "币种精度",
}
c.register_labels(_LABELS)

# 隐藏字段：上级机构/上级机构链/机构层级/是否末级/配送中心/配送中心编码/前置仓编码/
#           数据拆分码/上市标志/是否代理 均不展示
c.HIDE_FIELDS_BY_ENTITY[ENTITY] = {
    "id", "entid", "dbsplitcode",
    "headshopid", "headshopidlist", "deptlevelid", "lastflag", "dctypeid",
    "dcshopid", "fdcshopid", "listedflag", "isagent",
}

# 门店开业时间只显示日期（不带时分秒）
c.DATE_ONLY_FIELDS_BY_ENTITY[ENTITY] = {"openingtime"}

# 门店数据分块（互斥）：shop=门店（排除配送中心），dc=配送中心
SHOP_SCOPE_WHERE: Dict[str, str] = {
    "shop": "IFNULL(`shoptype`, '') <> '22'",
    "dc": "IFNULL(`shoptype`, '') = '22'",
}

# ---------------------------------------------------------------------------
# 公司名称（payshop）→ shop.entname 别名映射
# ---------------------------------------------------------------------------
# 说明：shop 表没有 payshop 外键，entname 存的是公司名称文本，历史数据存在
#       拼写 / 大小写 / 标点 / 别名差异，无法与 mdmbasedb.payshop.payshopname
#       严格相等匹配。故以 payshopid 为键维护其对应的 shop.entname 取值集合，
#       前端下拉选项来自 payshop，后端按该映射展开为 entname IN (...) 过滤。
#       新增公司或发现别名时，在对应 payshopid 下补充 entname 取值即可。
COMPANY_ENTNAME_MAP: Dict[str, List[str]] = {
    # MUMUSO GENERAL TRADING. L.L.C
    "001": [
        "MUMUSO GENERAL TRADING. L.L.C",
        "MUMUSO GENERAL TRADING LLC",
        "MUMUSO GENERAL TRADING. LLC",
    ],
    # TRIANGLE SIGN GIFT TRADING L.L.C
    "002": ["TRIANGLE SIGN GIFT TRADING L.L.C"],
    # BLACK FORTUNE INVESTMENTS L.L.C
    "003": [
        "BLACK FORTUNE INVESTMENTS L.L.C",
        "BLACK FORTUNE INVESTMENT LLC",
        "BLACK FORTUNE INVESTMENTS LL.C",
        "Black fortune LLC",
        "Black Fortune LLC",
    ],
    # OM_BLACK FORTUNE INVESTMENTS L.L.C（暂无门店）
    "004": [],
    # BHR_BLACK FORTUNE W.L.L
    "005": ["BLACK FORTUNE W.L.L", "BHR_BLACK FORTUNE W.L.L"],
    # ALSADAF TRADING COMPANY
    "006": [
        "AL-SADAF TRADING COMPANY",
        "AL SADAF TRADING LLC",
        "ALSADAF TRADING COMPANY",
    ],
    # SEIRA MIDDLE EAST TRADING L.L.C（暂无门店）
    "007": [],
    # THAMEEN INVESTMENT ONE PERSON  COMPANY L.L.C
    "098": ["THAMEEN INVESTMENT ONE PERSON  COMPANY L.L.C"],
    # DUMARQUES (L.L.C)
    "099": ["DUMARQUES\u00a0(L.L.C)", "DUMARQUES (L.L.C)"],
}


def company_entnames(payshopid: Any) -> List[str]:
    """payshopid -> 该公司的 shop.entname 取值集合；未命中返回空列表。"""
    key = str(payshopid or "").strip()
    if not key:
        return []
    return list(COMPANY_ENTNAME_MAP.get(key, []))



def _node_where(node_key: str, field_names: set) -> Tuple[List[str], List[Any]]:
    """
    解析门店树节点 key，生成过滤条件（参数化）。
    key 格式：
      c:<country>                              仅国家
      c:<country>|f:<cityCode>                 国家 + 城市
      c:<country>|f:<cityCode>|b:<brandId>     国家 + 城市 + 品牌
      c:<country>|f:__none__                   国家 + 未归入城市字典的门店
    """
    clauses: List[str] = []
    args: List[Any] = []
    if not node_key:
        return clauses, args
    for part in str(node_key).split("|"):
        if ":" not in part:
            continue
        kind, val = part.split(":", 1)
        if kind == "c" and "country" in field_names:
            clauses.append("`country` = %s")
            args.append(val)
        elif kind == "f" and "fax" in field_names:
            if val == "__none__":
                clauses.append(
                    "(`fax` IS NULL OR `fax` = '' OR `fax` NOT IN ("
                    "SELECT fieldvalue FROM glsdb.lookupitem "
                    "WHERE lookupid='CITY' AND locale='en-US'))"
                )
            else:
                clauses.append("`fax` = %s")
                args.append(val)
        elif kind == "b" and "brand" in field_names:
            if val == "__none__":
                clauses.append(
                    "(`brand` IS NULL OR `brand` = '' OR `brand` NOT IN ("
                    "SELECT shopbrandid FROM mdmbasedb.shopBrand WHERE dbsplitcode = '1'))"
                )
            else:
                clauses.append("`brand` = %s")
                args.append(val)
    return clauses, args


def _where_hook(params: Dict[str, Any], field_names: set) -> Tuple[List[str], List[Any]]:
    """门店专属 WHERE：数据分块 + 门店树节点。"""
    clauses: List[str] = []
    args: List[Any] = []

    scope = str(params.get("scope") or "shop").strip().lower()
    cond = SHOP_SCOPE_WHERE.get(scope)
    if cond:
        clauses.append(cond)

    nk = str(params.get("node_key") or "").strip()
    if nk:
        nc, na = _node_where(nk, field_names)
        clauses.extend(nc)
        args.extend(na)

    # 公司名称过滤：前端选 payshopid，展开为 shop.entname 别名集合
    company = str(params.get("company") or "").strip()
    if company and "entname" in field_names:
        names = company_entnames(company)
        if names:
            clauses.append("`entname` IN (%s)" % ", ".join(["%s"] * len(names)))
            args.extend(names)
        else:
            # 未命中映射（该公司暂无门店或未登记别名）：返回空集
            clauses.append("1 = 0")
    return clauses, args


c.register_where_hook(ENTITY, _where_hook)


def query(params: Dict[str, Any], page: int = 1, page_size: int = 50) -> Dict[str, Any]:
    """分页查询门店资料。scope=shop 门店块 / scope=dc 配送中心块。"""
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


def get_row(pk_field: str, pk_value: Any):
    """按主键字段取单条门店记录。"""
    return c.run_single_row(ENTITY, pk_field, pk_value)


# ---------------------------------------------------------------------------
# 门店字典：编码 -> 名称
# ---------------------------------------------------------------------------
def shop_lookups() -> Dict[str, Dict[str, str]]:
    """
    门店编码字段 -> {code: name} 映射，供前端把编码显示为名称。
    覆盖：
      shopclass       门店等级   mdmbasedb.shopclass   (shopclassid/shopclassname)
      shoplevel       门店店型   mdmbasedb.shoplevel   (shoplevelid/shoplevelname)
      league          加盟类型   mdmbasedb.shopleague  (shopleagueid/shopleaguename)
      sizeclass       面积等级   mdmbasedb.shopscale   (shopscaleid/shopscalename)
      shopform        门店形式   mdmbasedb.retailform  (rfid/rfname)
      brand           门店品牌   mdmbasedb.shopbrand
      commercecircle  商圈       mdmbasedb.tradearea
      shoptype        机构业态   glsdb.lookupitem SHOPTYPE
      shopstatus      机构状态   glsdb.lookupitem SHOPSTATUS
      country         国家       mdmbasedb.orignArea（一级）
      fax             城市       glsdb.lookupitem CITY
      company         公司名称   mdmbasedb.payshop     (payshopid/payshopname)
      pricegroup      店群       mdmbasedb.shopgrp     (shopgrpid/shopgrpname)
    """
    out: Dict[str, Dict[str, str]] = {}

    def put(field: str, code: Any, name: Any) -> None:
        if code is None:
            return
        val = str(code).strip()
        if not val:
            return
        n = str(name).strip() if name is not None else ""
        out.setdefault(field, {})[val] = n or val

    # 主数据字典表（表名一律小写，兼容 Linux 大小写敏感）
    table_defs = (
        ("shopclass", "mdmbasedb.shopclass", "shopclassid", "shopclassname"),
        ("shoplevel", "mdmbasedb.shoplevel", "shoplevelid", "shoplevelname"),
        ("league", "mdmbasedb.shopleague", "shopleagueid", "shopleaguename"),
        ("sizeclass", "mdmbasedb.shopscale", "shopscaleid", "shopscalename"),
        ("shopform", "mdmbasedb.retailform", "rfid", "rfname"),
        ("brand", "mdmbasedb.shopbrand", "shopbrandid", "shopbrandname"),
        ("commercecircle", "mdmbasedb.tradearea", "tradeareaid", "tradeareaname"),
    )
    for field, table, id_col, name_col in table_defs:
        try:
            rows = db.fetch_all(
                f"SELECT `{id_col}` AS c, `{name_col}` AS n FROM {table} WHERE dbsplitcode = %s",
                (c.DB_SPLIT_CODE,),
            )
            for r in rows:
                put(field, r.get("c"), r.get("n"))
        except Exception:
            continue

    # lookupitem 字典
    lookup_defs = (
        ("shoptype", "SHOPTYPE"),
        ("shopstatus", "SHOPSTATUS"),
        ("fax", "CITY"),
    )
    for field, lookup_id in lookup_defs:
        try:
            rows = db.fetch_all(
                "SELECT fieldvalue AS c, lookup AS n FROM glsdb.lookupitem "
                "WHERE lookupid = %s AND locale = 'en-US' AND dbsplitcode = %s",
                (lookup_id, c.DB_SPLIT_CODE),
            )
            for r in rows:
                put(field, r.get("c"), r.get("n"))
        except Exception:
            continue

    # 国家：orignArea 一级
    try:
        rows = db.fetch_all(
            "SELECT orignareaid AS c, orignareaname AS n FROM mdmbasedb.orignArea "
            "WHERE headorignareaid = -1 AND dbsplitcode = %s",
            (c.DB_SPLIT_CODE,),
        )
        for r in rows:
            put("country", r.get("c"), r.get("n"))
    except Exception:
        pass

    # 公司名称：mdmbasedb.payshop -> {payshopid: payshopname}
    try:
        rows = db.fetch_all(
            "SELECT payshopid AS c, payshopname AS n FROM mdmbasedb.payshop "
            "WHERE dbsplitcode = %s ORDER BY payshopid",
            (c.DB_SPLIT_CODE,),
        )
        for r in rows:
            put("company", r.get("c"), r.get("n"))
    except Exception:
        pass

    # 店群：mdmbasedb.shopgrp -> {shopgrpid: shopgrpname}
    # 注意：店铺引用的部分店群 dbsplitcode 为空，故此处不加拆分码过滤，
    #       保证 255 家门店的 pricegroup 均能显示名称。
    try:
        rows = db.fetch_all(
            "SELECT shopgrpid AS c, shopgrpname AS n FROM mdmbasedb.shopgrp"
        )
        for r in rows:
            put("pricegroup", r.get("c"), r.get("n"))
    except Exception:
        pass

    return out


# ---------------------------------------------------------------------------
# 门店树
# ---------------------------------------------------------------------------
def shop_tree(scope: str = "shop") -> List[Dict[str, Any]]:
    """
    门店树（数据分两块）：
      scope='shop'（门店块）：国家 → 城市 → 品牌  三级
      scope='dc'（配送中心块）：仅国家 一级（不展示品牌层级）

    关联关系：
      shop.country = mdmbasedb.orignArea.orignareaid（一级国家 headorignareaid=-1）
      shop.fax     = glsdb.lookupitem.fieldvalue（lookupid='CITY' locale='en-US'）
      shop.brand   = mdmbasedb.shopBrand.shopbrandid

    只返回有数据的分支；编码不在字典内的归入“未分类”节点。
    """
    scope = (scope or "shop").strip().lower()
    if scope not in SHOP_SCOPE_WHERE:
        scope = "shop"
    is_dc = scope == "dc"
    scope_cond = SHOP_SCOPE_WHERE[scope]

    table = c.TABLES[ENTITY]

    countries = db.fetch_all(
        "SELECT orignareaid, orignareaname FROM mdmbasedb.orignArea "
        "WHERE headorignareaid = -1 AND dbsplitcode = %s ORDER BY orignareaid",
        (c.DB_SPLIT_CODE,),
    )
    city_label = {
        str(r["c"]): str(r["n"] or r["c"])
        for r in db.fetch_all(
            "SELECT fieldvalue AS c, lookup AS n FROM glsdb.lookupitem "
            "WHERE lookupid = 'CITY' AND locale = 'en-US'"
        )
    }
    brand_label = {
        str(r["c"]): str(r["n"] or r["c"])
        for r in db.fetch_all(
            "SELECT shopbrandid AS c, shopbrandname AS n FROM mdmbasedb.shopBrand "
            "WHERE dbsplitcode = %s",
            (c.DB_SPLIT_CODE,),
        )
    }

    base_where = (
        f"dbsplitcode = %s AND ({scope_cond}) "
        f"AND country IS NOT NULL AND country <> ''"
    )

    # 国家 -> 数量
    country_counts = {
        str(r["country"]): int(r["n"] or 0)
        for r in db.fetch_all(
            f"SELECT country, COUNT(*) AS n FROM {table} WHERE {base_where} GROUP BY country",
            (c.DB_SPLIT_CODE,),
        )
    }

    # 配送中心块：只到国家层级
    if is_dc:
        out: List[Dict[str, Any]] = []
        for row in countries:
            cid = str(row["orignareaid"])
            total = country_counts.get(cid, 0)
            if total <= 0:
                continue
            out.append({
                "key": f"c:{cid}",
                "value": cid,
                "label": str(row["orignareaname"] or cid),
                "count": total,
                "children": [],
            })
        return out

    # 门店块：国家 -> 城市 -> 品牌
    brand_rows = db.fetch_all(
        f"SELECT country, fax, brand, COUNT(*) AS n FROM {table} "
        f"WHERE {base_where} GROUP BY country, fax, brand",
        (c.DB_SPLIT_CODE,),
    )
    # 结构: country -> fax -> {brand: n}
    tree: Dict[str, Dict[str, Dict[str, int]]] = {}
    for r in brand_rows:
        cc = str(r["country"])
        f = str(r["fax"]) if r.get("fax") else ""
        b = str(r["brand"]) if r.get("brand") else ""
        tree.setdefault(cc, {}).setdefault(f, {})[b] = int(r["n"] or 0)

    out = []
    for row in countries:
        cid = str(row["orignareaid"])
        total = country_counts.get(cid, 0)
        if total <= 0:
            continue
        city_nodes: List[Dict[str, Any]] = []
        unmapped_city = 0
        for fval, brands in sorted(
            tree.get(cid, {}).items(), key=lambda kv: -sum(kv[1].values())
        ):
            if not fval or fval not in city_label:
                unmapped_city += sum(brands.values())
                continue
            city_key = f"c:{cid}|f:{fval}"
            brand_nodes: List[Dict[str, Any]] = []
            unmapped_brand = 0
            for bval, n in sorted(brands.items(), key=lambda kv: -kv[1]):
                if bval and bval in brand_label:
                    brand_nodes.append({
                        "key": f"{city_key}|b:{bval}",
                        "value": bval,
                        "label": brand_label[bval],
                        "count": n,
                    })
                else:
                    unmapped_brand += n
            if unmapped_brand:
                brand_nodes.append({
                    "key": f"{city_key}|b:__none__",
                    "value": "__none__",
                    "label": "未分类",
                    "count": unmapped_brand,
                })
            city_nodes.append({
                "key": city_key,
                "value": fval,
                "label": city_label[fval],
                "count": sum(brands.values()),
                "children": brand_nodes,
            })
        if unmapped_city:
            city_nodes.append({
                "key": f"c:{cid}|f:__none__",
                "value": "__none__",
                "label": "未分类",
                "count": unmapped_city,
                "children": [],
            })
        out.append({
            "key": f"c:{cid}",
            "value": cid,
            "label": str(row["orignareaname"] or cid),
            "count": total,
            "children": city_nodes,
        })
    return out


c.register_entity(ENTITY, __name__, query, get_row)
