# -*- coding: utf-8 -*-
"""
主数据查询公共底座
==================
各实体模块（shop / category / brand / goods / barcode / place）共用的：

  - 表白名单 TABLES、主库拆分码 DB_SPLIT_CODE
  - 表结构动态读取（SHOW COLUMNS）、统一列展示规则、虚拟列注入
  - WHERE 构造（关键词 / 编码名称分离 / JSON filters / 实体专属钩子）
  - 默认排序、业务键去重、datetime 统一序列化
  - 实体模块注册表与统一 dispatch（query / get_row / get_columns）

设计要点（沿用原 master_data_service 的约定）：
  1. 表结构通过 SHOW COLUMNS 动态读取，字段以数据库真实结构为准（不硬编码）。
  2. 表名走白名单映射，SQL 全部参数化，杜绝注入。
  3. 只有查询函数，没有任何写操作。
  4. 主数据统一只取主库拆分：dbsplitcode='1'。
  5. 列展示规则（全实体统一）：
       - 隐藏内部字段 id / entid
       - creator / createtime / modifier / modifytime 固定排在最后四列

拆分后的职责边界：
  - 本模块只放「跨实体通用」的逻辑，不放任何单个实体的业务规则。
  - 实体专属规则（隐藏字段、虚拟列、搜索参数、树节点过滤、去重键、行填充等）
    一律写在对应实体模块里，并在末尾调用 register_entity() 注册。
"""
from typing import Any, Callable, Dict, List, Optional, Tuple
import datetime
import json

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
HIDE_FIELDS_BY_ENTITY: Dict[str, set] = {}

# 虚拟列：查询时动态填充，不在真实表中
# anchor=插入位置的前一个字段；columns=要插入的列（field/label）
VIRTUAL_COLUMNS_BY_ENTITY: Dict[str, Dict[str, Any]] = {}

# 只显示日期（不带时分秒）的字段，按实体配置
DATE_ONLY_FIELDS_BY_ENTITY: Dict[str, set] = {}

# 固定排到最后的审计字段（按此顺序；表里缺失的补空列，保证所有档案结构一致）
TAIL_FIELDS = ["creator", "createtime", "modifier", "modifytime"]

# 字段前置重排：列出的字段按此顺序排到最前，其余保持数据库原顺序
FIELD_ORDER_BY_ENTITY: Dict[str, List[str]] = {}

# 字段插入到锚点字段之前（按实体）：{实体: {锚点字段: [字段1, 字段2, ...]}}
# 用于把指定字段聚拢到某锚点列的正前方，顺序按列表给定。
INSERT_BEFORE_BY_ENTITY: Dict[str, Dict[str, List[str]]] = {}

# 字段中文名（仅用于展示；未在表中的字段自动忽略，不影响动态列）
# 各实体模块在自身文件内追加自己的字段名，见各模块的 _LABELS。
FIELD_LABELS: Dict[str, str] = {}


# ---------------------------------------------------------------------------
# 字段中文名注册
# ---------------------------------------------------------------------------
def register_labels(labels: Dict[str, str]) -> None:
    """注册字段中文名。后注册覆盖先注册（各实体字段基本不重名）。"""
    for k, v in (labels or {}).items():
        FIELD_LABELS[str(k).lower()] = v


def _label(field: str) -> str:
    return FIELD_LABELS.get(field.lower(), field)


# ---------------------------------------------------------------------------
# 表结构读取与列展示规则
# ---------------------------------------------------------------------------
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

    # 指定字段插入到锚点字段之前（保持给定顺序）
    insert_rules = INSERT_BEFORE_BY_ENTITY.get(entity)
    if insert_rules:
        for anchor, fields in insert_rules.items():
            anchor_l = str(anchor).lower()
            if not any(c["field"].lower() == anchor_l for c in head):
                continue
            wanted = [str(f).lower() for f in (fields or [])]
            order_map = {w: i for i, w in enumerate(wanted)}
            moving = [c for c in head if c["field"].lower() in order_map]
            if not moving:
                continue
            moving.sort(key=lambda c: order_map.get(c["field"].lower(), len(wanted)))
            moving_ids = {id(c) for c in moving}
            remaining = [c for c in head if id(c) not in moving_ids]
            idx = next((i for i, c in enumerate(remaining) if c["field"].lower() == anchor_l), None)
            if idx is None:
                continue
            head = remaining[:idx] + moving + remaining[idx:]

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


def _find_field(cols: List[Dict[str, Any]], keywords: Tuple[str, ...]) -> Optional[str]:
    """在真实字段中按关键字顺序查找匹配字段（大小写不敏感）。"""
    for kw in keywords:
        for c in cols:
            if kw in c["field"].lower():
                return c["field"]
    return None


