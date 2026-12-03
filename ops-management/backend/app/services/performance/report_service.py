"""
报表模块 - 配置驱动的通用查询服务。

设计目标：
  用户提供 SQL 后，只需在 REPORT_DEFS 中填入 sql / filters.column / columns，
  前端通用页面（ReportQuery.vue）无需任何改动即可展示查询表单与表格。

每个报表配置字段：
  name / name_en : 中英文名称
  tip / tip_en   : 页面提示（中英文）
  ready          : 是否已配置 SQL（False 时查询返回空并提示）
  sql            : 数据查询 SQL，必须包含 {where} 占位符（可为空字符串）
                   例: "SELECT sku, qty FROM bidb.xxx WHERE 1=1 {where} ORDER BY sku"
  filters        : 查询条件定义列表，每项：
                     key      前端参数名
                     label / label_en  中英文标签
                     type     text(模糊LIKE) / eq(精确=) / daterange(区间BETWEEN) / date(=)
                     column   对应 SQL 中的列名（填 SQL 后补齐）
  columns        : 表格列定义列表，每项：
                     prop     返回数据字段名
                     label / label_en  中英文列名
                     width    列宽(px)，可选
                     align    left/center/right，可选
                     fmt      amount(千分位) / int / none，可选

分页与总数：统一将 sql 包一层子查询，用 LIMIT/OFFSET 分页、COUNT(*) 计数，
因此配置里无需单独写 count_sql。
"""
import logging
import time
from typing import Any, Dict, List, Tuple

from app.core.database import fetch_all, fetch_one

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# 名称映射（机构 / 品牌 / 类别）：用于给库存明细补充名称
#   品类(3位) / 大类(5位) / 中类(7位) / 小类(9位)，按 catid 前缀取类别名称
# ---------------------------------------------------------------------------
_NAME_MAP_CACHE: Dict[str, Any] = {"ts": 0.0, "brand": {}, "category": {}}
_SHOP_NAME_CACHE: Dict[str, Any] = {"ts": 0.0, "map": {}}
_PLACE_NAME_CACHE: Dict[str, Any] = {"ts": 0.0, "map": {}}
NAME_MAP_TTL = 300  # 5 分钟


def _load_name_maps() -> Tuple[Dict[str, str], Dict[str, str]]:
    """加载 brandid->品牌名、categoryid->类别名（按业务键去重，带缓存）。"""
    now = time.time()
    if _NAME_MAP_CACHE["brand"] and now - _NAME_MAP_CACHE["ts"] < NAME_MAP_TTL:
        return _NAME_MAP_CACHE["brand"], _NAME_MAP_CACHE["category"]

    brand: Dict[str, str] = {}
    category: Dict[str, str] = {}
    # 品牌
    try:
        rows = fetch_all(
            "SELECT brandid AS c, brandname AS n FROM mdmbasedb.brand "
            "WHERE dbsplitcode = '1' AND `id` IN "
            "(SELECT MIN(`id`) FROM mdmbasedb.brand WHERE dbsplitcode = '1' GROUP BY brandid)"
        )
        for r in rows:
            brand[str(r.get("c") or "").strip()] = str(r.get("n") or "").strip()
    except Exception:
        logger.exception("加载品牌名称映射失败")

    # 类别
    try:
        rows = fetch_all(
            "SELECT categoryid AS c, categoryname AS n FROM mdmbasedb.category "
            "WHERE dbsplitcode = '1' AND `id` IN "
            "(SELECT MIN(`id`) FROM mdmbasedb.category WHERE dbsplitcode = '1' GROUP BY categoryid)"
        )
        for r in rows:
            category[str(r.get("c") or "").strip()] = str(r.get("n") or "").strip()
    except Exception:
        logger.exception("加载类别名称映射失败")

    _NAME_MAP_CACHE["ts"] = now
    _NAME_MAP_CACHE["brand"] = brand
    _NAME_MAP_CACHE["category"] = category
    return brand, category


def _load_shop_name_map() -> Dict[str, str]:
    """加载 shopid->机构名称映射（按业务键去重，带缓存）。"""
    now = time.time()
    if _SHOP_NAME_CACHE["map"] and now - _SHOP_NAME_CACHE["ts"] < NAME_MAP_TTL:
        return _SHOP_NAME_CACHE["map"]

    shop: Dict[str, str] = {}
    try:
        rows = fetch_all(
            "SELECT shopid AS c, shopname AS n FROM mdmbasedb.shop "
            "WHERE dbsplitcode = '1' AND `id` IN "
            "(SELECT MIN(`id`) FROM mdmbasedb.shop WHERE dbsplitcode = '1' GROUP BY shopid)"
        )
        for r in rows:
            shop[str(r.get("c") or "").strip()] = str(r.get("n") or "").strip()
    except Exception:
        logger.exception("加载机构名称映射失败")

    _SHOP_NAME_CACHE["ts"] = now
    _SHOP_NAME_CACHE["map"] = shop
    return shop


def _load_place_name_map() -> Dict[str, str]:
    """加载 placeid->存货地名称映射（仅配送中心机构，带缓存）。"""
    now = time.time()
    if _PLACE_NAME_CACHE["map"] and now - _PLACE_NAME_CACHE["ts"] < NAME_MAP_TTL:
        return _PLACE_NAME_CACHE["map"]

    place: Dict[str, str] = {}
    try:
        rows = fetch_all(
            "SELECT DISTINCT placeid AS c, placename AS n FROM mdmbasedb.place "
            "WHERE dbsplitcode = '1' "
            "AND shopid IN (SELECT shopid FROM mdmbasedb.shop WHERE SHOPTYPE = '22')"
        )
        for r in rows:
            place[str(r.get("c") or "").strip()] = str(r.get("n") or "").strip()
    except Exception:
        logger.exception("加载存货地名称映射失败")

    _PLACE_NAME_CACHE["ts"] = now
    _PLACE_NAME_CACHE["map"] = place
    return place


def enrich_inventory_rows(rows: List[Dict[str, Any]]) -> None:
    """给库存明细补充机构名称、存货地名称、品牌名称与四级类别名称（原地修改）。"""
    if not rows:
        return
    brand_map, cat_map = _load_name_maps()
    shop_map = _load_shop_name_map()
    place_map = _load_place_name_map()
    for r in rows:
        r["shopname"] = shop_map.get(str(r.get("shopid") or "").strip(), "")
        if "placeid" in r:
            r["placename"] = place_map.get(str(r.get("placeid") or "").strip(), "")
        r["brandname"] = brand_map.get(str(r.get("brandid") or "").strip(), "")
        cid = str(r.get("catid") or "").strip()
        r["cat_l1_name"] = cat_map.get(cid[:1], "") if len(cid) >= 1 else ""
        r["cat_l2_name"] = cat_map.get(cid[:3], "") if len(cid) >= 3 else ""
        r["cat_l3_name"] = cat_map.get(cid[:5], "") if len(cid) >= 5 else ""
        r["cat_l4_name"] = cat_map.get(cid[:7], "") if len(cid) >= 7 else ""
        r["cat_l5_name"] = cat_map.get(cid[:9], "") if len(cid) >= 9 else ""


