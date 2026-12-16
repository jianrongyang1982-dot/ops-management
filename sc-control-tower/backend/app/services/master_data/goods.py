# -*- coding: utf-8 -*-
"""
商品资料查询（mdmgoodsdb.goods）
===============================
特点：
  - 隐藏字段最多（度量/技术/无业务含义字段），类别编码改为 品类/大类/中类/小类 四个名称列
  - 前置列：编码 + 各语言名称 + 条码
  - 虚拟列：cat_l2_name / cat_l3_name / cat_l4_name / cat_l5_name（锚点 gdbarcode）
  - 类别树过滤：cat_node 命中某类别时包含其所有子孙类别的商品
  - 商品字典：品牌、商品状态 编码转名称
"""
from typing import Any, Dict, List

from app.core import database as db
from app.services.master_data import category as category_mod
from app.services.master_data import common as c

ENTITY = "goods"

_LABELS: Dict[str, str] = {
    "gdid": "商品编码", "gdcode": "商品编码", "gdname": "商品名称", "gdlname": "商品英文名",
    "gdaname": "阿文名称", "gdename": "商品别名", "gdselname": "销售名称", "gdbarcode": "商品条码",
    "catid": "类别编码", "scatid": "小类编码", "ncatid": "中类编码", "tcatid": "大类编码",
    "zcatid": "子类编码", "producingarea": "产地", "gdkind": "商品类型",
    "gdtypepro": "类型属性", "gdstkmode": "库存管理维度", "svrtypeid": "服务类型",
    "isweight": "是否称重", "weighttype": "称重类型", "shuisui": "税损率",
    "timesflag": "季节标志", "gdstatus": "商品状态", "minzk": "最低折扣",
    "artno": "货号", "manufacturerid": "厂商编码", "goodsgrade": "商品等级",
    "pricelevel": "价格等级", "appliessex": "适用性别", "appliesage": "适用年龄",
    "greenlabel": "子品牌", "platinumflag": "铂金标志", "goodsspec": "商品规格",
    "unitname": "单位", "advicecost": "建议进价", "adviceprice": "建议售价",
    "advicecprice": "建议会员价", "qadaysunit": "保质期单位", "qadays": "保质期",
    "rmbretailprice": "CN人民币吊牌价", "retailprice": "吊牌价", "retailcurrency": "吊牌价对应币种",
    "purchaseprice": "采购价", "advicenetcost": "建议不含税进价",
    "productioncycle": "生产周期", "transitcycle": "运输周期",
    "ycomp": "成分",
    "highlight1": "款色号", "highlight2": "款色名称",
    "highlight3": "上市日期", "highlight4": "款号", "highlight5": "扩展5",
}
c.register_labels(_LABELS)

# 隐藏字段：度量/技术字段 + 类别编码（改为四个名称列）+ 各类无业务含义列
c.HIDE_FIELDS_BY_ENTITY[ENTITY] = {
    "id", "entid", "dbsplitcode",
    # 度量 / 技术字段
    "isweight", "weighttype", "shuisui",
    "artno", "manufacturerid",
    "gdweights", "shelfspecl", "shelfspecw", "shelfspech", "handinflag",
    # 类别编码（已由 品类/大类/中类/小类 四个名称列取代）
    "catid", "scatid", "ncatid", "tcatid", "zcatid",
    # 与 gdid 重复的商品编码列
    "gdcode",
    # 服务类型 / 可删除标志 / 类别角色
    "svrtypeid", "deletable", "categoryrole",
    # 箱规、位置、箱重尺寸
    "boxl", "boxw", "boxh", "manacls", "locid",
    "boxnetweight", "boxgrossweight",
    "boxwidth", "boxheight", "boxlength",
    # certificate ~ productweight 整段
    "certificate", "firstinbounddate", "material",
    "minorderqty", "midpackbarcode",
    "shipcartonno", "purchaseday", "skuvolume", "grossweight",
    "grossnetweight", "cartonqty", "cartonsize", "productnetsize",
    "productnetweight", "productsize", "productweight",
    # 铂金标志 + 手工日期/储存/证照/编码标志等无业务含义列
    "platinumflag",
    "handindate", "gdxqaddr", "storagetype", "storagemethods",
    "ediblemethods", "standards", "licenseno", "ucodeflag", "indate",
    "plutagtype", "accgdid", "orderspec",
    "islogicode", "isfresh", "majorid", "buyer",
    # 成分 / 最低最高储存温度（按需求移除）
    "ycomp", "lowtemp", "hightemp",
}

