"""报表字典：机构 / 品牌 / 类别 / 存货地 / 货主 / 值列表。"""
import logging
from typing import Any, Dict, List, Tuple

from app.core.database import fetch_all, fetch_one

logger = logging.getLogger(__name__)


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
    # 货主（WMS 仓主，编码 W01/W02…）：bmgoodsowner 是「货主-商品」明细表（8 万行），
    # 取货主列表必须去重；与 mdmbasedb.shop 的机构编码不是同一套，不可混用。
    "owner": ("iscemdmdb.bmgoodsowner", "ownerid", "ownername"),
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
    # place：同一 placeid 可能对应多机构，需去重
    # owner：bmgoodsowner 是货主-商品明细，同一货主重复数万行，必须去重
    distinct = "DISTINCT " if kind in ("place", "owner") else ""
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