def category_tree_by_prefix() -> List[Dict[str, Any]]:
    """
    类别五级树（按编码前缀）：一级分类(1位) → 品类(3位) → 大类(5位) → 中类(7位) → 小类(9位)。
    只保留长度恰好为 1/3/5/7/9 且在 mdmbasedb.category 中存在的编码，
    子节点通过其前缀挂到最近的上级（如 101 挂到 1，10101 挂到 101）。
    返回 [{key, code, name, level, children}]，按编码排序。
    """
    _, cat_map = _load_name_maps()
    levels = (1, 3, 5, 7, 9)
    nodes: Dict[str, Dict[str, Any]] = {}
    for code, name in cat_map.items():
        n = len(code)
        if n in levels and code.isdigit():
            nodes[code] = {
                "key": code,
                "code": code,
                "name": name or code,
                "level": n,
                "children": [],
            }
    roots: List[Dict[str, Any]] = []
    for code in sorted(nodes):
        node = nodes[code]
        n = node["level"]
        parent = ""
        if n > 1:
            # 3 位挂在 1 位一级分类下；5/7/9 位挂在其上两级编码下
            parent_len = 1 if n == 3 else n - 2
            candidate = code[:parent_len]
            if candidate in nodes:
                parent = candidate
        if parent:
            nodes[parent]["children"].append(node)
        else:
            roots.append(node)
    return roots


def brand_list() -> List[Dict[str, Any]]:
    """库存查询左侧品牌列表：按品牌编码排序，已按 brandid 去重。"""
    brand_map, _ = _load_name_maps()
    return [
        {"key": code, "code": code, "name": name or code}
        for code, name in sorted(brand_map.items())
    ]


# ---------------------------------------------------------------------------
# 在途库存查询 SQL（用户提供）
#   别名 a=expectinventorylist / g=goods，filters 直接复用这些别名
# ---------------------------------------------------------------------------
IN_TRANSIT_SQL = """
SELECT
    a.shopid,
    a.SHEETID,
    a.gdid,
    g.gdbarcode,
    g.gdname,
    a.placeid,
    a.sheettype,
    a.sheettypename,
    a.directflag,
    a.qty,
    a.directflag * a.qty AS total_qty,
    a.CREATOR,
    a.createtime
FROM imsdb.expectinventorylist a
LEFT JOIN mdmgoodsdb.goods g
    ON a.gdid = g.gdid AND a.entid = g.entid
{where}
ORDER BY a.createtime DESC, a.SHEETID
"""


# ---------------------------------------------------------------------------
# 库存查询新增 TAB SQL（用户提供）
#   第一页：按机构+商品汇总总库存
#   第二页：按机构+存货地+商品汇总库存
#   第三页：保留原有 INVENTORY_SQL 不变
#   别名统一用 base / dm，便于复用 filters 中的列名配置
# ---------------------------------------------------------------------------
INVENTORY_TOTAL_SQL = """
SELECT
    base.shopid,
    base.gdid,
    MAX(dm.gdname) AS gdname,
    MAX(dm.brandid) AS brandid,
    MAX(dm.catid) AS catid,
    SUM(base.qty) AS total_qty
FROM imsdb.shopstock base
INNER JOIN mdmgoodsdb.goods dm ON base.gdid = dm.gdid
{where}
GROUP BY base.shopid, base.gdid
ORDER BY base.shopid, base.gdid
"""

INVENTORY_PLACE_SQL = """
SELECT
    base.shopid,
    base.placeid,
    base.gdid,
    MAX(dm.gdname) AS gdname,
    MAX(dm.brandid) AS brandid,
    MAX(dm.catid) AS catid,
    SUM(base.qty) AS total_qty
FROM imsdb.shopstock base
INNER JOIN mdmgoodsdb.goods dm ON base.gdid = dm.gdid
{where}
GROUP BY base.shopid, base.placeid, base.gdid
ORDER BY base.shopid, base.placeid, base.gdid
"""


# ---------------------------------------------------------------------------
# 库存查询 SQL（用户提供，逻辑修正版）
#   预期库存 = 当前 + 预期入 - 预期出 - 预期批发
#   可用库存 = 当前 - 预期出 - 预期批发
#   总库存   = 当前 + 冻结
# {where} 占位符用于注入动态查询条件（见 _build_where）
# ---------------------------------------------------------------------------
INVENTORY_SQL = """
SELECT
    base.entid,
    base.shopid,
    base.gdid,
    base.current_stock,
    base.exp_trans_in,
    base.exp_trans_out,
    base.expect_wholesale,
    (base.current_stock + base.exp_trans_in - base.exp_trans_out - base.expect_wholesale) AS expect_stock,
    (base.current_stock - base.exp_trans_out - base.expect_wholesale) AS avail_stock,
    dm.brandid,
    dm.gdname,
    dm.gdbarcode,
    dm.skcnum AS SKC,
    dm.goodsspec,
    dm.unitname,
    dm3.price AS retail_price,
    dm.catid,
    IFNULL(ts3.hold_stock, 0) AS hold_stock,
    (base.current_stock + IFNULL(ts3.hold_stock, 0)) AS gross_stock,
    base.reserved_stock,
    dm.size
FROM (
    SELECT
        entid, shopid, gdid,
        SUM(current_stock) AS current_stock,
        SUM(reserved_stock) AS reserved_stock,
        SUM(total_exp_out) AS exp_trans_out,
        SUM(total_exp_in) AS exp_trans_in,
        SUM(expect_wholesale) AS expect_wholesale
    FROM (
        SELECT
            entid, shopid, gdid,
            CASE WHEN placeid = '000000' THEN qty ELSE 0 END AS current_stock,
            CASE WHEN placeid = '999999' THEN qty ELSE 0 END AS reserved_stock,
            0 AS total_exp_out,
            0 AS total_exp_in,
            0 AS expect_wholesale
        FROM imsdb.shopstock
        WHERE placeid IN ('000000', '999999')
        UNION ALL
        SELECT
            entid, shopid, gdid,
            0 AS current_stock,
            0 AS reserved_stock,
            (IFNULL(outretnote, 0) + IFNULL(outrationnote, 0) + IFNULL(outtrannote, 0) + IFNULL(outother, 0)) AS total_exp_out,
            (IFNULL(inpurask, 0) + IFNULL(inpurchase, 0) + IFNULL(inrationnote, 0) + IFNULL(intrannote, 0) + IFNULL(inration, 0) + IFNULL(intran, 0) + IFNULL(inother, 0)) AS total_exp_in,
            CASE WHEN outsale > 0 THEN 0 WHEN placeid = '999999' THEN 0 ELSE IFNULL(outsale, 0) END AS expect_wholesale
        FROM imsdb.expectinventory
        WHERE placeid IN ('000000', '999999')
    ) AS merged
    GROUP BY entid, shopid, gdid
) AS base
LEFT JOIN sync_mdmdb.goods dm
    ON base.gdid = dm.gdid AND dm.dbsplitcode = '1'
LEFT JOIN (
    SELECT gdid, shopgrpid, MAX(price) AS price
    FROM sync_mdmdb.goodsprice
    WHERE dbsplitcode = '1'
    GROUP BY gdid, shopgrpid
) dm3
    ON base.gdid = dm3.gdid AND base.shopid = dm3.shopgrpid
LEFT JOIN (
    SELECT shopid, gdid, SUM(qty) AS hold_stock
    FROM imsdb.shopstock
    WHERE placeid = '888888' AND entid = 1
    GROUP BY shopid, gdid
) ts3
    ON base.gdid = ts3.gdid AND base.shopid = ts3.shopid
{where}
ORDER BY base.shopid, base.gdid
"""