# 虚拟列：查询时动态填充（品类/大类/中类/小类），插在商品条码之后
c.VIRTUAL_COLUMNS_BY_ENTITY[ENTITY] = {
    "anchor": "gdbarcode",
    "columns": [
        {"field": "cat_l2_name", "label": "品类"},
        {"field": "cat_l3_name", "label": "大类"},
        {"field": "cat_l4_name", "label": "中类"},
        {"field": "cat_l5_name", "label": "小类"},
    ],
}

# 商品上市日期（highlight3 为 datetime）只显示日期
c.DATE_ONLY_FIELDS_BY_ENTITY[ENTITY] = {"highlight3"}

# 前置列：编码 + 名称类（含阿拉伯语名称 gdaname）+ 条码
c.FIELD_ORDER_BY_ENTITY[ENTITY] = [
    "gdid", "gdname", "gdaname", "gdlname", "gdename", "gdselname", "gdbarcode",
]

# 价格与周期类字段：统一移到「款色号(highlight1)」之前，按此顺序
c.INSERT_BEFORE_BY_ENTITY[ENTITY] = {
    "highlight1": [
        "retailprice", "retailcurrency", "rmbretailprice",
        "advicecost", "adviceprice", "advicecprice",
        "purchaseprice", "productioncycle", "transitcycle",
    ],
}

# 额外的模糊搜索参数 -> 真实字段（子品牌/款号/款色号）
c.LIKE_PARAM_FIELDS_BY_ENTITY[ENTITY] = {
    "greenlabel_kw": "greenlabel",   # 子品牌
    "style_no_kw": "highlight4",     # 款号
    "color_no_kw": "highlight1",     # 款色号
}


def _where_hook(params: Dict[str, Any], field_names: set):
    """商品专属 WHERE：类别树节点（包含该类别下所有子孙类别的商品）。"""
    clauses: List[str] = []
    args: List[Any] = []
    cat_node = str(params.get("cat_node") or "").strip()
    if cat_node and "catid" in field_names:
        clauses.append(
            "`catid` IN (SELECT categoryid FROM mdmbasedb.category "
            "WHERE dbsplitcode = %s "
            "AND (categoryid = %s OR FIND_IN_SET(%s, headcatidlist) > 0))"
        )
        args.extend([c.DB_SPLIT_CODE, cat_node, cat_node])
    return clauses, args


c.register_where_hook(ENTITY, _where_hook)


# ---------------------------------------------------------------------------
# 行补充：类别层级名称
# 商品 catid 为末级(L5)，沿 headcatid 向上追溯：品类=L2、大类=L3、中类=L4、小类=L5
# ---------------------------------------------------------------------------
def _fill_goods_category(rows: List[Dict[str, Any]]) -> None:
    """为商品行填充类别层级名称。"""
    if not rows:
        return
    m = category_mod.category_map()

    def chain(catid: Any) -> List[str]:
        """返回 [L5, L4, L3, L2] 的 categoryid，缺失填空串。"""
        out: List[str] = []
        cur = str(catid or "").strip()
        for _ in range(4):
            if not cur or cur not in m:
                out.append("")
                cur = ""
                continue
            out.append(cur)
            cur = m[cur][1]
        return out

    for r in rows:
        l5, l4, l3, l2 = chain(r.get("catid"))
        r["cat_l5_name"] = m[l5][0] if l5 else ""
        r["cat_l4_name"] = m[l4][0] if l4 else ""
        r["cat_l3_name"] = m[l3][0] if l3 else ""
        r["cat_l2_name"] = m[l2][0] if l2 else ""


c.register_row_filler(ENTITY, _fill_goods_category)


def query(params: Dict[str, Any], page: int = 1, page_size: int = 50) -> Dict[str, Any]:
    """分页查询商品资料（含品类/大类/中类/小类名称）。"""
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
    """按主键字段取单条商品记录（含类别层级名称）。"""
    return c.run_single_row(ENTITY, pk_field, pk_value)