# ---------------------------------------------------------------------------
# WHERE 构造
# ---------------------------------------------------------------------------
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
LIKE_PARAM_FIELDS_BY_ENTITY: Dict[str, Dict[str, str]] = {}

# 树节点过滤配置：实体 -> (业务键字段, 层级路径字段)
# 点某节点时显示该节点及其所有子孙节点
TREE_NODE_FILTER: Dict[str, Tuple[str, str]] = {}

# 实体专属 WHERE 钩子：entity -> fn(params, field_names) -> (clauses, args)
# 用于门店（数据分块 + 门店树节点）、商品（类别树节点）等实体特有过滤。
_EXTRA_WHERE_HOOKS: Dict[str, Callable[[Dict[str, Any], set], Tuple[List[str], List[Any]]]] = {}


def register_where_hook(
    entity: str,
    fn: Callable[[Dict[str, Any], set], Tuple[List[str], List[Any]]],
) -> None:
    """注册实体专属 WHERE 钩子。fn(params, field_names) 返回 (子句列表, 参数列表)。"""
    _EXTRA_WHERE_HOOKS[entity] = fn


def _build_where(entity: str, params: Dict[str, Any], raw_cols: List[Dict[str, Any]]) -> Tuple[str, tuple]:
    """
    构造 WHERE。支持：
      - keyword：在所有可搜索字段上 OR LIKE（参数化）
      - filters：JSON 字符串 {字段: 值}，字段必须在真实列白名单内，值精确匹配
      - code_kw / name_kw：编码、名称分离搜索
      - 实体专属条件：由 register_where_hook 注册的钩子追加
        （如门店的 node_key/scope、商品的 cat_node）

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

    # 实体专属动态条件（门店数据分块 / 门店树 / 商品类别树 等）
    hook = _EXTRA_WHERE_HOOKS.get(entity)
    if hook:
        hc, ha = hook(params, field_names)
        clauses.extend(hc)
        args.extend(ha)

    # 类别等实体的通用树节点过滤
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

    # 额外模糊搜索（商品：子品牌 / 款号 / 款色号）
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
        if isinstance(raw_filters, str):
            try:
                raw_filters = json.loads(raw_filters)
            except (ValueError, TypeError):
                raw_filters = {}
        for k, v in (raw_filters or {}).items():
            if v in (None, ""):
                continue
            # condition 传入的精确匹配：字段名必须是真实列
            if k in field_names:
                clauses.append(f"`{k}` = %s")
                args.append(v)
            # condition 传入的模糊匹配：xxx__like 后缀
            elif k.endswith("__like"):
                fld = k[:-6]
                if fld in field_names:
                    clauses.append(f"`{fld}` LIKE %s")
                    args.append(f"%{v}%")

    # condition 传入的多值匹配（operation=in）
    in_map = params.get("_in") or {}
    for k, vals in in_map.items():
        if k not in field_names or not isinstance(vals, (list, tuple)) or not vals:
            continue
        clauses.append("`%s` IN (%s)" % (k, ", ".join(["%s"] * len(vals))))
        args.extend(list(vals))

    return (" AND ".join(clauses), tuple(args))


# ---------------------------------------------------------------------------
# condition 解析（POST JSON body 格式，对齐集团中台 /api/msc-gls/privatePara/search）
# ---------------------------------------------------------------------------
# 请求体：
#   { "pageNo": 1, "pageSize": 50,
#     "condition": [ { "field": "keyword", "operation": "eq", "value": "MMS" } ] }
#
# operation 语义：
#   eq      文本字段按模糊匹配（与原 keyword 语义一致）；非文本字段按精确匹配
#   like    显式模糊匹配
#   in      多值匹配（value 为数组）
#   tree    树节点过滤（转交实体自身的节点钩子处理）
#   exact   精确匹配
#
# field 允许两类：
#   1) 实体查询参数名（keyword / code_kw / name_kw / barcode_kw / greenlabel_kw /
#      style_no_kw / color_no_kw / cat_node / node_key / scope / filters）
#   2) 真实表字段名（自动转成 filters 的精确/模糊匹配）
#
# 未识别的 field 一律忽略，保证前端传错参数不会导致 500。

# condition 中可直接映射到查询参数名的字段（其余视为真实表字段）
CONDITION_PARAM_FIELDS = {
    "keyword", "code_kw", "name_kw", "barcode_kw", "greenlabel_kw",
    "style_no_kw", "color_no_kw", "cat_node", "node_key", "scope",
    # 门店按公司名称（payshop）过滤：值为 payshopid，由门店 where 钩子展开为 entname 别名集合
    "company",
}

# 树节点 / 作用域类参数：值原样转交实体 where 钩子
_TREE_PARAM_FIELDS = {"cat_node", "node_key", "scope"}


def _as_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    return str(value).strip()


def normalize_condition(body: Dict[str, Any]) -> Tuple[int, int, Dict[str, Any]]:
    """
    把 POST JSON body 规范化为 (page, page_size, params)。

    params 与旧版 GET 查询参数同构，因此 _build_where 无需改动。
    """
    body = body or {}
    try:
        page = max(1, int(body.get("pageNo") or body.get("page") or 1))
    except (TypeError, ValueError):
        page = 1
    try:
        page_size = min(500, max(1, int(body.get("pageSize") or body.get("page_size") or 50)))
    except (TypeError, ValueError):
        page_size = 50

    params: Dict[str, Any] = {}
    filters: Dict[str, Any] = {}
    conditions = body.get("condition")
    if isinstance(conditions, str):
        try:
            conditions = json.loads(conditions)
        except (ValueError, TypeError):
            conditions = []
    if not isinstance(conditions, list):
        conditions = []

    for cond in conditions:
        if not isinstance(cond, dict):
            continue
        field = _as_text(cond.get("field"))
        if not field:
            continue
        op = (_as_text(cond.get("operation")) or "eq").lower()
        value = cond.get("value")
        # 空值直接忽略，避免拼出 `field = ''` 的无效条件
        if value is None or (isinstance(value, str) and not value.strip()):
            continue
        if isinstance(value, list) and not value:
            continue

        # 树节点 / 作用域：原样转交实体钩子
        if field in _TREE_PARAM_FIELDS:
            params[field] = value
            continue

        # 语义化参数名（keyword / code_kw / name_kw ...）：值原样转交，
        # 模糊还是等值由实体 _build_where 决定，与旧 GET 查询行为完全一致。
        if field in CONDITION_PARAM_FIELDS:
            params[field] = value
            continue

        # 真实表字段：in -> IN 列表，like -> LIKE %v%，其余（eq/exact）-> 等值
        if op == "in" and isinstance(value, list):
            params.setdefault("_in", {})[field] = value
        elif op == "like":
            filters[field + "__like"] = value
        else:
            filters[field] = value

    if filters:
        params["filters"] = filters
    return page, page_size, params


# ---------------------------------------------------------------------------
# 排序与去重
# ---------------------------------------------------------------------------
# 默认排序字段（按业务编码升序，保证分页顺序稳定）
ORDER_FIELDS: Dict[str, List[str]] = {
    "shop": ["shopid"],
    "category": ["categoryid"],
    "brand": ["brandid"],
    "goods": ["gdcode"],
    "barcode": ["gdid", "gdbarid"],
    "place": ["placeid"],
}

# 业务键重复时用于去重：同一业务键只保留 id 最小的一条
# （category 表在 dbsplitcode='1' 下存在完全相同的重复记录，仅自增 id 不同）
DEDUP_KEY_BY_ENTITY: Dict[str, str] = {
    "category": "categoryid",
    "place": "placeid",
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


def _format_datetimes(rows: List[Dict[str, Any]]) -> None:
    """统一时间格式：datetime -> 'YYYY-MM-DD HH:MM:SS'，date -> 'YYYY-MM-DD'。
    避免 FastAPI 直接序列化 datetime 输出带 'T' 的 ISO 字符串。"""
    for r in rows:
        for k, v in list(r.items()):
            if isinstance(v, datetime.datetime):
                r[k] = v.strftime("%Y-%m-%d %H:%M:%S")
            elif isinstance(v, datetime.date):
                r[k] = v.strftime("%Y-%m-%d")


# ---------------------------------------------------------------------------
# 通用查询执行（各实体模块复用，避免重复写分页/去重/格式化逻辑）
# ---------------------------------------------------------------------------
# 实体 -> 查询后行补充钩子 fn(rows)，用于填充虚拟列（如商品的品类层级名称）
_ROW_FILLERS: Dict[str, Callable[[List[Dict[str, Any]]], None]] = {}


def register_row_filler(entity: str, fn: Callable[[List[Dict[str, Any]]], None]) -> None:
    """注册行补充钩子：查询出结果后对每行做额外填充（原地修改）。"""
    _ROW_FILLERS[entity] = fn


def _fill(entity: str, rows: List[Dict[str, Any]]) -> None:
    fn = _ROW_FILLERS.get(entity)
    if fn and rows:
        fn(rows)


def run_paged_query(
    table: str,
    cols: List[Dict[str, Any]],
    where: str,
    args: Tuple[Any, ...],
    order_sql: str,
    page: int,
    page_size: int,
    entity: Optional[str] = None,
    dedup_key: Optional[str] = None,
) -> Dict[str, Any]:
    """
    执行分页查询（含去重、行补充、datetime 格式化），返回统一结构。

    dedup_key 非空时表示按业务键去重：同一业务键只保留 id 最小的一条。
    （category 表在 dbsplitcode='1' 下存在仅自增 id 不同的重复记录）
    """
    where_sql = f" WHERE {where}" if where else ""
    page = max(1, int(page or 1))
    page_size = min(500, max(1, int(page_size or 50)))

    if dedup_key:
        # 同一业务键只保留 id 最小的一条；参数需重复一次（外层 WHERE + 内层子查询）
        dedup_cond = (
            f"`id` IN (SELECT MIN(`id`) FROM {table}{where_sql} GROUP BY `{dedup_key}`)"
        )
        full_where = f"{where_sql} AND {dedup_cond}" if where else f" WHERE {dedup_cond}"
        total_row = db.fetch_one(
            f"SELECT COUNT(*) AS n FROM "
            f"(SELECT 1 FROM {table}{where_sql} GROUP BY `{dedup_key}`) c",
            args,
        )
        total = int(total_row["n"]) if total_row else 0
        rows = db.fetch_all(
            f"SELECT * FROM {table}{full_where}{order_sql} LIMIT %s OFFSET %s",
            args + args + (page_size, (page - 1) * page_size),
        )
    else:
        total_row = db.fetch_one(f"SELECT COUNT(*) AS n FROM {table}{where_sql}", args)
        total = int(total_row["n"]) if total_row else 0
        rows = db.fetch_all(
            f"SELECT * FROM {table}{where_sql}{order_sql} LIMIT %s OFFSET %s",
            args + (page_size, (page - 1) * page_size),
        )

    if entity:
        _fill(entity, rows)
    _format_datetimes(rows)
    return {"columns": cols, "items": rows, "total": total, "page": page, "page_size": page_size}


def run_single_row(entity: str, pk_field: str, pk_value: Any) -> Optional[Dict[str, Any]]:
    """
    按主键字段取单条记录。字段名必须在真实表结构中，否则返回 None。
    主数据统一追加 dbsplitcode 过滤与实体专属固定过滤。
    """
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
    if row:
        _fill(entity, [row])
        _format_datetimes([row])
    return row


# ---------------------------------------------------------------------------
# 实体模块注册表与统一 dispatch
# ---------------------------------------------------------------------------
# entity -> {"module": 模块名, "query": fn, "get_row": fn}
_ENTITY_MODULES: Dict[str, Dict[str, Any]] = {}


def register_entity(
    entity: str,
    module: str,
    query_fn: Callable[..., Dict[str, Any]],
    row_fn: Optional[Callable[..., Optional[Dict[str, Any]]]] = None,
) -> None:
    """
    注册实体模块的实现。

    entity    : 逻辑实体名（同时必须是 TABLES 的 key）
    module    : 模块名，仅用于报错信息定位
    query_fn  : fn(params, page, page_size) -> {columns, items, total, page, page_size}
    row_fn    : fn(pk_field, pk_value) -> dict | None，缺省表示不支持详情查询
    """
    if entity not in TABLES:
        raise ValueError(f"注册失败：实体未在 TABLES 白名单中: {entity}")
    _ENTITY_MODULES[entity] = {"module": module, "query": query_fn, "get_row": row_fn}


def registered_entities() -> List[str]:
    """已注册实现的实体列表（调试用）。"""
    return sorted(_ENTITY_MODULES)


def _module_of(entity: str) -> Dict[str, Any]:
    mod = _ENTITY_MODULES.get(entity)
    if not mod:
        raise ValueError(f"未知主数据实体: {entity}")
    return mod


def query(entity: str, params: Dict[str, Any], page: int = 1, page_size: int = 50) -> Dict[str, Any]:
    """分页查询主数据 —— 按实体分发到各实体模块。"""
    return _module_of(entity)["query"](params, page, page_size)


def query_body(entity: str, body: Dict[str, Any]) -> Dict[str, Any]:
    """
    POST JSON body 查询（对齐集团中台 /api/msc-gls/privatePara/search 约定）。

    请求体：{pageNo, pageSize, condition: [{field, operation, value}]}
    返回：  {returncode: "0", data: {pageNo, pageSize, pageCount, total, pageData, columns}}
    """
    page, page_size, params = normalize_condition(body)
    result = query(entity, params, page, page_size)
    total = int(result.get("total") or 0)
    page_count = (total + page_size - 1) // page_size if page_size else 0
    return {
        "returncode": "0",
        "data": {
            "pageNo": result.get("page", page),
            "pageSize": result.get("page_size", page_size),
            "pageCount": page_count,
            "total": total,
            "pageData": result.get("items") or [],
            # columns 随结果一并返回，前端不再需要单独请求 /columns
            "columns": result.get("columns") or [],
        },
        "now": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }


def get_row(entity: str, pk_field: str, pk_value: Any) -> Optional[Dict[str, Any]]:
    """按主键字段取单条记录 —— 按实体分发到各实体模块。"""
    fn = _module_of(entity)["get_row"]
    if not fn:
        return None
    return fn(pk_field, pk_value)