# ---------------------------------------------------------------------------
# 库存三级账查询（用户提供 SQL）
#   记账明细主表 ims_jxcgoodslist + 商品主数据，按机构/存货地/商品记录出入库流水
#   - entid / dbsplitcode 是固定过滤，放 static_clauses，避免前端传入
#   - 合计只对数量、结存数量求和（金额/币种等非数值列不参与）
# ---------------------------------------------------------------------------
INVENTORY_LEDGER_SQL = """
SELECT
    t1.accdate,
    t1.shopid,
    t1.placeid,
    t1.gdid,
    t2.gdname,
    t1.categoryid,
    t1.brandid,
    t1.venderid,
    t1.directflag,
    t1.qty,
    t1.closeqty,
    t1.shoptype,
    t1.snote,
    t1.instkno,
    t1.stime,
    t1.acccurrency
FROM imsdb.ims_jxcgoodslist t1
INNER JOIN mdmgoodsdb.goods t2
    ON t1.gdid = t2.gdid AND t2.dbsplitcode = '1'
{where}
ORDER BY t1.accdate DESC, t1.stime DESC, t1.instkno
"""


# ---------------------------------------------------------------------------
# 库存查询 TAB 列定义：机构/商品/品牌/类别名称在所有 TAB 中保持一致
# ---------------------------------------------------------------------------
def _inv_common_columns() -> List[Dict[str, Any]]:
    return [
        {"prop": "shopid", "label": "机构编码", "label_en": "Shop ID", "width": 110},
        {"prop": "shopname", "label": "机构名称", "label_en": "Shop Name", "width": 150},
        {"prop": "gdid", "label": "商品编码", "label_en": "Product Code", "width": 120},
        {"prop": "gdname", "label": "商品名称", "label_en": "Product Name", "width": 180},
        {"prop": "brandid", "label": "品牌编码", "label_en": "Brand Code", "width": 120},
        {"prop": "brandname", "label": "品牌名称", "label_en": "Brand Name", "width": 130},
        {"prop": "catid", "label": "类别编码", "label_en": "Category Code", "width": 110},
        {"prop": "cat_l1_name", "label": "一级分类", "label_en": "Category L1", "width": 110},
        {"prop": "cat_l2_name", "label": "品类", "label_en": "Category L2", "width": 110},
        {"prop": "cat_l3_name", "label": "大类", "label_en": "Category L3", "width": 110},
        {"prop": "cat_l4_name", "label": "中类", "label_en": "Category L4", "width": 110},
        {"prop": "cat_l5_name", "label": "小类", "label_en": "Category L5", "width": 110},
    ]


INVENTORY_QTY_COLUMN: Dict[str, Any] = {
    "prop": "total_qty", "label": "库存数量", "label_en": "Stock Qty",
    "width": 110, "align": "right", "fmt": "int",
}
INVENTORY_TOTAL_COLUMNS: List[Dict[str, Any]] = _inv_common_columns() + [INVENTORY_QTY_COLUMN]
INVENTORY_PLACE_COLUMNS: List[Dict[str, Any]] = (
    _inv_common_columns()[:2]
    + [
        {"prop": "placeid", "label": "存货地编码", "label_en": "Place ID", "width": 110},
        {"prop": "placename", "label": "存货地名称", "label_en": "Place Name", "width": 130},
    ]
    + _inv_common_columns()[2:]
    + [INVENTORY_QTY_COLUMN]
)


