"""报表通用数据：名称映射缓存、类别树、品牌列表。"""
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
