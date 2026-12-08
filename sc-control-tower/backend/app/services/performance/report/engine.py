"""报表查询引擎：条件拼装、分页、汇总、导出。"""
import logging
from typing import Any, Dict, List, Tuple

from app.core.database import fetch_all, fetch_one

from .common import _load_place_name_map, _load_shop_name_map, enrich_inventory_rows
from .defs import REPORT_DEFS

logger = logging.getLogger(__name__)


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
