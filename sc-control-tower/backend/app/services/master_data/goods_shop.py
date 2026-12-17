# -*- coding: utf-8 -*-
"""
供货关系（原「商品资料查询」）—— 商品 × 供应商 × 国家 × 区域 × 机构业态 × 门店
====================================================================================
只读。数据来源：
  mdmgoodsdb.goodsshop  g   商品-门店-供应商 明细（dbsplitcode='1'，约 750 万行）
  mdmgoodsdb.goods      gd  商品名称/条码（真实商品编码=gdid；gdcode 几乎全为 '0' 无意义）
  mdmbasedb.vender      v   供应商编码/名称（entid='1'，venderid 唯一）
  mdmbasedb.shop        s   门店（shopgrpid = shop.shopid）
  mdmbasedb.orignarea   oc  国家（s.country -> orignareaname）
  glsdb.lookupitem      city 区域（s.fax -> CITY lookup，如 CITY01=DUBAI）
  glsdb.lookupitem      st  机构业态（s.shoptype -> SHOPTYPE：0=总部 11=门店 22=配送仓）
  glsdb.kgst_list       kl  经营状态（goodsstatus -> cname）

过滤：商品编码(gdid) / 条码(gdbarcode) / 供应商编码(vendercode) / 国家(country) /
      机构业态(shoptype) / 类别树节点(cat_node)。
分页：按「商品 × 供应商」组合分页；每个组合内再按 国家 → 区域 → 机构业态 → 门店 组织。
标记：同一 (商品,供应商,国家,区域,机构业态) 下不同门店经营状态不一致时，
      format.status_diff=True，前端据此高亮，提示采购核对修改。
"""
from typing import Any, Dict, List, Optional, Tuple

from app.core import database as db

GOODS_SHOP = "mdmgoodsdb.goodsshop"
GOODS = "mdmgoodsdb.goods"
VENDER = "mdmbasedb.vender"
SHOP = "mdmbasedb.shop"

_FROM = f"""
  FROM {GOODS_SHOP} g
  INNER JOIN {GOODS} gd ON gd.gdid = g.gdid AND gd.dbsplitcode = '1'
  LEFT  JOIN {VENDER} v ON v.venderid = g.venderid AND v.entid = '1'
  INNER JOIN {SHOP} s ON s.shopid = g.shopgrpid AND s.dbsplitcode = '1'
  LEFT  JOIN (SELECT orignareaid, MAX(orignareaname) orignareaname
              FROM mdmbasedb.orignarea WHERE dbsplitcode = '1' GROUP BY orignareaid) oc
         ON oc.orignareaid = s.country
  LEFT  JOIN (SELECT fieldvalue, MAX(lookup) lookup
              FROM glsdb.lookupitem WHERE lookupid = 'CITY' AND locale = 'en-US'
              GROUP BY fieldvalue) city
         ON city.fieldvalue = s.fax
  LEFT  JOIN (SELECT fieldvalue, MAX(lookup) lookup
              FROM glsdb.lookupitem WHERE lookupid = 'SHOPTYPE' AND locale = 'en-US'
              GROUP BY fieldvalue) st
         ON st.fieldvalue = s.shoptype
  LEFT  JOIN (SELECT cid, MAX(cname) cname
              FROM glsdb.kgst_list WHERE entid = 1 GROUP BY cid) kl
         ON kl.cid = g.goodsstatus
"""


def _build_where(params: Dict[str, Any]) -> Tuple[str, List[Any]]:
    """构造 WHERE 子句与参数。基础条件 dbsplitcode='1'。"""
    clauses: List[str] = ["g.dbsplitcode = '1'"]
    args: List[Any] = []

    # 商品编码：本系统真实编码为 gdid（gdcode 列几乎全为 '0'，无业务意义）
    gdcode = str(params.get("gdcode") or "").strip()
    if gdcode:
        clauses.append("g.gdid LIKE %s")
        args.append(f"%{gdcode}%")

    barcode = str(params.get("barcode") or "").strip()
    if barcode:
        clauses.append("gd.gdbarcode LIKE %s")
        args.append(f"%{barcode}%")

    vendercode = str(params.get("vendercode") or "").strip()
    if vendercode:
        clauses.append("v.vendercode LIKE %s")
        args.append(f"%{vendercode}%")

    # 国家（精确，值为 s.country 编码）
    country = str(params.get("country") or "").strip()
    if country:
        clauses.append("s.country = %s")
        args.append(country)

    # 机构业态（精确，值为 s.shoptype 编码：0/10/11/22）
    shoptype = str(params.get("shoptype") or "").strip()
    if shoptype:
        clauses.append("s.shoptype = %s")
        args.append(shoptype)

    cat_node = str(params.get("cat_node") or "").strip()
    if cat_node:
        clauses.append(
            "gd.catid IN (SELECT categoryid FROM mdmbasedb.category "
            "WHERE dbsplitcode = '1' "
            "AND (categoryid = %s OR FIND_IN_SET(%s, headcatidlist) > 0))"
        )
        args.extend([cat_node, cat_node])

    return " AND ".join(clauses), args


