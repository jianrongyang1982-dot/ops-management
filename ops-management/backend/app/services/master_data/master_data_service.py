# -*- coding: utf-8 -*-
"""
主数据只读查询服务
==================
数据源全部直读现有主数据表，不做任何 INSERT/UPDATE/DELETE：
  - mdmbasedb.shop        门店资料
  - mdmbasedb.category    类别资料
  - mdmbasedb.brand       品牌资料
  - mdmgoodsdb.goods      商品资料
  - mdmgoodsdb.barcode    商品条码

设计要点：
  1. 表结构通过 SHOW COLUMNS 动态读取，字段以数据库真实结构为准（不硬编码）。
  2. 表名走白名单映射，SQL 全部参数化，杜绝注入。
  3. 本模块只有查询函数，没有任何写操作。
  4. 主数据统一只取主库拆分：dbsplitcode='1'。
  5. 列展示规则（全实体统一）：
       - 隐藏内部字段 id / entid
       - creator / createtime / modifier / modifytime 固定排在最后四列
"""
from typing import Any, Dict, List, Optional, Tuple
import datetime
import time

from app.core import database as db

# 白名单：逻辑实体 -> 真实表（禁止外部传入任意表名）
TABLES: Dict[str, str] = {
    "shop": "mdmbasedb.shop",
    "category": "mdmbasedb.category",
    "brand": "mdmbasedb.brand",
    "goods": "mdmgoodsdb.goods",
    # 条码真实表名为 goodsbar（mdmgoodsdb.barcode 不存在）
    "barcode": "mdmgoodsdb.goodsbar",
    # 存货地：仅配送中心机构（SHOPTYPE='22'）
    "place": "mdmbasedb.place",
}

# 主数据统一过滤：只认主库拆分
DB_SPLIT_CODE = "1"

# 实体专属固定过滤（追加在 dbsplitcode 之后）
EXTRA_WHERE_BY_ENTITY: Dict[str, str] = {
    "place": "shopid IN (SELECT shopid FROM mdmbasedb.shop WHERE SHOPTYPE = '22')",
}

# 展示时隐藏的内部字段（默认，所有实体生效）
DEFAULT_HIDE_FIELDS = {"id", "entid", "dbsplitcode"}

# 展示时隐藏的内部字段（按实体覆盖）
HIDE_FIELDS_BY_ENTITY: Dict[str, set] = {
    # 门店：上级机构/上级机构链/机构层级/是否末级/配送中心/配送中心编码/前置仓编码/
    #       数据拆分码/上市标志/是否代理 均不展示
    "shop": {
        "id", "entid", "dbsplitcode",
        "headshopid", "headshopidlist", "deptlevelid", "lastflag", "dctypeid",
        "dcshopid", "fdcshopid", "listedflag", "isagent",
    },
    # 类别：类别部门/数据拆分码/国家代码/核算标志/类别角色/类别角色标签/机构层级/是否末级 均不展示
    #       另隐藏 加价率/税率/需求天数/库存天数/销售配额/DMS值/标准品数/周转天数/评估天数/计划毛利率
    "category": {
        "id", "entid", "dbsplitcode",
        "catetorydepart", "ctrycode", "accflag",
        "categoryrole", "categoryroletagref", "deptlevelid", "lastflag",
        "addrate", "taxrate", "demanddays", "minstockdays", "maxstockdays",
        "salequota", "dmsvalue", "standardpinnumber",
        "ctrydays", "evaluatingdays", "plangross",
    },
    # 商品：不展示的度量/技术字段 + 类别编码（改为品类/大类/中类/小类四个名称列）
    "goods": {
        "id", "entid", "dbsplitcode",
        # 度量 / 技术字段
        "isweight", "weighttype", "shuisui", "timesflag",
        "artno", "manufacturerid",
        "gdweights", "shelfspecl", "shelfspecw", "shelfspech", "handinflag",
        # 类别编码（已由 品类/大类/中类/小类 四个名称列取代）
        "catid", "scatid", "ncatid", "tcatid", "zcatid",
        # 与 gdid 重复的商品编码列
        "gdcode",
        # 服务类型 / 可删除标志 / 类别角色
        "svrtypeid", "deletable", "categoryrole",
        # 箱规、位置、净成本、零售价、箱重尺寸
        "boxl", "boxw", "boxh", "manacls", "locid",
        "advicenetcost", "rmbretailprice",
        "boxnetweight", "boxgrossweight",
        "boxwidth", "boxheight", "boxlength",
        # certificate ~ productweight 整段
        "certificate", "firstinbounddate", "material", "purchaseprice",
        "productioncycle", "transitcycle", "minorderqty", "midpackbarcode",
        "shipcartonno", "purchaseday", "skuvolume", "grossweight",
        "grossnetweight", "cartonqty", "cartonsize", "productnetsize",
        "productnetweight", "productsize", "productweight",
        # 铂金标志 + 手工日期/储存/证照/编码标志等无业务含义列
        "platinumflag",
        "handindate", "gdxqaddr", "storagetype", "storagemethods",
        "ediblemethods", "standards", "licenseno", "ucodeflag", "indate",
        "plutagtype", "accgdid", "orderspec",
        "islogicode", "isfresh", "majorid", "buyer",
    },
}