# ---------------------------------------------------------------------------
# 报表配置（SQL 由用户提供后填入，详见文件头说明）
# ---------------------------------------------------------------------------
REPORT_DEFS: Dict[str, Dict[str, Any]] = {
    "inventory": {
        "name": "库存查询", "name_en": "Inventory Query",
        "tip": "按机构、商品、品牌、类别查询当前库存与预期库存。",
        "tip_en": "Query current & expected stock by shop, product, brand and category.",
        "ready": True, "sql": INVENTORY_SQL,
        # 左侧类别树点击节点时传入 cat_prefix（编码前缀），含子孙过滤：
        # 生成 dm.catid LIKE 'prefix%'；不在可见查询条件中展示。
        "prefix_filter": {"param": "cat_prefix", "column": "dm.catid"},
        "filters": [
            {"key": "shopids", "label": "机构", "label_en": "Shop",
             "type": "dict", "column": "base.shopid", "dict": "shop"},
            # 商品编码（含条码）与商品名称拆成两个独立输入，互不干扰
            {"key": "gdid", "label": "商品编码", "label_en": "Product Code",
             "type": "text_multi", "column": "base.gdid", "columns": ["base.gdid", "dm.gdbarcode"]},
            {"key": "gdname", "label": "商品名称", "label_en": "Product Name",
             "type": "text", "column": "dm.gdname"},
            # 品牌/类别改由左侧品牌列表与类别树选择，不再出现在查询表单中。
            # visible=False 只影响前端展示，_build_where 仍会按参数生成过滤条件。
            {"key": "placeids", "label": "存货地", "label_en": "Storage Location",
             "type": "dict", "column": "base.placeid", "dict": "place",
             # 三个 TAB 的 base 别名都有 shopid/gdid；用 EXISTS 兼容无 placeid 的明细 TAB
             "exists": {
                 "table": "imsdb.shopstock", "alias": "ps",
                 "join": {"shopid": "base.shopid", "gdid": "base.gdid"},
                 "column": "placeid",
             }},
            # 品牌/类别改由左侧品牌列表与类别树选择，不再出现在查询表单中。
            # visible=False 只影响前端展示，_build_where 仍会按参数生成过滤条件。
            {"key": "brandid", "label": "品牌", "label_en": "Brand",
             "type": "select", "column": "dm.brandid", "dict": "brand", "visible": False},
        ],
        # 三个 TAB：第一页总库存、第二页各存货地库存、第三页保留原库存明细
        "tabs": [
            {
                "key": "total", "label": "总库存", "label_en": "Total Stock",
                "sql": INVENTORY_TOTAL_SQL, "columns": INVENTORY_TOTAL_COLUMNS,
                "static_clauses": [
                    {"column": "dm.entid", "value": "1"},
                    {"column": "dm.dbsplitcode", "value": "1"},
                ],
            },
            {
                "key": "place", "label": "各存货地库存", "label_en": "Stock by Place",
                "sql": INVENTORY_PLACE_SQL, "columns": INVENTORY_PLACE_COLUMNS,
                "static_clauses": [
                    {"column": "dm.entid", "value": "1"},
                    {"column": "dm.dbsplitcode", "value": "1"},
                ],
            },
            # 明细 TAB 不指定 sql/columns，沿用本报表原有的 INVENTORY_SQL 与 columns
            {"key": "detail", "label": "库存明细", "label_en": "Stock Detail"},
        ],
        "columns": [
            {"prop": "shopid", "label": "机构编码", "label_en": "Shop ID", "width": 110},
            {"prop": "shopname", "label": "机构名称", "label_en": "Shop Name", "width": 150},
            {"prop": "gdid", "label": "商品编码", "label_en": "Product Code", "width": 120},
            {"prop": "gdname", "label": "商品名称", "label_en": "Product Name", "width": 180},
            {"prop": "brandid", "label": "品牌编码", "label_en": "Brand Code", "width": 120},
            {"prop": "brandname", "label": "品牌名称", "label_en": "Brand Name", "width": 130},
            {"prop": "catid", "label": "类别编码", "label_en": "Category Code", "width": 110},
            {"prop": "cat_l1_name", "label": "一级分类", "label_en": "Category L1", "width": 110},
            {"prop": "cat_l2_name", "label": "品类", "label_en": "Category L2", "width": 110},
            {"prop": "cat_l3_name", "label": "大类", "label_en": "Category L3", "width": 110},
            {"prop": "cat_l4_name", "label": "中类", "label_en": "Category L4", "width": 110},
            {"prop": "cat_l5_name", "label": "小类", "label_en": "Category L5", "width": 110},
            {"prop": "current_stock", "label": "当前库存", "label_en": "Current Stock", "width": 110, "align": "right", "fmt": "int"},
            {"prop": "reserved_stock", "label": "预留库存", "label_en": "Reserved Stock", "width": 110, "align": "right", "fmt": "int"},
            {"prop": "hold_stock", "label": "冻结库存", "label_en": "Hold Stock", "width": 110, "align": "right", "fmt": "int"},
            {"prop": "gross_stock", "label": "总库存", "label_en": "Gross Stock", "width": 110, "align": "right", "fmt": "int"},
            {"prop": "exp_trans_in", "label": "预期入库", "label_en": "Expected In", "width": 110, "align": "right", "fmt": "int"},
            {"prop": "exp_trans_out", "label": "预期出库", "label_en": "Expected Out", "width": 110, "align": "right", "fmt": "int"},
            {"prop": "expect_wholesale", "label": "预期批发", "label_en": "Expected Wholesale", "width": 110, "align": "right", "fmt": "int"},
            {"prop": "expect_stock", "label": "预期库存", "label_en": "Expected Stock", "width": 110, "align": "right", "fmt": "int"},
            {"prop": "avail_stock", "label": "可用库存", "label_en": "Available Stock", "width": 110, "align": "right", "fmt": "int"},
            {"prop": "retail_price", "label": "零售价", "label_en": "Retail Price", "width": 110, "align": "right", "fmt": "amount"},
            {"prop": "gdbarcode", "label": "商品条码", "label_en": "Barcode", "width": 120},
            {"prop": "SKC", "label": "SKC", "label_en": "SKC", "width": 80},
            {"prop": "goodsspec", "label": "规格", "label_en": "Specification", "width": 110},
            {"prop": "unitname", "label": "单位", "label_en": "Unit", "width": 80},
            {"prop": "size", "label": "尺码", "label_en": "Size", "width": 80},
        ],
    },
    "in-transit": {
        "name": "在途库存查询", "name_en": "In-transit Inventory",
        "tip": "查询已订货未到货的在途库存明细。",
        "tip_en": "Query in-transit inventory details.",
        "ready": True, "sql": IN_TRANSIT_SQL,
        "static_clauses": [{"column": "a.entid", "value": "1"}],
        "filters": [
            {"key": "shopids", "label": "机构", "label_en": "Shop",
             "type": "dict", "column": "a.shopid", "dict": "shop"},
            {"key": "sheetid", "label": "单据编号", "label_en": "Sheet ID",
             "type": "text", "column": "a.SHEETID"},
            {"key": "gdid", "label": "商品编码", "label_en": "Product Code",
             "type": "text", "column": "a.gdid"},
            {"key": "gdbarcode", "label": "商品条码", "label_en": "Barcode",
             "type": "text", "column": "g.gdbarcode"},
            {"key": "sheettype", "label": "单据类型", "label_en": "Sheet Type",
             "type": "select", "column": "a.sheettype", "dict": "in_transit_sheettype",
             "columns": ["a.sheettype", "a.sheettypename"]},
            # 创建日期区间：createtime 为 timestamp，结束日按 < 次日 处理避免丢当天数据
            {"key": "createtime", "label": "创建日期", "label_en": "Created Date",
             "type": "daterange", "column": "a.createtime", "timestamp": True},
        ],
        "columns": [
            {"prop": "shopid", "label": "机构编码", "label_en": "Shop ID", "width": 110},
            {"prop": "shopname", "label": "机构名称", "label_en": "Shop Name", "width": 160},
            {"prop": "SHEETID", "label": "单据编号", "label_en": "Sheet ID", "width": 150},
            {"prop": "gdid", "label": "商品编码", "label_en": "Product Code", "width": 120},
            {"prop": "gdbarcode", "label": "商品条码", "label_en": "Barcode", "width": 130},
            {"prop": "gdname", "label": "商品名称", "label_en": "Product Name", "width": 180},
            {"prop": "placeid", "label": "存货地编码", "label_en": "Place ID", "width": 110},
            {"prop": "placename", "label": "存货地名称", "label_en": "Place Name", "width": 130},
            {"prop": "sheettype", "label": "单据类型", "label_en": "Sheet Type", "width": 110},
            {"prop": "sheettypename", "label": "单据类型名称", "label_en": "Sheet Type Name", "width": 140},
            {"prop": "directflag", "label": "直发标志", "label_en": "Direct Flag", "width": 100},
            {"prop": "qty", "label": "数量", "label_en": "Qty", "width": 110, "align": "right", "fmt": "int"},
            {"prop": "total_qty", "label": "总数量", "label_en": "Total Qty", "width": 110, "align": "right", "fmt": "int"},
            {"prop": "CREATOR", "label": "创建人", "label_en": "Creator", "width": 100},
            # fmt=date：只显示日期部分（YYYY-MM-DD），与订货单查询的验收日期展示口径一致
            {"prop": "createtime", "label": "创建日期", "label_en": "Created Date", "width": 110,
             "align": "center", "fmt": "date"},
        ],
        # 表格下方汇总：对全部匹配记录求和（不只是当前页）
        "summary": [
            {"prop": "qty", "label": "数量合计", "label_en": "Total Qty", "fmt": "int"},
            {"prop": "total_qty", "label": "总数量合计", "label_en": "Total Total Qty", "fmt": "int"},
        ],
    },
    "inventory-ledger": {
        "name": "库存三级账查询", "name_en": "Inventory Ledger",
        "tip": "查询库存三级账明细。",
        "tip_en": "Query inventory ledger details.",
        "ready": True, "sql": INVENTORY_LEDGER_SQL,
        # entid 固定为 1（单机构库），不下发给前端
        "static_clauses": [{"column": "t1.entid", "value": "1"}],
        "filters": [
            # 记账日期：accdate 为纯日期列（无时间部分），用 <= 结束日即可
            {"key": "accdate", "label": "记账日期", "label_en": "Accounting Date",
             "type": "daterange", "column": "t1.accdate"},
            {"key": "shopids", "label": "机构", "label_en": "Shop",
             "type": "dict", "column": "t1.shopid", "dict": "shop"},
            {"key": "gdid", "label": "商品编码", "label_en": "Product Code",
             "type": "text", "column": "t1.gdid"},
            {"key": "instkno", "label": "入库单号", "label_en": "Inbound No.",
             "type": "text", "column": "t1.instkno"},
        ],
        "columns": [
            {"prop": "accdate", "label": "记账日期", "label_en": "Accounting Date",
             "width": 110, "align": "center", "fmt": "date"},
            {"prop": "shopid", "label": "机构编码", "label_en": "Shop ID", "width": 100},
            {"prop": "shopname", "label": "机构名称", "label_en": "Shop Name", "width": 160},
            {"prop": "placeid", "label": "存货地", "label_en": "Place ID", "width": 100},
            {"prop": "gdid", "label": "商品编码", "label_en": "Product Code", "width": 120},
            {"prop": "gdname", "label": "商品名称", "label_en": "Product Name", "width": 200},
            {"prop": "categoryid", "label": "类别", "label_en": "Category", "width": 110},
            {"prop": "brandid", "label": "品牌", "label_en": "Brand", "width": 100},
            {"prop": "venderid", "label": "供应商", "label_en": "Supplier", "width": 110},
            {"prop": "directflag", "label": "直发标志", "label_en": "Direct Flag", "width": 100},
            {"prop": "qty", "label": "数量", "label_en": "Qty",
             "width": 110, "align": "right", "fmt": "qty"},
            {"prop": "closeqty", "label": "结存数量", "label_en": "Closing Qty",
             "width": 110, "align": "right", "fmt": "qty"},
            {"prop": "shoptype", "label": "机构业态", "label_en": "Shop Type", "width": 100},
            {"prop": "snote", "label": "备注", "label_en": "Remark", "width": 180},
            {"prop": "instkno", "label": "入库单号", "label_en": "Inbound No.", "width": 150},
            {"prop": "stime", "label": "入库时间", "label_en": "Inbound Time", "width": 160},
            {"prop": "acccurrency", "label": "结算币种", "label_en": "Currency", "width": 100},
        ],
        # 表格合计行：对全部匹配记录求和（不只是当前页）
        "summary": [
            {"prop": "qty", "label": "数量合计", "label_en": "Total Qty", "fmt": "qty"},
            {"prop": "closeqty", "label": "结存数量合计", "label_en": "Total Closing Qty", "fmt": "qty"},
        ],
    },
    "slow-moving": {
        "name": "呆滞库存查询", "name_en": "Slow-moving Inventory",
        "tip": "查询长期未动销的呆滞库存。SQL 待配置。",
        "tip_en": "Query slow-moving inventory. SQL pending.",
        "ready": False, "sql": "",
        "filters": [], "columns": [],
    },
    "category-inventory": {
        "name": "品类库存查询", "name_en": "Category Inventory",
        "tip": "按品类汇总查询库存。SQL 待配置。",
        "tip_en": "Query inventory by category. SQL pending.",
        "ready": False, "sql": "",
        "filters": [], "columns": [],
    },
    "purchase-order": {
        "name": "订货通知单查询", "name_en": "Purchase Order Query",
        "tip": "查询订货通知单。SQL 待配置。",
        "tip_en": "Query purchase orders. SQL pending.",
        "ready": False, "sql": "",
        "filters": [], "columns": [],
    },
    "container-acceptance": {
        "name": "集装箱验收查询", "name_en": "Container Acceptance",
        "tip": "查询集装箱验收记录。SQL 待配置。",
        "tip_en": "Query container acceptance records. SQL pending.",
        "ready": False, "sql": "",
        "filters": [], "columns": [],
    },
    "shipping-notice": {
        "name": "出货通知单查询", "name_en": "Shipping Notice",
        "tip": "查询出货通知单。SQL 待配置。",
        "tip_en": "Query shipping notices. SQL pending.",
        "ready": False, "sql": "",
        "filters": [], "columns": [],
    },
    "delivery-note": {
        "name": "配送单查询", "name_en": "Delivery Note",
        "tip": "查询配送单。SQL 待配置。",
        "tip_en": "Query delivery notes. SQL pending.",
        "ready": False, "sql": "",
        "filters": [], "columns": [],
    },
    "return-notice": {
        "name": "返配通知单查询", "name_en": "Return Notice",
        "tip": "查询返配通知单。SQL 待配置。",
        "tip_en": "Query return notices. SQL pending.",
        "ready": False, "sql": "",
        "filters": [], "columns": [],
    },
    "return-tracking": {
        "name": "返配通知单跟踪", "name_en": "Return Tracking",
        "tip": "跟踪返配通知单执行状态。SQL 待配置。",
        "tip_en": "Track return notice status. SQL pending.",
        "ready": False, "sql": "",
        "filters": [], "columns": [],
    },
    "product-tracking": {
        "name": "商品跟踪查询", "name_en": "Product Tracking",
        "tip": "按商品跟踪其流转记录。SQL 待配置。",
        "tip_en": "Track product movement. SQL pending.",
        "ready": False, "sql": "",
        "filters": [], "columns": [],
    },
}


