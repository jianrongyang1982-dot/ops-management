"""
MMS OTB 编制 · 数据访问

统一走 app.core.database.pool，表名白名单，避免任意 SQL 注入。
业务表均在 bidb 库，与既有 OTB 模块一致，使用 bidb.表名 全限定访问。
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, Iterable, List, Optional

from app.core.database import execute, fetch_all, fetch_one, insert

#: 业务表所在库（连接默认库是 ipcmdb，业务表在 bidb）
SCHEMA = "bidb"

TABLES = {
    "shop": "OTB_shop",
    "currency": "OTB_currencyExchangeRate",
    "tax": "OTB_country_tax",
    "fiscal": "OTB_business_fiscal_year",
    "owner": "OTB_category_owner",
    "plan": "OTB_merchandise_plan",
    "brand_season": "OTB_brand_season",
    "price_band": "OTB_category_price_band",
    "category_rule": "OTB_category_rule",
    "country_target": "OTB_country_sales_target",
    "shop_target": "OTB_shop_sales_target",
    "total_target": "OTB_total_sales_target",
    "sales_split": "OTB_sales_split",
    "sales_split_line": "OTB_sales_split_line",
    "sales_split_season": "OTB_sales_split_season",
    "sales_split_line_season": "OTB_sales_split_line_season",
    "purchase_split": "OTB_purchase_split",
    "purchase_split_line": "OTB_purchase_split_line",
    "purchase_split_season": "OTB_purchase_split_season",
    "purchase_split_line_season": "OTB_purchase_split_line_season",
    "category_plan": "OTB_category_plan",
    "param": "OTB_param_setting",
}

AUDIT_TABLE = f"{SCHEMA}.OTB_audit_log"


def table(key: str) -> str:
    if key not in TABLES:
        raise ValueError(f"未知数据表：{key}")
    return f"{SCHEMA}.{TABLES[key]}"


def list_rows(key: str, where: str = "1=1", params: tuple = (), order: str = "id", limit: int = 5000) -> List[Dict[str, Any]]:
    sql = f"SELECT * FROM {table(key)} WHERE {where} ORDER BY {order} LIMIT %s"
    return fetch_all(sql, tuple(params) + (limit,))


def get_row(key: str, row_id: int) -> Optional[Dict[str, Any]]:
    return fetch_one(f"SELECT * FROM {table(key)} WHERE id=%s", (row_id,))


def count_rows(key: str, where: str = "1=1", params: tuple = ()) -> int:
    """明细行数，用于「仅在无数据时允许从源表同步」的判定。"""
    row = fetch_one(f"SELECT COUNT(*) AS n FROM {table(key)} WHERE {where}", params)
    return int(row["n"]) if row else 0


def column_exists(key: str, column: str) -> bool:
    """判断业务表是否已存在某列（用于「按季确认」等增量列的前置兼容）。

    OceanBase 中表名/列名大小写可能归一为小写，故用 LOWER 比较。
    缺列时相关功能优雅降级，避免未执行升级脚本前触发 1054。
    """
    row = fetch_one(
        "SELECT COUNT(*) AS n FROM information_schema.COLUMNS "
        "WHERE TABLE_SCHEMA=%s AND LOWER(TABLE_NAME)=LOWER(%s) AND LOWER(COLUMN_NAME)=LOWER(%s)",
        (SCHEMA, TABLES[key], column),
    )
    return bool(row and int(row["n"]) > 0)


def normalize_tax_country(data: Dict[str, Any]) -> Dict[str, Any]:
    """税率表的 country 统一存国家编码，与 OTB_shop / 销售目标保持一致。

    历史初始化数据存的是名称（UAE / Oman / Bahrain），而销售目标传的是编码（01/03/04），
    两边对不上会导致税率回填失效，这里统一归一化为编码。
    """
    out = dict(data)
    raw = out.get("country")
    if raw is None or str(raw).strip() == "":
        return out
    code = str(raw).strip()
    from app.services.master_data import shop as _ms
    try:
        lookups = _ms.shop_lookups().get("country") or {}
    except Exception:
        return out
    if code in lookups:                       # 已经是编码
        out["country"] = code
        return out
    upper = code.upper()
    for c, name in lookups.items():           # 名称 → 编码（大小写不敏感）
        if str(name).strip().upper() == upper:
            out["country"] = c
            break
    return out


def find_one(key: str, where: str, params: tuple = ()) -> Optional[Dict[str, Any]]:
    return fetch_one(f"SELECT * FROM {table(key)} WHERE {where} LIMIT 1", params)


#: 含分库标识列的表（其余表无此列，不能写入）
SPLIT_TABLES = {"shop", "currency"}


def insert_row(key: str, data: Dict[str, Any]) -> int:
    # 分库标识对前端不可见，新增记录统一归属主库分片 1
    if key in SPLIT_TABLES and not data.get("dbsplitcode"):
        data = {**data, "dbsplitcode": "1"}
    # 仅 shop / currency 两张表的 createtime 无库级默认值，需程序写入，否则「引入时间」为空。
    # 其余表 createtime 有 DEFAULT CURRENT_TIMESTAMP，且明细表 OTB_sales_split_line /
    # OTB_purchase_split_line 根本没有 createtime 列；若统一注入会触发
    # 1054 Unknown column 'createtime'，导致「生成分解」写明细全部失败。
    if key in SPLIT_TABLES and "createtime" not in data:
        data = {**data, "createtime": datetime.now()}
    fields = [k for k, v in data.items() if v is not None]
    marks = ",".join(["%s"] * len(fields))
    sql = f"INSERT INTO {table(key)} ({','.join(fields)}) VALUES ({marks})"
    # 返回真实自增主键（insert() 用 lastrowid，而非 execute() 的受影响行数）
    return insert(sql, tuple(data[k] for k in fields))


def update_row(key: str, row_id: int, data: Dict[str, Any]) -> int:
    fields = [k for k, v in data.items() if v is not None and k != "id"]
    if not fields:
        return 0
    sets = ",".join([f"{k}=%s" for k in fields])
    return execute(f"UPDATE {table(key)} SET {sets} WHERE id=%s", tuple(data[k] for k in fields) + (row_id,))


def upsert_row(key: str, data: Dict[str, Any], unique_fields: Iterable[str]) -> int:
    fields = [k for k, v in data.items() if v is not None]
    marks = ",".join(["%s"] * len(fields))
    updates = ",".join([f"{k}=VALUES({k})" for k in fields if k not in unique_fields])
    sql = (
        f"INSERT INTO {table(key)} ({','.join(fields)}) VALUES ({marks}) "
        f"ON DUPLICATE KEY UPDATE {updates or 'id=LAST_INSERT_ID(id)'}"
    )
    return execute(sql, tuple(data[k] for k in fields))


def delete_row(key: str, row_id: int) -> int:
    return execute(f"DELETE FROM {table(key)} WHERE id=%s", (row_id,))


def delete_where(key: str, where: str, params: tuple = ()) -> int:
    """按条件批量删除（用于「类别价格带」按小类重建多价格带行等场景）。"""
    return execute(f"DELETE FROM {table(key)} WHERE {where}", params)


def clear_split_lines(key: str, split_id: int) -> int:
    """重建分解行前先清空该主表下的明细。"""
    return execute(f"DELETE FROM {table(key)} WHERE split_id=%s", (split_id,))


def audit(module: str, action: str, operator: str, record_id: int | None = None,
         cell_key: str = "", old_value: Any = "", new_value: Any = "",
         result: str = "success", reason: str = "") -> None:
    execute(
        f"INSERT INTO {AUDIT_TABLE} (module, record_id, action, cell_key, old_value, new_value, operator, result, reason, operated_at) "
        "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,NOW())",
        (module, record_id, action, cell_key, str(old_value or "")[:255], str(new_value or "")[:255],
         operator, result, reason[:255]),
    )


def audit_list(module: str | None = None, limit: int = 200) -> List[Dict[str, Any]]:
    if module:
        rows = fetch_all(
            f"SELECT * FROM {AUDIT_TABLE} WHERE module=%s ORDER BY id DESC LIMIT %s", (module, limit)
        )
    else:
        rows = fetch_all(f"SELECT * FROM {AUDIT_TABLE} ORDER BY id DESC LIMIT %s", (limit,))
    for row in rows:
        if isinstance(row.get("operated_at"), datetime):
            row["operated_at"] = row["operated_at"].isoformat()
    return rows


# ---------------------------------------------------------------------------
# 门店字典归一化
# ---------------------------------------------------------------------------
#: 门店上参与字典翻译的字段
SHOP_DICT_FIELDS = ("brand", "country", "city", "shoplevel", "shopclass", "shoptype", "shopstatus")

#: 名称 → 编码 反向索引缓存（{字段: {大写名称: 编码}}）
_REVERSE_CACHE: Dict[str, Dict[str, str]] = {}


def _reverse_index(field: str) -> Dict[str, str]:
    """
    构建「名称 → 编码」反查表。

    源表存在把名称直接写进编码字段的情况（如 country='BAHRAIN'、shopclass='A'），
    这里统一反查回编码，保证 OTB_shop 内同一维度只有一个取值。
    门店级别名称形如 `A[Experiential]`，同时登记去掉方括号描述后的短名。
    """
    if field in _REVERSE_CACHE:
        return _REVERSE_CACHE[field]

    from app.services.master_data import shop as master_shop

    try:
        lookups = master_shop.shop_lookups()
    except Exception:  # noqa: BLE001
        lookups = {}
    # 城市在源表叫 fax
    src = lookups.get(field) or (lookups.get("fax") if field == "city" else {}) or {}

    rev: Dict[str, str] = {}
    for code, name in src.items():
        text = str(name or "").strip()
        if not text:
            continue
        rev.setdefault(text.upper(), str(code))
        if "[" in text:
            rev.setdefault(text.split("[")[0].strip().upper(), str(code))
    _REVERSE_CACHE[field] = rev
    return rev


def normalize_shop_codes(payload: Dict[str, Any]) -> Dict[str, Any]:
    """把门店字典字段里的「名称」改写成「编码」，已是编码的原样保留。"""
    from app.services.master_data import shop as master_shop

    try:
        lookups = master_shop.shop_lookups()
    except Exception:  # noqa: BLE001
        return payload

    for field in SHOP_DICT_FIELDS:
        raw = payload.get(field)
        if raw is None:
            continue
        text = str(raw).strip()
        if not text:
            continue
        codes = lookups.get(field) or (lookups.get("fax") if field == "city" else {}) or {}
        if text in codes:  # 已经是编码
            continue
        hit = _reverse_index(field).get(text.upper())
        if hit:
            payload[field] = hit
    return payload


# ---------------------------------------------------------------------------
# 源表只读同步
# ---------------------------------------------------------------------------
def sync_shops(operator: str) -> int:
    rows = fetch_all(
        "SELECT id,shopid,shopname,shoplname,brand,openingtime,shoplevel,shopclass,shoptype,"
        "shopstatus,closetime,country,fax AS city,dbsplitcode,creator,createtime,modifier,modifytime "
        "FROM mdmbasedb.shop WHERE dbsplitcode='1'"
    )
    for row in rows:
        payload = {k: v for k, v in row.items() if k != "id"}
        normalize_shop_codes(payload)
        payload["sync_time"] = datetime.now()
        upsert_row("shop", payload, ["shopid"])
    audit("shop", "sync", operator, new_value=len(rows))
    return len(rows)


def sync_currency(operator: str) -> int:
    rows = fetch_all(
        "SELECT id,srccurrency,tarcurrency,exrate,dbsplitcode,creator,createtime,modifier,modifytime "
        "FROM mdmbasedb.currencyExchangeRate"
    )
    for row in rows:
        payload = {k: v for k, v in row.items() if k != "id"}
        payload["sync_time"] = datetime.now()
        upsert_row("currency", payload, ["srccurrency", "tarcurrency"])
    audit("currency", "sync", operator, new_value=len(rows))
    return len(rows)


def resolve_positions(usercode: str) -> List[Dict[str, Any]]:
    """主岗位解析：ucsdb.account → ent_account_dept_post(ismain=1) → ent_post。"""
    return fetch_all(
        "SELECT a.usercode, a.accountname, e.postcode, p.postname, e.ismain "
        "FROM ucsdb.account a "
        "LEFT JOIN ucsdb.ent_account_dept_post e ON e.usercode=a.usercode AND e.dbsplitcode='1' "
        "LEFT JOIN ucsdb.ent_post p ON p.postcode=e.postcode AND p.dbsplitcode='1' "
        "WHERE a.usercode=%s AND a.dbsplitcode='1' ORDER BY e.ismain DESC, a.id",
        (usercode,),
    )


def account_options(keyword: str = "", limit: int = 100) -> List[Dict[str, Any]]:
    return fetch_all(
        "SELECT usercode, accountname FROM ucsdb.account "
        "WHERE dbsplitcode='1' AND (usercode LIKE %s OR accountname LIKE %s) "
        "ORDER BY usercode LIMIT %s",
        (f"%{keyword}%", f"%{keyword}%", limit),
    )


def brand_master() -> List[Dict[str, Any]]:
    """品牌主数据：brandid(编码) + brandname(名称)，按品牌去重（同一 brandid 多分片取最小 id）。"""
    return fetch_all(
        "SELECT brandid, brandname FROM mdmbasedb.brand "
        "WHERE id IN (SELECT MIN(id) FROM mdmbasedb.brand WHERE dbsplitcode='1' GROUP BY brandid) "
        "ORDER BY brandid"
    )


def bu_brand_names(bu_code: str) -> List[str]:
    """某 BU 关联的品牌名列表（来自 bidb.bu_brand_rel）。"""
    if not bu_code:
        return []
    rows = fetch_all("SELECT brand_name FROM bidb.bu_brand_rel WHERE bu_code=%s", (bu_code,))
    return [str(r.get("brand_name") or "").strip() for r in rows if str(r.get("brand_name") or "").strip()]


def brand_categories(bu_code: str | None = None) -> List[Dict[str, Any]]:
    """读取既有品牌-品类关系（不新建配置表、不改原菜单）。"""
    if bu_code:
        return fetch_all(
            "SELECT r.categoryid, r.categoryname, r.category_note, r.is_primary, r.sort_no, r.brand_name "
            "FROM bidb.brand_category_rel r "
            "JOIN bidb.bu_brand_rel b ON b.brand_name=r.brand_name "
            "WHERE b.bu_code=%s ORDER BY r.sort_no, r.categoryid",
            (bu_code,),
        )
    return fetch_all(
        "SELECT categoryid, categoryname, category_note, is_primary, sort_no, brand_name "
        "FROM bidb.brand_category_rel ORDER BY sort_no, categoryid"
    )


def category_default_ratios(fiscal_year: str, bu_code: str | None = None) -> Dict[str, float]:
    """读取「品类」维护的**新品默认比例**（bidb.category_summary.new_ratio，% 0–100）。

    返回 {category_code: new_ratio}；同一品类多品牌行时取最后一条（品类内应一致）。
    列未升级（未执行 otb_category_new_ratio.sql）时返回空 dict，调用方按 30% 兜底。
    """
    try:
        ready = fetch_one(
            "SELECT COUNT(*) AS n FROM information_schema.COLUMNS "
            "WHERE TABLE_SCHEMA=%s AND LOWER(TABLE_NAME)=LOWER(%s) AND LOWER(COLUMN_NAME)=LOWER(%s)",
            (SCHEMA, "category_summary", "new_ratio"),
        )
        if not ready or int(ready["n"]) == 0:
            return {}
        where = "fiscal_year=%s"
        params: list = [fiscal_year]
        if bu_code:
            where += " AND bu_code=%s"
            params.append(bu_code)
        rows = fetch_all(
            f"SELECT category_code, new_ratio FROM {SCHEMA}.category_summary WHERE {where}",
            tuple(params),
        )
        out: Dict[str, float] = {}
        for r in rows:
            cc = str(r.get("category_code") or "").strip()
            if not cc:
                continue
            try:
                out[cc] = float(r.get("new_ratio"))
            except (TypeError, ValueError):
                continue
        return out
    except Exception:
        return {}


def bu_options() -> List[Dict[str, Any]]:
    try:
        return fetch_all("SELECT bu_code, bu_name, bu_name_en FROM bidb.bu_def WHERE status=1 ORDER BY bu_code")
    except Exception:
        return []