# 虚拟列：查询时动态填充，不在真实表中
# anchor=插入位置的前一个字段；columns=要插入的列（field/label）
VIRTUAL_COLUMNS_BY_ENTITY: Dict[str, Dict[str, Any]] = {
    "goods": {
        "anchor": "gdbarcode",
        "columns": [
            {"field": "cat_l2_name", "label": "品类"},
            {"field": "cat_l3_name", "label": "大类"},
            {"field": "cat_l4_name", "label": "中类"},
            {"field": "cat_l5_name", "label": "小类"},
        ],
    },
}

# 只显示日期（不带时分秒）的字段，按实体配置
DATE_ONLY_FIELDS_BY_ENTITY: Dict[str, set] = {
    "shop": {"openingtime"},
    # 商品上市日期（highlight3 为 datetime）
    "goods": {"highlight3"},
}

# 固定排到最后的审计字段（按此顺序；表里缺失的补空列，保证所有档案结构一致）
TAIL_FIELDS = ["creator", "createtime", "modifier", "modifytime"]

# 字段前置重排：列出的字段按此顺序排到最前，其余保持数据库原顺序
FIELD_ORDER_BY_ENTITY: Dict[str, List[str]] = {
    # 商品：编码 + 名称类（含阿拉伯语名称 gdaname）前置
    "goods": ["gdid", "gdname", "gdaname", "gdlname", "gdename", "gdselname", "gdbarcode"],
}