def query_goods_shop(params: Dict[str, Any], page: int = 1, page_size: int = 10) -> Dict[str, Any]:
    """分页查询（按 商品×供应商 组合分页），返回嵌套结构供前端合并单元格。"""
    page = max(1, int(page or 1))
    page_size = min(100, max(1, int(page_size or 10)))
    where, args = _build_where(params)

    # 1) 组合总数
    total_row = db.fetch_one(
        f"SELECT COUNT(*) AS n FROM ("
        f"  SELECT g.gdid, g.venderid {_FROM} WHERE {where} "
        f"  GROUP BY g.gdid, g.venderid"
        f") t",
        tuple(args),
    )
    total = int(total_row["n"]) if total_row else 0

    # 2) 当前页的组合键
    combos: List[Dict[str, Any]] = db.fetch_all(
        f"SELECT g.gdid, g.venderid {_FROM} WHERE {where} "
        f"GROUP BY g.gdid, g.venderid "
        f"ORDER BY MIN(g.gdid), g.gdid, g.venderid "
        f"LIMIT %s OFFSET %s",
        tuple(args) + (page_size, (page - 1) * page_size),
    )
    if not combos:
        return {"items": [], "total": total, "page": page, "page_size": page_size}

    # 3) 取这些组合的明细行
    combo_clauses = " OR ".join(["(g.gdid = %s AND g.venderid = %s)"] * len(combos))
    combo_args: List[Any] = []
    for cb in combos:
        combo_args.extend([cb["gdid"], cb["venderid"]])

    detail_sql = (
        "SELECT g.gdid, g.venderid, gd.gdname, gd.gdbarcode, "
        "       v.vendercode, v.vendername, g.defaultflag, "
        "       s.country, COALESCE(oc.orignareaname, s.country) AS country_name, "
        "       s.fax AS region_code, COALESCE(city.lookup, s.fax) AS region_name, "
        "       s.shoptype AS shoptype_code, COALESCE(st.lookup, CAST(s.shoptype AS CHAR)) AS shoptype_name, "
        "       s.shopid, s.shopname, g.goodsstatus, "
        "       COALESCE(kl.cname, CAST(g.goodsstatus AS CHAR)) AS status_name "
        # 明细同样应用完整过滤：国家/机构业态是按门店行属性过滤，必须在明细层生效，
        # 否则会把该组合下其他国家/业态的门店也带出来。
        f"{_FROM} WHERE {where} AND ({combo_clauses}) "
        "ORDER BY g.gdid, g.venderid, s.country, s.fax, s.shoptype, s.shopid"
    )
    rows = db.fetch_all(detail_sql, tuple(args) + tuple(combo_args))

    # 4) 组装嵌套结构：商品×供应商 -> 国家 -> 区域 -> 机构业态 -> 门店
    groups: "Dict[Tuple[str, str], Dict[str, Any]]" = {}
    order: List[Tuple[str, str]] = [(cb["gdid"], cb["venderid"]) for cb in combos]
    for r in rows:
        key = (str(r["gdid"]), str(r["venderid"]))
        g = groups.get(key)
        if g is None:
            g = {
                "gdid": str(r["gdid"]),
                "venderid": str(r["venderid"]),
                "gdcode": str(r.get("gdid") or ""),  # 商品编码（真实编码=gdid）
                "gdname": r.get("gdname") or "",
                "gdbarcode": r.get("gdbarcode") or "",
                "vendercode": r.get("vendercode") or "",
                "vendername": r.get("vendername") or "",
                "_def1": 0, "_def0": 0,
                "store_count": 0,
                "has_status_diff": False,
                "countries": [],
                "_cmap": {},
            }
            groups[key] = g
        # defaultflag 统计
        if int(r.get("defaultflag") or 0) == 1:
            g["_def1"] += 1
        else:
            g["_def0"] += 1

        country = str(r.get("country") or "")
        cname = r.get("country_name") or country
        cm = g["_cmap"]
        if country not in cm:
            cnode = {"country": country, "country_name": cname, "store_count": 0,
                     "regions": [], "_rmap": {}}
            cm[country] = cnode
            g["countries"].append(cnode)
        cnode = cm[country]

        region_code = str(r.get("region_code") or "")
        rname = r.get("region_name") or region_code
        rm = cnode["_rmap"]
        if region_code not in rm:
            rnode = {"region_code": region_code, "region_name": rname, "store_count": 0,
                     "formats": [], "_fmap": {}}
            rm[region_code] = rnode
            cnode["regions"].append(rnode)
        rnode = rm[region_code]

        stcode = str(r.get("shoptype_code") if r.get("shoptype_code") is not None else "")
        stname = r.get("shoptype_name") or stcode
        fm = rnode["_fmap"]
        if stcode not in fm:
            fnode = {"shoptype": stcode, "shoptype_name": stname,
                     "status_diff": False, "store_count": 0, "stores": [],
                     "_statuses": set(), "_shopmap": {}}
            fm[stcode] = fnode
            rnode["formats"].append(fnode)
        fnode = fm[stcode]

        status = r.get("goodsstatus")
        fnode["_statuses"].add(int(status) if status is not None else -1)
        # 按门店去重聚合：同一门店可能出现多行（orgid/币种等维度），合并为一行
        shopid = str(r.get("shopid") or "")
        status_key = int(status) if status is not None else -1
        sm = fnode["_shopmap"]
        shop = sm.get(shopid)
        if shop is None:
            shop = {"shopid": shopid, "shopname": r.get("shopname") or "", "_statuses": {}}
            sm[shopid] = shop
        shop["_statuses"][status_key] = r.get("status_name") or ""

    items: List[Dict[str, Any]] = []
    for key in order:
        g = groups.get(key)
        if not g:
            continue
        # defaultflag 文本
        if g["_def1"] and g["_def0"]:
            g["default_text"] = "部分"
        elif g["_def1"]:
            g["default_text"] = "是"
        else:
            g["default_text"] = "否"

        has_diff = False
        total_stores = 0
        for cnode in g["countries"]:
            country_stores = 0
            for rnode in cnode["regions"]:
                region_stores = 0
                for fnode in rnode["formats"]:
                    fnode["status_diff"] = len(fnode["_statuses"]) > 1
                    if fnode["status_diff"]:
                        has_diff = True
                    stores: List[Dict[str, Any]] = []
                    for sp in fnode["_shopmap"].values():
                        st_map = sp["_statuses"]
                        names = [n for n in dict.fromkeys(st_map.values()) if n]
                        only = list(st_map.keys())[0] if len(st_map) == 1 else None
                        stores.append({
                            "shopid": sp["shopid"],
                            "shopname": sp["shopname"],
                            "goodsstatus": only,
                            "status_name": " / ".join(names),
                            "status_conflict": len(st_map) > 1,
                        })
                    fnode["stores"] = stores
                    fnode["store_count"] = len(stores)
                    region_stores += len(stores)
                    fnode.pop("_shopmap", None)
                    fnode.pop("_statuses", None)
                rnode["store_count"] = region_stores
                country_stores += region_stores
                rnode.pop("_fmap", None)
            cnode["store_count"] = country_stores
            total_stores += country_stores
            cnode.pop("_rmap", None)
        g["store_count"] = total_stores
        g["has_status_diff"] = has_diff
        for k in ("_def1", "_def0", "_cmap"):
            g.pop(k, None)
        items.append(g)

    return {"items": items, "total": total, "page": page, "page_size": page_size}


def goods_shop_lookups() -> Dict[str, List[Dict[str, Any]]]:
    """供货关系下拉字典：国家列表 + 机构业态列表。"""
    countries = db.fetch_all(
        "SELECT t.value AS value, t.label AS label FROM ("
        "  SELECT s.country AS value, COALESCE(o.orignareaname, s.country) AS label "
        "  FROM mdmbasedb.shop s "
        "  LEFT JOIN (SELECT orignareaid, MAX(orignareaname) orignareaname "
        "             FROM mdmbasedb.orignarea WHERE dbsplitcode='1' GROUP BY orignareaid) o "
        "         ON o.orignareaid = s.country "
        "  WHERE s.dbsplitcode='1' AND IFNULL(s.country,'')<>'' "
        "  GROUP BY s.country, label"
        ") t ORDER BY t.label"
    )
    shoptypes = db.fetch_all(
        "SELECT fieldvalue AS value, MAX(lookup) AS label FROM glsdb.lookupitem "
        "WHERE lookupid='SHOPTYPE' AND locale='en-US' GROUP BY fieldvalue ORDER BY fieldvalue"
    )
    return {"countries": countries, "shoptypes": shoptypes}