def _localized(value: Dict[str, Any], key: str, lang: str) -> str:
    suffix = "_en" if lang == "enUS" else ""
    return value.get(key + suffix) or value.get(key, "")


def report_configs(lang: str = "zhCN") -> List[Dict[str, Any]]:
    """返回前端所需的报表配置（不含 SQL 与列名等内部细节）。"""
    items = []
    for code, defn in REPORT_DEFS.items():
        items.append({
            "code": code,
            "name": _localized(defn, "name", lang),
            "tip": _localized(defn, "tip", lang),
            "ready": bool(defn.get("ready")),
            "filters": [{
                "key": f.get("key"),
                "label": _localized(f, "label", lang),
                "type": f.get("type", "text"),
                "options": f.get("options", []),
                "dict": f.get("dict", ""),
            } for f in defn.get("filters", []) if f.get("visible", True)],
            "columns": [{
                "prop": c.get("prop"),
                "label": _localized(c, "label", lang),
                "width": c.get("width"),
                "align": c.get("align"),
                "fmt": c.get("fmt"),
            } for c in defn.get("columns", [])],
            "tabs": [{
                "key": t.get("key"),
                "label": _localized(t, "label", lang),
                "columns": [{
                    "prop": c.get("prop"),
                    "label": _localized(c, "label", lang),
                    "width": c.get("width"),
                    "align": c.get("align"),
                    "fmt": c.get("fmt"),
                } for c in (t.get("columns") or defn.get("columns", []))],
            } for t in defn.get("tabs", [])],
            # 表格下方汇总字段（值由查询接口返回，configs 只下发标签与格式）
            "summary": [{
                "prop": s.get("prop"),
                "label": _localized(s, "label", lang),
                "fmt": s.get("fmt"),
            } for s in defn.get("summary", [])],
        })
    return items