# ---------------------------------------------------------------------------
# 商品字典：编码 -> 名称
# ---------------------------------------------------------------------------
def goods_lookups() -> Dict[str, Dict[str, str]]:
    """
    商品编码字段 -> {code: name} 映射，供前端把编码显示为名称。
      brandid        商品品牌   mdmbasedb.brand
      gdstatus       商品状态   glsdb.lookupitem GOODSSTATUS
      producingarea  产地       mdmbasedb.orignarea (orignareaid/orignareaname)
      greenlabel     子品牌     glsdb.lookupitem BRANDCHILD (fieldvalue/lookup)
    """
    out: Dict[str, Dict[str, str]] = {}

    # 商品品牌
    try:
        rows = db.fetch_all(
            "SELECT brandid AS c, brandname AS n FROM mdmbasedb.brand WHERE dbsplitcode = %s",
            (c.DB_SPLIT_CODE,),
        )
        m: Dict[str, str] = {}
        for r in rows:
            code = str(r.get("c") or "").strip()
            if code:
                m[code] = str(r.get("n") or code).strip() or code
        if m:
            out["brandid"] = m
    except Exception:
        pass

    # 商品状态（同一 code 可能有多条，保留第一条）
    try:
        rows = db.fetch_all(
            "SELECT fieldvalue AS c, lookup AS n FROM glsdb.lookupitem "
            "WHERE lookupid = 'GOODSSTATUS' AND locale = 'en-US' AND dbsplitcode = %s "
            "ORDER BY fieldvalue",
            (c.DB_SPLIT_CODE,),
        )
        m = {}
        for r in rows:
            code = str(r.get("c") or "").strip()
            if code and code not in m:
                m[code] = str(r.get("n") or code).strip() or code
        if m:
            out["gdstatus"] = m
    except Exception:
        pass

    # 产地：mdmbasedb.orignarea（orignareaid -> orignareaname）
    try:
        rows = db.fetch_all(
            "SELECT orignareaid AS c, orignareaname AS n FROM mdmbasedb.orignarea"
        )
        m = {}
        for r in rows:
            code = str(r.get("c") or "").strip()
            if code and code not in m:
                m[code] = str(r.get("n") or code).strip() or code
        if m:
            out["producingarea"] = m
    except Exception:
        pass

    # 商品字典类字段（glsdb.lookupitem）：编码 -> 名称（同 code 保留第一条）
    _lookup_fields = {
        "gdkind": "SKINDID",          # 商品类型
        "gdtypepro": "GOODSTYPEPRO",  # 类型属性
        "gdstkmode": "UIGDSTKMODE6",  # 库存管理维度
        "timesflag": "UITIMESFLAG0",  # 季节标志
        "pricelevel": "GOODSLEVEL",   # 价格等级
        "goodsgrade": "GOODSGRADE",   # 商品等级
    }
    for field, lookupid in _lookup_fields.items():
        try:
            rows = db.fetch_all(
                "SELECT fieldvalue AS c, lookup AS n FROM glsdb.lookupitem "
                "WHERE lookupid = %s AND locale = 'en-US' AND dbsplitcode = %s "
                "ORDER BY fieldvalue",
                (lookupid, c.DB_SPLIT_CODE),
            )
            m = {}
            for r in rows:
                code = str(r.get("c") or "").strip()
                if code and code not in m:
                    m[code] = str(r.get("n") or code).strip() or code
            if m:
                out[field] = m
        except Exception:
            pass

    # 子品牌：glsdb.lookupitem BRANDCHILD（fieldvalue -> lookup），同一 code 保留第一条
    try:
        rows = db.fetch_all(
            "SELECT fieldvalue AS c, lookup AS n FROM glsdb.lookupitem "
            "WHERE lookupid = 'BRANDCHILD' AND locale = 'en-US' ORDER BY fieldvalue"
        )
        m = {}
        for r in rows:
            code = str(r.get("c") or "").strip()
            if code and code not in m:
                m[code] = str(r.get("n") or code).strip() or code
        if m:
            out["greenlabel"] = m
    except Exception:
        pass

    return out


c.register_entity(ENTITY, __name__, query, get_row)