# 字段中文名（仅用于展示；未在表中的字段自动忽略，不影响动态列）
FIELD_LABELS: Dict[str, str] = {
    # 门店
    "shopid": "机构编码", "shopname": "机构全称", "shoplname": "机构英文名",
    "headshopid": "上级机构", "headshopidlist": "上级机构链", "deptlevelid": "机构层级",
    "lastflag": "是否末级", "shopstatus": "状态", "shoptype": "机构业态",
    "dctypeid": "配送中心", "shopform": "门店形式", "sizeclass": "面积等级",
    "shopclass": "门店类别", "shoplevel": "门店级别", "commercecircle": "商圈",
    "league": "加盟类型", "brand": "品牌", "pricegroup": "价格组",
    "dcshopid": "配送中心编码", "fdcshopid": "前置仓编码", "workingfloor": "工作楼层",
    "openingtime": "开业时间", "closetime": "闭店时间", "businesshours": "营业时间",
    "isdelivery": "是否配送", "tobaccocounter": "烟柜数", "floorcount": "楼层数",
    "syjcnt": "收银机数", "workforce": "员工数", "acreage": "面积",
    "showsize": "陈列面积", "manager": "店长", "telephone": "电话", "email": "邮箱",
    "zipcode": "邮编", "deliveryaddress": "送货地址", "deliveryphone": "送货电话",
    "note": "备注", "fax": "城市编码", "entname": "公司名称",
    "country": "国家", "city": "城市", "listedflag": "上市标志",
    "saletaxrate": "销售税率", "isagent": "是否代理", "acccurrency": "结算币种",
    "currencyprecision": "币种精度",
    # 存货地
    "placeid": "存货地编码", "placename": "存货地名称", "placetypeid": "存货地类型",
    "flag": "标志", "isaccmcat": "是否核算品类", "accmcatid": "核算品类编码",
    # 类别
    "categoryid": "类别编码", "categoryname": "类别名称", "categoryename": "类别英文名",
    "headcatid": "上级类别编码", "headcatidlist": "上级类别链", "catetorydepart": "类别部门",
    "categorystatus": "类别状态", "addrate": "加价率", "taxrate": "税率",
    "demanddays": "需求天数", "minstockdays": "最小库存天数", "maxstockdays": "最大库存天数",
    "salequota": "销售配额", "dmsvalue": "DMS值", "standardpinnumber": "标准品数",
    "ctrydays": "周转天数", "ctrycode": "国家代码", "evaluatingdays": "评估天数",
    "plangross": "计划毛利率", "accflag": "核算标志", "categoryrole": "类别角色",
    "categoryroletagref": "类别角色标签", "ismaterial": "是否物料",
    # 品牌
    "brandid": "品牌编码", "brandname": "品牌名称", "brandclass": "品牌类别",
    "headbrandid": "上级品牌编码", "brandstatus": "品牌状态", "brandurl": "品牌图片地址",
    "brandimportusername": "引入用户", "brandimportarea": "引入区域", "asid": "AS编码",
    # 商品
    "gdid": "商品编码", "gdcode": "商品编码", "gdname": "商品名称", "gdlname": "商品英文名",
    "gdename": "商品别名", "gdselname": "销售名称", "gdbarcode": "商品条码",
    "catid": "类别编码", "scatid": "小类编码", "ncatid": "中类编码", "tcatid": "大类编码",
    "zcatid": "子类编码", "producingarea": "产地", "gdkind": "商品种类",
    "gdtypepro": "商品属性", "gdstkmode": "库存模式", "svrtypeid": "服务类型",
    "isweight": "是否称重", "weighttype": "称重类型", "shuisui": "税损率",
    "timesflag": "次数标志", "gdstatus": "商品状态", "minzk": "最低折扣",
    "artno": "货号", "manufacturerid": "厂商编码", "goodsgrade": "商品等级",
    "pricelevel": "价格级别", "appliessex": "适用性别", "appliesage": "适用年龄",
    "greenlabel": "子品牌", "platinumflag": "铂金标志", "goodsspec": "商品规格",
    "unitname": "单位", "advicecost": "建议成本", "adviceprice": "建议售价",
    "advicecprice": "建议成本价", "qadaysunit": "保质期单位", "qadays": "保质期",
    "ycomp": "成分",
    "highlight1": "款色号", "highlight2": "款色名称",
    "highlight3": "上市日期", "highlight4": "款号", "highlight5": "扩展5",
    # 条码（mdmgoodsdb.goodsbar）
    "barcode": "条码", "barcode2": "辅条码", "sku": "SKU",
    "unit": "销售单位", "content": "含量", "origin": "商品产地",
    "gdskuid": "SKU编码", "gdbarid": "条码序号", "gdbarspec": "条码规格",
    "gdbarunit": "条码单位", "gdbarcd": "条码类别", "gdbarmemo": "条码备注",
    "gdbarpknum": "整箱数量", "gdbarspknum": "散装数量",
    "gdbariszpict": "有条码图", "gdbarismbar": "主条码", "gdbarispurbar": "采购条码",
    "flag": "标志",
    # 审计字段
    "creator": "引入人", "createtime": "引入时间",
    "modifier": "修改人", "modifytime": "修改时间",
    "dbsplitcode": "数据拆分码",
}


def _label(field: str) -> str:
    return FIELD_LABELS.get(field.lower(), field)