def _build_where(defn: Dict[str, Any], params: Dict[str, Any]) -> Tuple[str, list]:
    """根据 filters 定义与查询参数生成安全参数化的 WHERE 子句。"""
    clauses: List[str] = []
    values: list = []
    for f in defn.get("filters", []):
        key = f.get("key")
        col = f.get("column")
        if not key or not col:
            continue
        val = params.get(key)
        if val is None or val == "" or val == []:
            continue
        typ = f.get("type", "text")
        # 列名可能带别名前缀（base.shopid / dm.brandid），逐段加反引号
        safe_col = ".".join("`%s`" % part.replace("`", "") for part in str(col).split("."))
        if typ == "daterange":
            # 前端经 ?q=<JSON> 传参时，数组会被序列化成 JSON 字符串，
            # 必须解析回数组；否则整个字符串会被当成起始日期，条件形同虚设。
            import json as _json
            arr = val
            if isinstance(val, str):
                try:
                    arr = _json.loads(val)
                except (ValueError, TypeError):
                    arr = [val]
            if not isinstance(arr, list):
                arr = [arr]
            # timestamp 列：结束日期用 < 次日零点，否则会漏掉当天的数据
            # （例如创建时间 2026-12-03 09:05 不会满足 <= '2026-12-03'）
            is_ts = bool(f.get("timestamp"))
            if len(arr) > 0 and arr[0]:
                clauses.append(f"{safe_col} >= %s")
                values.append(arr[0])
            if len(arr) > 1 and arr[1]:
                if is_ts:
                    clauses.append(f"{safe_col} < DATE_ADD(%s, INTERVAL 1 DAY)")
                    values.append(arr[1])
                else:
                    clauses.append(f"{safe_col} <= %s")
                    values.append(arr[1])
        elif typ == "dict":
            # 多选字典：shopids 传 JSON 数组字符串或 list，生成 IN (...)
            import json as _json
            if isinstance(val, str):
                try:
                    arr = _json.loads(val)
                except (ValueError, TypeError):
                    arr = [val]
                if not isinstance(arr, list):
                    arr = [arr]
            elif isinstance(val, list):
                arr = val
            else:
                arr = [val]
            arr = [x for x in arr if x not in (None, "")]
            if arr:
                placeholders = ", ".join(["%s"] * len(arr))
                exists_spec = f.get("exists")
                if exists_spec:
                    # 例如存货地：三个 TAB 的 base 都有 shopid/gdid，用 EXISTS 兼容
                    alias = exists_spec.get("alias") or "x"
                    join_parts = []
                    for field, ref in (exists_spec.get("join") or {}).items():
                        join_parts.append(f"`{alias}`.`{field}` = {ref}")
                    ecol = ".".join(
                        "`%s`" % p.replace("`", "")
                        for p in str(exists_spec.get("column") or "").split(".")
                    )
                    cond = " AND ".join(join_parts + [f"{ecol} IN ({placeholders})"])
                    clauses.append(
                        f"EXISTS (SELECT 1 FROM {exists_spec.get('table')} `{alias}` WHERE {cond})"
                    )
                else:
                    clauses.append(f"{safe_col} IN ({placeholders})")
                values.extend(arr)
        elif typ == "text_multi":
            # 多列模糊：编码/名称/条码任一命中
            cols = f.get("columns") or [col]
            ors = []
            for c in cols:
                ors.append(".".join("`%s`" % p.replace("`", "") for p in str(c).split(".")) + " LIKE %s")
                values.append(f"%{val}%")
            clauses.append("(" + " OR ".join(ors) + ")")
        elif typ == "text":
            clauses.append(f"{safe_col} LIKE %s")
            values.append(f"%{val}%")
        else:  # eq / date / select
            clauses.append(f"{safe_col} = %s")
            values.append(val)
    # TAB 自带的固定过滤（例如新 TAB 的 dm.entid='1' / dbsplitcode='1'）
    for sc in defn.get("static_clauses", []):
        scol = ".".join(
            "`%s`" % p.replace("`", "") for p in str(sc.get("column") or "").split(".")
        )
        if scol:
            clauses.append(f"{scol} = %s")
            values.append(sc.get("value"))

    # 隐藏的前缀过滤（左侧类别树）：含子孙，如 123 → LIKE '123%'
    pf = defn.get("prefix_filter")
    if pf:
        pv = params.get(pf.get("param"))
        if pv not in (None, ""):
            pcol = ".".join("`%s`" % p.replace("`", "") for p in str(pf.get("column")).split("."))
            clauses.append(f"{pcol} LIKE %s")
            values.append(f"{str(pv).strip()}%")

    where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
    return where, values


def _resolve_sql(defn: Dict[str, Any], params: Dict[str, Any]) -> Tuple[str, list]:
    where, values = _build_where(defn, params)
    sql = (defn.get("sql") or "").strip()
    if "{where}" in sql:
        return sql.replace("{where}", where), values
    return sql + where, values


def _resolve_defn(code: str, tab: str = "") -> Dict[str, Any]:
    """按 TAB 覆盖 SQL / 列 / 固定条件；未指定 TAB 时用报表默认配置。"""
    defn = REPORT_DEFS.get(code)
    if not defn:
        raise ValueError("报表不存在: " + str(code))
    if not tab:
        return defn
    target = next((t for t in defn.get("tabs", []) if t.get("key") == tab), None)
    if target is None:
        raise ValueError("报表 TAB 不存在: " + str(tab))
    merged = dict(defn)
    for key in ("sql", "columns", "static_clauses"):
        if key in target:
            merged[key] = target[key]
    return merged


def enrich_transit_rows(rows: List[Dict[str, Any]]) -> None:
    """给在途库存明细补充机构名称与存货地名称（原地修改）。"""
    if not rows:
        return
    shop_map = _load_shop_name_map()
    place_map = _load_place_name_map()
    for r in rows:
        r["shopname"] = shop_map.get(str(r.get("shopid") or "").strip(), "")
        if "placeid" in r:
            r["placename"] = place_map.get(str(r.get("placeid") or "").strip(), "")


def _enrich_rows(code: str, rows: List[Dict[str, Any]]) -> None:
    """按报表类型补充展示用名称字段。"""
    if code == "inventory":
        enrich_inventory_rows(rows)
    elif code == "in-transit":
        enrich_transit_rows(rows)
    elif code == "inventory-ledger":
        # SQL 里只有 shopid，机构名称按映射补齐（与在途库存同一套缓存）
        if rows:
            shop_map = _load_shop_name_map()
            for r in rows:
                r["shopname"] = shop_map.get(str(r.get("shopid") or "").strip(), "")


def _summary_of(defn: Dict[str, Any], sql: str, values: list) -> List[Dict[str, Any]]:
    """对全部匹配记录聚合求和（不只是当前页），返回 [{prop, label, value}]。

    仅当报表配置了 summary 时生效；SQL 为空或无汇总字段时返回 []。
    """
    specs = defn.get("summary") or []
    if not specs:
        return []
    parts = []
    for s in specs:
        prop = str(s.get("prop") or "")
        if not prop:
            continue
        # 聚合字段来自子查询列名，加反引号避免关键字冲突
        col = "`%s`" % prop.replace("`", "")
        parts.append(f"IFNULL(SUM({col}), 0) AS `{prop.replace('`', '')}`")
    if not parts:
        return []
    try:
        row = fetch_one(
            "SELECT %s FROM (%s) AS ts" % (", ".join(parts), sql.rstrip().rstrip(";")),
            tuple(values),
        ) or {}
    except Exception:
        logger.exception("报表汇总查询失败")
        return []
    return [
        {
            "prop": s.get("prop"),
            "label": s.get("label"),
            "label_en": s.get("label_en"),
            "fmt": s.get("fmt"),
            "value": row.get(s.get("prop")),
        }
        for s in specs
        if s.get("prop")
    ]


def query(code: str, params: Dict[str, Any], page: int = 1, page_size: int = 50, tab: str = "") -> Dict[str, Any]:
    """分页查询报表数据。SQL 未配置时返回空数据（ready=False 由前端提示）。"""
    defn = _resolve_defn(code, tab)
    if not defn.get("ready") or not (defn.get("sql") or "").strip():
        return {"items": [], "total": 0, "ready": False, "summary": []}

    sql, values = _resolve_sql(defn, params)
    base_sql = "SELECT * FROM (%s) AS t" % sql.rstrip().rstrip(";")
    total_row = fetch_one("SELECT COUNT(*) AS cnt FROM (%s) AS tc" % sql.rstrip().rstrip(";"), tuple(values))
    total = int(total_row.get("cnt") or 0) if total_row else 0
    page = max(1, int(page))
    page_size = max(1, min(500, int(page_size)))
    rows = fetch_all(base_sql + " LIMIT %s OFFSET %s", tuple(values) + (page_size, (page - 1) * page_size))
    _enrich_rows(code, rows)
    return {
        "items": rows,
        "total": total,
        "ready": True,
        "summary": _summary_of(defn, sql, values),
    }


def query_all(code: str, params: Dict[str, Any], page: int = 1, page_size: int = 50) -> Dict[str, Any]:
    """一次返回报表所有 TAB 的首页数据，避免切换 TAB 自动查询。"""
    defn = REPORT_DEFS.get(code)
    if not defn:
        raise ValueError("报表不存在: " + str(code))
    if not defn.get("tabs"):
        return {code: query(code, params, page, page_size)}
    return {
        t["key"]: query(code, params, page, page_size, t["key"])
        for t in defn["tabs"]
    }


def export_rows(code: str, params: Dict[str, Any], tab: str = "") -> List[Dict[str, Any]]:
    """导出全部数据（不分页）。"""
    defn = _resolve_defn(code, tab)
    if not defn.get("ready") or not (defn.get("sql") or "").strip():
        return []
    sql, values = _resolve_sql(defn, params)
    rows = fetch_all(sql, tuple(values))
    _enrich_rows(code, rows)
    return rows


# ---------------------------------------------------------------------------
# 报表字典：供 SHOPID 等弹窗多选 / 下拉使用（只读）
# ---------------------------------------------------------------------------
# kind -> (表, 编码列, 名称列)；全部按主库拆分 dbsplitcode='1'
REPORT_DICTS: Dict[str, Tuple[str, str, str]] = {
    "shop": ("mdmbasedb.shop", "shopid", "shopname"),
    "brand": ("mdmbasedb.brand", "brandid", "brandname"),
    "category": ("mdmbasedb.category", "categoryid", "categoryname"),
    # 存货地：仅配送中心机构（SHOPTYPE='22'），按 placeid 去重
    "place": ("mdmbasedb.place", "placeid", "placename"),
}
REPORT_DICT_EXTRA_WHERE: Dict[str, str] = {
    "place": " AND shopid IN (SELECT shopid FROM mdmbasedb.shop WHERE SHOPTYPE = '22')",
}
# 值列表类字典（GLSDB.LOOKUPITEM）：kind -> (LOOKUPID 列表, 名称来源)
#   "source"：直接取 LOOKUPITEM.lookup（字典值）；
#   "table" ：编码限定为业务表实际出现的值，名称优先用业务表名称列，字典值兜底。
REPORT_LOOKUP_DICTS: Dict[str, Tuple[Tuple[str, ...], str]] = {
    # 记账单据类型（独立字典，当前未挂到报表条件上）
    "accsheettype": (("ACCSHEETTYPE",), "source"),
    # 在途库存的单据类型：直接取 UISHEETTYPE15 值列表（用户指定），
    # 中文取 zh-CN、英文取 en-US，仅取 dbsplitcode='1' 的主库配置。
    "in_transit_sheettype": (("UISHEETTYPE15",), "source"),
}
# 报表语言 -> LOOKUPITEM.locale
DICT_LOCALE_BY_LANG: Dict[str, str] = {"zhCN": "zh-CN", "enUS": "en-US"}
# LOOKUPITEM 实际字段缓存（表结构在旧版本可能没有 dbsplitcode）
_LOOKUPITEM_COLUMNS: Any = None