def _order_columns(entity: str, cols: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    统一列展示规则：
      1) 去掉该实体的隐藏字段；
      2) 前置字段按 FIELD_ORDER_BY_ENTITY 顺序排到最前，其余保持原顺序；
      3) creator/createtime/modifier/modifytime 固定最后四列；
         表中缺失的字段补空列（virtual），保证所有档案结构一致。
    """
    hide = HIDE_FIELDS_BY_ENTITY.get(entity, DEFAULT_HIDE_FIELDS)
    head = [c for c in cols if c["field"].lower() not in hide
            and c["field"].lower() not in TAIL_FIELDS]

    # 前置字段重排
    prefer = FIELD_ORDER_BY_ENTITY.get(entity) or []
    if prefer:
        prefer_lower = [p.lower() for p in prefer]
        front = [c for name in prefer_lower for c in head if c["field"].lower() == name]
        rest = [c for c in head if c["field"].lower() not in prefer_lower]
        head = front + rest

    # 末尾固定四列（缺失补空虚拟列）
    tail: List[Dict[str, Any]] = []
    for name in TAIL_FIELDS:
        found = next((c for c in cols if c["field"].lower() == name), None)
        if found:
            tail.append(found)
        else:
            tail.append({
                "field": name,
                "type": "",
                "label": _label(name),
                "key": "",
                "format": "",
                "virtual": True,
            })
    return head + tail


def _raw_columns(entity: str) -> List[Dict[str, Any]]:
    """
    读取真实表结构（SHOW COLUMNS），不做任何隐藏/排序。
    用于字段存在性判断（如 dbsplitcode 过滤、主键校验），
    避免因展示层隐藏了字段而导致逻辑判断失效。
    """
    table = TABLES.get(entity)
    if not table:
        raise ValueError(f"未知主数据实体: {entity}")
    rows = db.fetch_all(f"SHOW COLUMNS FROM {table}")
    date_only = DATE_ONLY_FIELDS_BY_ENTITY.get(entity, set())
    return [
        {
            "field": r["Field"],
            "type": r.get("Type") or "",
            "label": _label(r["Field"]),
            "key": r.get("Key") or "",
            # format=date 表示前端只展示日期部分（不带时分秒）
            "format": "date" if r["Field"].lower() in date_only else "",
        }
        for r in rows
    ]


def _inject_virtual_columns(entity: str, cols: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """在锚点字段之后插入虚拟列（如商品的品类/大类/中类/小类）。"""
    spec = VIRTUAL_COLUMNS_BY_ENTITY.get(entity)
    if not spec:
        return cols
    anchor = str(spec.get("anchor") or "").lower()
    vcols = [
        {
            "field": c["field"],
            "type": "varchar",
            "label": c["label"],
            "key": "",
            "format": "",
            "virtual": True,
        }
        for c in spec.get("columns", [])
    ]
    out: List[Dict[str, Any]] = []
    inserted = False
    for c in cols:
        out.append(c)
        if anchor and c["field"].lower() == anchor:
            out.extend(vcols)
            inserted = True
    if not inserted:
        out.extend(vcols)
    return out


def get_columns(entity: str) -> List[Dict[str, Any]]:
    """动态读取表结构并按统一展示规则排序（供前端渲染列）。"""
    return _inject_virtual_columns(entity, _order_columns(entity, _raw_columns(entity)))


def _searchable_fields(cols: List[Dict[str, Any]]) -> List[str]:
    """挑选适合做关键词模糊搜索的字符型字段（编码/名称/条码等）。"""
    prefer = ("id", "code", "name", "barcode", "note", "desc", "title", "label", "memo")
    out = []
    for c in cols:
        f = c["field"]
        typ = (c.get("type") or "").lower()
        if any(t in typ for t in ("char", "text", "varchar")) and any(p in f.lower() for p in prefer):
            out.append(f)
    if not out:  # 兜底：所有字符型字段
        out = [c["field"] for c in cols if any(t in (c.get("type") or "").lower() for t in ("char", "text"))]
    return out[:8]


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


# 门店数据分块（互斥）：shop=门店（排除配送中心），dc=配送中心
# 机构业态 shoptype：11=Store、22=Distribution warehouse、0=Headquarters
SHOP_SCOPE_WHERE: Dict[str, str] = {
    "shop": "IFNULL(`shoptype`, '') <> '22'",
    "dc": "IFNULL(`shoptype`, '') = '22'",
}


# 编码 / 名称分离搜索的字段映射（code_kw / name_kw 参数）
CODE_FIELD_BY_ENTITY: Dict[str, str] = {
    "shop": "shopid",
    "category": "categoryid",
    "brand": "brandid",
    "goods": "gdcode",
    "place": "placeid",
}
NAME_FIELD_BY_ENTITY: Dict[str, str] = {
    "shop": "shopname",
    "category": "categoryname",
    "brand": "brandname",
    "goods": "gdname",
    "place": "placename",
}

# 额外的模糊搜索参数 -> 真实字段（商品：子品牌/款号/款色号）
LIKE_PARAM_FIELDS_BY_ENTITY: Dict[str, Dict[str, str]] = {
    "goods": {
        "greenlabel_kw": "greenlabel",   # 子品牌
        "style_no_kw": "highlight4",     # 款号
        "color_no_kw": "highlight1",     # 款色号
    },
}


# 树节点过滤配置：实体 -> (业务键字段, 层级路径字段)
# 点某节点时显示该节点及其所有子孙节点
TREE_NODE_FILTER: Dict[str, Tuple[str, str]] = {
    "category": ("categoryid", "headcatidlist"),
}


def _build_where(entity: str, params: Dict[str, Any], raw_cols: List[Dict[str, Any]]) -> Tuple[str, tuple]:
    """
    构造 WHERE。支持：
      - keyword：在所有可搜索字段上 OR LIKE（参数化）
      - filters：JSON 字符串 {字段: 值}，字段必须在真实列白名单内，值精确匹配
      - node_key：门店树节点（仅 shop 生效）
      - scope：门店数据分块 shop/dc（仅 shop 生效）

    注意：字段存在性一律基于真实表结构 raw_cols 判断，
    不能用展示列（展示列隐藏了 dbsplitcode 等字段，否则过滤会失效）。
    """
    clauses: List[str] = []
    args: List[Any] = []
    field_names = {c["field"] for c in raw_cols}
    # 关键词搜索只在展示字段上做，避免命中内部字段
    hide = HIDE_FIELDS_BY_ENTITY.get(entity, DEFAULT_HIDE_FIELDS)
    display_cols = [c for c in raw_cols if c["field"].lower() not in hide]

    # 主数据统一过滤：只取主库拆分
    if "dbsplitcode" in field_names:
        clauses.append("`dbsplitcode` = %s")
        args.append(DB_SPLIT_CODE)

    # 实体专属固定过滤（如存货地仅取配送中心机构）
    extra_where = EXTRA_WHERE_BY_ENTITY.get(entity)
    if extra_where:
        clauses.append(extra_where)

    # 门店：数据分块 + 树节点过滤
    if entity == "shop":
        scope = str(params.get("scope") or "shop").strip().lower()
        cond = SHOP_SCOPE_WHERE.get(scope)
        if cond:
            clauses.append(cond)

        nk = str(params.get("node_key") or "").strip()
        if nk:
            nc, na = _node_where(nk, field_names)
            clauses.extend(nc)
            args.extend(na)

    # 商品：类别树节点过滤（包含该类别下所有子孙类别的商品）
    if entity == "goods":
        cat_node = str(params.get("cat_node") or "").strip()
        if cat_node and "catid" in field_names:
            clauses.append(
                "`catid` IN (SELECT categoryid FROM mdmbasedb.category "
                "WHERE dbsplitcode = %s "
                "AND (categoryid = %s OR FIND_IN_SET(%s, headcatidlist) > 0))"
            )
            args.extend([DB_SPLIT_CODE, cat_node, cat_node])

    # 类别：树节点过滤（显示该节点及其所有子孙节点）
    tree_spec = TREE_NODE_FILTER.get(entity)
    if tree_spec:
        key_f, path_f = tree_spec
        node_val = str(params.get("cat_node") or "").strip()
        if node_val and key_f in field_names:
            if path_f in field_names:
                clauses.append(f"(`{key_f}` = %s OR FIND_IN_SET(%s, `{path_f}`) > 0)")
                args.extend([node_val, node_val])
            else:
                clauses.append(f"`{key_f}` = %s")
                args.append(node_val)

    kw = str(params.get("keyword") or "").strip()
    if kw:
        sfields = _searchable_fields(display_cols)
        if sfields:
            clauses.append("(" + " OR ".join(f"`{f}` LIKE %s" for f in sfields) + ")")
            args.extend([f"%{kw}%"] * len(sfields))

    # 编码 / 名称分离搜索（互不干扰）
    code_field = CODE_FIELD_BY_ENTITY.get(entity)
    code_kw = str(params.get("code_kw") or "").strip()
    if code_kw and code_field and code_field in field_names:
        clauses.append(f"`{code_field}` LIKE %s")
        args.append(f"%{code_kw}%")

    name_field = NAME_FIELD_BY_ENTITY.get(entity)
    name_kw = str(params.get("name_kw") or "").strip()
    if name_kw and name_field and name_field in field_names:
        clauses.append(f"`{name_field}` LIKE %s")
        args.append(f"%{name_kw}%")

    # 额外模糊搜索（子品牌 / 款号 / 款色号）
    for pname, fname in (LIKE_PARAM_FIELDS_BY_ENTITY.get(entity) or {}).items():
        v = str(params.get(pname) or "").strip()
        if v and fname in field_names:
            clauses.append(f"`{fname}` LIKE %s")
            args.append(f"%{v}%")

    # 商品条码专用模糊搜索（goods 表条码字段为 gdbarcode）
    bkw = str(params.get("barcode_kw") or "").strip()
    if bkw and "gdbarcode" in field_names:
        clauses.append("`gdbarcode` LIKE %s")
        args.append(f"%{bkw}%")

    raw_filters = params.get("filters")
    if raw_filters:
        try:
            import json
            filters = json.loads(raw_filters) if isinstance(raw_filters, str) else raw_filters
        except (ValueError, TypeError):
            filters = {}
        for k, v in (filters or {}).items():
            if k in field_names and v not in (None, ""):
                clauses.append(f"`{k}` = %s")
                args.append(v)

    return (" AND ".join(clauses), tuple(args))


# 默认排序字段（按业务编码升序，保证分页顺序稳定）
ORDER_FIELDS: Dict[str, List[str]] = {
    "shop": ["shopid"],
    "category": ["categoryid"],
    "brand": ["brandid"],
    "goods": ["gdcode"],
    "barcode": ["gdid", "gdbarid"],
    "place": ["placeid"],
}


def _order_by(entity: str, cols: List[Dict[str, Any]]) -> str:
    """生成默认 ORDER BY 子句；字段不存在时自动忽略。"""
    actual = {c["field"].lower(): c["field"] for c in cols}
    parts = [
        f"`{actual[name.lower()]}`"
        for name in ORDER_FIELDS.get(entity, [])
        if name.lower() in actual
    ]
    return (" ORDER BY " + ", ".join(parts)) if parts else ""


# 业务键重复时用于去重：同一业务键只保留 id 最小的一条
# （category 表在 dbsplitcode='1' 下存在完全相同的重复记录，仅自增 id 不同）
DEDUP_KEY_BY_ENTITY: Dict[str, str] = {
    "category": "categoryid",
    "place": "placeid",
}


def _format_datetimes(rows: List[Dict[str, Any]]) -> None:
    """统一时间格式：datetime -> 'YYYY-MM-DD HH:MM:SS'，date -> 'YYYY-MM-DD'。
    避免 FastAPI 直接序列化 datetime 输出带 'T' 的 ISO 字符串。"""
    for r in rows:
        for k, v in list(r.items()):
            if isinstance(v, datetime.datetime):
                r[k] = v.strftime("%Y-%m-%d %H:%M:%S")
            elif isinstance(v, datetime.date):
                r[k] = v.strftime("%Y-%m-%d")


def query(entity: str, params: Dict[str, Any], page: int = 1, page_size: int = 50) -> Dict[str, Any]:
    """分页查询 + 动态列。默认按业务编码升序；有去重键的实体按业务键去重。"""
    raw_cols = _raw_columns(entity)
    cols = _inject_virtual_columns(entity, _order_columns(entity, raw_cols))
    table = TABLES[entity]
    where, args = _build_where(entity, params, raw_cols)
    where_sql = f" WHERE {where}" if where else ""
    order_sql = _order_by(entity, raw_cols)

    page = max(1, int(page or 1))
    page_size = min(500, max(1, int(page_size or 50)))

    dedup_key = DEDUP_KEY_BY_ENTITY.get(entity)
    if dedup_key:
        # 同一业务键只保留 id 最小的一条；参数需重复一次（外层 WHERE + 内层子查询）
        dedup_cond = (
            f"`id` IN (SELECT MIN(`id`) FROM {table}{where_sql} GROUP BY `{dedup_key}`)"
        )
        full_where = f"{where_sql} AND {dedup_cond}" if where else f" WHERE {dedup_cond}"
        full_args = args + args
        total_row = db.fetch_one(
            f"SELECT COUNT(*) AS n FROM "
            f"(SELECT 1 FROM {table}{where_sql} GROUP BY `{dedup_key}`) c",
            args,
        )
        total = int(total_row["n"]) if total_row else 0
        rows = db.fetch_all(
            f"SELECT * FROM {table}{full_where}{order_sql} LIMIT %s OFFSET %s",
            full_args + (page_size, (page - 1) * page_size),
        )
        if entity == "goods":
            _fill_goods_category(rows)
        _format_datetimes(rows)
        return {"columns": cols, "items": rows, "total": total, "page": page, "page_size": page_size}

    total_row = db.fetch_one(f"SELECT COUNT(*) AS n FROM {table}{where_sql}", args)
    total = int(total_row["n"]) if total_row else 0
    rows = db.fetch_all(
        f"SELECT * FROM {table}{where_sql}{order_sql} LIMIT %s OFFSET %s",
        args + (page_size, (page - 1) * page_size),
    )
    if entity == "goods":
        _fill_goods_category(rows)
    _format_datetimes(rows)
    return {"columns": cols, "items": rows, "total": total, "page": page, "page_size": page_size}


def get_row(entity: str, pk_field: str, pk_value: Any) -> Optional[Dict[str, Any]]:
    """按主键字段取单条记录（用于详情）。字段名必须在真实表结构中。"""
    raw_cols = _raw_columns(entity)
    field_names = {c["field"] for c in raw_cols}
    if pk_field not in field_names:
        return None
    table = TABLES[entity]
    extra = " AND `dbsplitcode` = %s" if "dbsplitcode" in field_names else ""
    args: Tuple[Any, ...] = (pk_value, DB_SPLIT_CODE) if extra else (pk_value,)
    extra_where = EXTRA_WHERE_BY_ENTITY.get(entity)
    if extra_where:
        extra += " AND " + extra_where
    row = db.fetch_one(
        f"SELECT * FROM {table} WHERE `{pk_field}` = %s{extra} LIMIT 1", args
    )
    if row and entity == "goods":
        _fill_goods_category([row])
    if row:
        _format_datetimes([row])
    return row


def _find_field(cols: List[Dict[str, Any]], keywords: Tuple[str, ...]) -> Optional[str]:
    """在真实字段中按关键字顺序查找匹配字段（大小写不敏感）。"""
    for kw in keywords:
        for c in cols:
            if kw in c["field"].lower():
                return c["field"]
    return None


# 类别映射缓存（5 分钟），避免每次查询都全量加载
_CAT_CACHE: Dict[str, Any] = {"ts": 0.0, "map": {}}


def _category_map() -> Dict[str, Tuple[str, str]]:
    """categoryid -> (categoryname, headcatid)，按业务键去重，缓存 5 分钟。"""
    now = time.time()
    if _CAT_CACHE["map"] and now - _CAT_CACHE["ts"] < 300:
        return _CAT_CACHE["map"]
    rows = db.fetch_all(
        "SELECT categoryid, categoryname, headcatid FROM mdmbasedb.category "
        "WHERE dbsplitcode = %s AND `id` IN "
        "(SELECT MIN(`id`) FROM mdmbasedb.category WHERE dbsplitcode = %s GROUP BY categoryid)",
        (DB_SPLIT_CODE, DB_SPLIT_CODE),
    )
    m = {
        str(r["categoryid"]): (str(r["categoryname"] or ""), str(r["headcatid"] or ""))
        for r in rows
    }
    _CAT_CACHE["ts"] = now
    _CAT_CACHE["map"] = m
    return m


def _fill_goods_category(rows: List[Dict[str, Any]]) -> None:
    """
    为商品行填充类别层级名称。
    商品 catid 为末级(L5)，沿 headcatid 向上追溯：
      品类=L2、大类=L3、中类=L4、小类=L5
    """
    if not rows:
        return
    m = _category_map()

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


def shop_lookups() -> Dict[str, Dict[str, str]]:
    """
    门店编码字段 -> {code: name} 映射，供前端把编码显示为名称。
    覆盖：
      shopclass       门店等级   mdmbasedb.shopClass
      shoplevel       门店店型   mdmbasedb.shopLevel
      brand           门店品牌   mdmbasedb.shopBrand
      shoptype        机构业态   glsdb.lookupitem SHOPTYPE
      shopstatus      机构状态   glsdb.lookupitem SHOPSTATUS
      commercecircle  商圈       mdmbasedb.tradeArea
      country         国家       mdmbasedb.orignArea（一级）
      fax             城市       glsdb.lookupitem CITY
    """
    out: Dict[str, Dict[str, str]] = {}

    def put(field: str, code: Any, name: Any) -> None:
        if code is None:
            return
        c = str(code).strip()
        if not c:
            return
        n = str(name).strip() if name is not None else ""
        out.setdefault(field, {})[c] = n or c

    # 三张主数据字典表
    table_defs = (
        ("shopclass", "mdmbasedb.shopClass", "shopclassid", "shopclassname"),
        ("shoplevel", "mdmbasedb.shopLevel", "shoplevelid", "shoplevelname"),
        ("brand", "mdmbasedb.shopBrand", "shopbrandid", "shopbrandname"),
        ("commercecircle", "mdmbasedb.tradeArea", "tradeareaid", "tradeareaname"),
    )
    for field, table, id_col, name_col in table_defs:
        try:
            rows = db.fetch_all(
                f"SELECT `{id_col}` AS c, `{name_col}` AS n FROM {table} WHERE dbsplitcode = %s",
                (DB_SPLIT_CODE,),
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
                (lookup_id, DB_SPLIT_CODE),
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
            (DB_SPLIT_CODE,),
        )
        for r in rows:
            put("country", r.get("c"), r.get("n"))
    except Exception:
        pass

    return out


def goods_lookups() -> Dict[str, Dict[str, str]]:
    """
    商品编码字段 -> {code: name} 映射，供前端把编码显示为名称。
      brandid   商品品牌   mdmbasedb.brand
      gdstatus  商品状态   glsdb.lookupitem GOODSSTATUS
    """
    out: Dict[str, Dict[str, str]] = {}

    # 商品品牌
    try:
        rows = db.fetch_all(
            "SELECT brandid AS c, brandname AS n FROM mdmbasedb.brand WHERE dbsplitcode = %s",
            (DB_SPLIT_CODE,),
        )
        m: Dict[str, str] = {}
        for r in rows:
            c = str(r.get("c") or "").strip()
            if c:
                m[c] = str(r.get("n") or c).strip() or c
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
            (DB_SPLIT_CODE,),
        )
        m = {}
        for r in rows:
            c = str(r.get("c") or "").strip()
            if c and c not in m:
                m[c] = str(r.get("n") or c).strip() or c
        if m:
            out["gdstatus"] = m
    except Exception:
        pass

    return out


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

    table = TABLES["shop"]

    countries = db.fetch_all(
        "SELECT orignareaid, orignareaname FROM mdmbasedb.orignArea "
        "WHERE headorignareaid = -1 AND dbsplitcode = %s ORDER BY orignareaid",
        (DB_SPLIT_CODE,),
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
            (DB_SPLIT_CODE,),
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
            (DB_SPLIT_CODE,),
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
        (DB_SPLIT_CODE,),
    )
    # 结构: country -> fax -> {brand: n}
    tree: Dict[str, Dict[str, Dict[str, int]]] = {}
    for r in brand_rows:
        c = str(r["country"])
        f = str(r["fax"]) if r.get("fax") else ""
        b = str(r["brand"]) if r.get("brand") else ""
        tree.setdefault(c, {}).setdefault(f, {})[b] = int(r["n"] or 0)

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
        (DB_SPLIT_CODE,),
    )
    catmap = _category_map()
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
    cols = _raw_columns("category")
    table = TABLES["category"]
    id_f = _find_field(cols, ("categoryid", "id", "code")) or cols[0]["field"]
    name_f = _find_field(cols, ("categoryname", "name", "desc")) or (cols[1]["field"] if len(cols) > 1 else id_f)
    parent_f = _find_field(cols, ("headcatid", "parent", "parentid", "upper", "father", "superior"))
    field_names = {c["field"] for c in cols}
    where = " WHERE `dbsplitcode` = %s" if "dbsplitcode" in field_names else ""
    args: Tuple[Any, ...] = (DB_SPLIT_CODE,) if where else ()
    dedup = DEDUP_KEY_BY_ENTITY.get("category")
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