def dict_items(
    kind: str, keyword: str = "", page: int = 1, page_size: int = 20, lang: str = "zhCN"
) -> Dict[str, Any]:
    """字典分页查询：编码/名称模糊匹配，返回 {items:[{code,name}], total}。"""
    lookup = REPORT_LOOKUP_DICTS.get(kind)
    if lookup:
        locale = DICT_LOCALE_BY_LANG.get(str(lang or "zhCN"), "zh-CN")
        return _lookup_dict_items(
            kind, lookup[0], locale, lookup[1], keyword, page, page_size
        )
    spec = REPORT_DICTS.get(kind)
    if not spec:
        raise ValueError("未知字典类型: " + str(kind))
    table, code_col, name_col = spec
    where = "`dbsplitcode` = '1'" + REPORT_DICT_EXTRA_WHERE.get(kind, "")
    args: list = []
    kw = str(keyword or "").strip()
    if kw:
        where += f" AND (`{code_col}` LIKE %s OR `{name_col}` LIKE %s)"
        args.extend([f"%{kw}%", f"%{kw}%"])
    distinct = "DISTINCT " if kind == "place" else ""
    base = f"SELECT {distinct}`{code_col}` AS code, `{name_col}` AS name FROM {table} WHERE {where}"
    total_row = fetch_one(f"SELECT COUNT(*) AS cnt FROM ({base}) AS dc", tuple(args))
    total = int(total_row.get("cnt") or 0) if total_row else 0
    page = max(1, int(page))
    page_size = max(1, min(500, int(page_size)))
    rows = fetch_all(
        base + " ORDER BY code LIMIT %s OFFSET %s",
        tuple(args) + (page_size, (page - 1) * page_size),
    )
    items = [
        {"code": str(r.get("code") or "").strip(), "name": str(r.get("name") or "").strip()}
        for r in rows
    ]
    return {"items": items, "total": total}


def _lookup_dict_items(
    kind: str, lookup_ids: Tuple[str, ...], locale: str, name_from: str = "source",
    keyword: str = "", page: int = 1, page_size: int = 20,
) -> Dict[str, Any]:
    """值列表字典（GLSDB.LOOKUPITEM）：fieldvalue 当编码，lookup 当名称。

    name_from="source"：直接取字典值；
    name_from="table" ：编码限定为业务表实际出现的值，名称优先用业务表名称列，
                        字典里没有的编码（如 402102）用表内名称补全。
    """
    ids = tuple(lookup_ids or ())
    id_ph = ", ".join(["%s"] * len(ids))
    where = f"`lookupid` IN ({id_ph}) AND `locale` = %s"
    args: list = [*ids, locale]
    if "dbsplitcode" in _lookupitem_columns():
        where += " AND `dbsplitcode` = '1'"
    src = REPORT_DICT_SOURCE_SQL.get(kind) if name_from == "table" else None
    if src:
        where += (
            f" AND `fieldvalue` IN (SELECT DISTINCT {src[1]} FROM {src[0]} WHERE {src[3]})"
        )
    kw = str(keyword or "").strip()
    if kw:
        where += " AND (`fieldvalue` LIKE %s OR `lookup` LIKE %s)"
        args.extend([f"%{kw}%", f"%{kw}%"])
    base = (
        "SELECT DISTINCT `fieldvalue` AS code, MAX(`lookup`) AS name"
        f" FROM GLSDB.LOOKUPITEM WHERE {where} GROUP BY `fieldvalue`"
    )
    if not src:
        total_row = fetch_one(f"SELECT COUNT(*) AS cnt FROM ({base}) AS dc", tuple(args))
        total = int(total_row.get("cnt") or 0) if total_row else 0
        page = max(1, int(page))
        page_size = max(1, min(500, int(page_size)))
        rows = fetch_all(
            base + " ORDER BY code LIMIT %s OFFSET %s",
            tuple(args) + (page_size, (page - 1) * page_size),
        )
        items = [
            {"code": str(r.get("code") or "").strip(), "name": str(r.get("name") or "").strip()}
            for r in rows
        ]
        for it in items:
            it["name"] = _clean_lookup_text(it["name"]) or it["code"]
        return {"items": items, "total": total}

    # table 模式：以业务表实际取值为准，再挂字典名称（字典值做英文/兜底）
    dict_rows = fetch_all(base, tuple(args))
    dict_names = {
        str(r.get("code") or "").strip(): _clean_lookup_text(r.get("name") or "")
        for r in dict_rows
    }
    src_table, code_expr, name_col, extra = src
    table_rows = fetch_all(
        f"SELECT {code_expr} AS code, MAX({name_col}) AS name FROM {src_table}"
        f" WHERE {extra} GROUP BY {code_expr} ORDER BY code"
    )
    table_names = {
        str(r.get("code") or "").strip(): _clean_lookup_text(r.get("name") or "")
        for r in table_rows
    }
    # 字典漏配的编码（如 402102）：按表名后缀找同类有字典名的编码，借用其名称
    for code, tname in table_names.items():
        if dict_names.get(code) or not tname:
            continue
        for other, oname in table_names.items():
            if other != code and dict_names.get(other) and oname and oname.endswith(tname):
                dict_names[code] = dict_names[other]
                break
    lk = kw.lower()
    items = []
    for r in table_rows:
        code = str(r.get("code") or "").strip()
        table_name = table_names.get(code, "")
        dict_name = dict_names.get(code, "")
        # 中文界面用表内中文名；英文界面有字典值就用字典值
        name = table_name if locale != "en-US" else (dict_name or table_name)
        name = name or code
        if lk and lk not in code.lower() and lk not in name.lower():
            continue
        items.append({"code": code, "name": name})
    return {"items": items, "total": len(items)}


def _clean_lookup_text(value: str) -> str:
    """去掉值列表里混入的零宽字符与首尾空白（部分字典名称带 \\u200c）。"""
    return str(value or "").replace("\u200c", "").strip()


def _lookupitem_columns() -> set:
    """探测 LOOKUPITEM 实际字段（缓存一次），不同版本表结构可能有差异。"""
    global _LOOKUPITEM_COLUMNS
    if _LOOKUPITEM_COLUMNS is None:
        try:
            rows = fetch_all("SHOW COLUMNS FROM GLSDB.LOOKUPITEM")
            _LOOKUPITEM_COLUMNS = {str(r.get("Field") or "").lower() for r in rows}
        except Exception:
            _LOOKUPITEM_COLUMNS = {"fieldvalue", "lookup", "lookupid", "locale"}
    return _LOOKUPITEM_COLUMNS
