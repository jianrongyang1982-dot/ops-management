"""
空运跟踪数据访问服务：录入、查询、编辑、删除。

业务表：transit_air_shipments（与海运 transit_containers 对应的空运票级表）。
字段按飞驼空运返回结构（build_air_view 的 summary）设计：
运单号 / 航司代码名称 / 货物件数重量体积 / 状态 / 直达 / 起运地目的地 / 预计起飞到达实际到达 /
当前状态 / 详情链接 / 备注，并沿用海运的审计字段（creator/createtime/modifier/modifytime/dbsplitcode/flag）。

建表脚本：deploy/sql/bidb_transit_air_shipment.sql（需用户手工执行）。
表不存在时本模块的写操作会报错，查询接口会抛出可读错误由路由映射为 503。
"""
import logging
import time
from datetime import date, datetime
from typing import Any, Dict, List, Optional, Tuple

from app.core.database import fetch_all, fetch_one, execute, pool

logger = logging.getLogger(__name__)

TABLE = "transit_air_shipments"

# 列缓存：带 TTL 的懒加载。
# 重要：建表脚本由用户手工执行，后端进程可能在表创建之前就已启动；
# 若在模块导入时一次性快照列集合，之后建表不会刷新缓存，
# 会导致 has_col() 全部返回 False、build_insert 漏掉 business_number 等必填列，
# 从而出现「Field 'business_number' doesn't have a default value」。
_COL_CACHE: Dict[str, Any] = {"cols": set(), "ts": 0.0}
_COL_TTL = 60.0  # 秒；新增列后最多 60 秒内生效，也可调用 refresh_columns() 立即刷新


def _table_columns() -> set:
    try:
        return {r["Field"] for r in fetch_all(f"SHOW COLUMNS FROM {TABLE}")}
    except Exception:
        return set()


def _columns(force: bool = False) -> set:
    now = time.time()
    if force or not _COL_CACHE["cols"] or (now - _COL_CACHE["ts"]) > _COL_TTL:
        cols = _table_columns()
        if cols:
            _COL_CACHE["cols"] = cols
            _COL_CACHE["ts"] = now
    return _COL_CACHE["cols"]


def refresh_columns() -> set:
    """强制刷新列缓存（建表/加列后可立即调用）。"""
    return _columns(force=True)


def has_col(name: str) -> bool:
    return name in _columns()


def _table_ready() -> bool:
    """表是否已创建（用于把「未执行建表脚本」翻译成可读错误）。"""
    return bool(_columns())


# 录入字段 -> 表字段
FIELD_MAP = {
    "sn": "sn",
    "business_number": "business_number",
    "carrier_code": "carrier_code",
    "carrier_name": "carrier_name",
    "cargo_pieces": "cargo_pieces",
    "cargo_weight": "cargo_weight",
    "cargo_volume": "cargo_volume",
    "status": "status",
    "is_direct": "is_direct",
    "origin_code": "origin_code",
    "origin_name": "origin_name",
    "dest_code": "dest_code",
    "dest_name": "dest_name",
    "etd": "etd",
    "eta": "eta",
    "ata": "ata",
    "current_status": "current_status",
    "url": "url",
    "remark": "remark",
}


def map_view_to_fields(view: Dict[str, Any]) -> Dict[str, Any]:
    """把飞驼空运查询结果（build_air_view 结构）映射为本表可回写字段。

    仅收集「有值」的字段；未取到的项不写入，避免把已有值清空。
    日期口径：
      - etd 优先取第一段航班的起飞时间，回退起运地 sta/eta；
      - eta 取最末航段「预计」到达时间，回退目的地 eta/sta；
      - ata 取最末航段「实际」到达时间，回退目的地 ata。
    """
    if not view:
        return {}
    summary = view.get("summary") or {}
    carrier = summary.get("carrier") or {}
    cargo = summary.get("cargo") or {}
    origin = summary.get("origin") or {}
    dest = summary.get("destination") or {}
    flights = view.get("flights") or []
    timeline = view.get("timeline") or []

    def d10(v: Any) -> Optional[str]:
        if not v:
            return None
        s = str(v).strip()
        return s[:10] if s else None

    fields: Dict[str, Any] = {}
    if summary.get("businessNumber"):
        fields["business_number"] = str(summary["businessNumber"]).strip()
    if carrier.get("code"):
        fields["carrier_code"] = carrier["code"]
    if carrier.get("name"):
        fields["carrier_name"] = carrier["name"]
    if cargo.get("pieces") is not None:
        fields["cargo_pieces"] = cargo["pieces"]
    if cargo.get("weight") is not None:
        fields["cargo_weight"] = cargo["weight"]
    if cargo.get("volume") is not None:
        fields["cargo_volume"] = cargo["volume"]
    if summary.get("status"):
        fields["status"] = summary["status"]
    if summary.get("direct") is not None:
        fields["is_direct"] = 1 if summary["direct"] else 0
    if summary.get("url"):
        fields["url"] = summary["url"]
    if origin.get("code"):
        fields["origin_code"] = origin["code"]
    if origin.get("name"):
        fields["origin_name"] = origin["name"]
    if dest.get("code"):
        fields["dest_code"] = dest["code"]
    if dest.get("name"):
        fields["dest_name"] = dest["name"]

    etd = eta = ata = None
    if flights:
        dep = (flights[0] or {}).get("dep") or {}
        etd = d10(dep.get("time"))
        arr = (flights[-1] or {}).get("arr") or {}
        if arr.get("esti"):
            eta = d10(arr.get("time"))
        else:
            ata = d10(arr.get("time"))
    if not etd:
        etd = d10(origin.get("sta") or origin.get("eta"))
    if not eta:
        eta = d10(dest.get("eta") or dest.get("sta"))
    if not ata:
        ata = d10(dest.get("ata"))
    if etd:
        fields["etd"] = etd
    if eta:
        fields["eta"] = eta
    if ata:
        fields["ata"] = ata

    if timeline:
        last = timeline[-1] or {}
        cur = last.get("labelCn") or last.get("desc") or ""
        if cur:
            fields["current_status"] = cur
    return fields


def _row_to_dict(row: Dict[str, Any]) -> Dict[str, Any]:
    if not row:
        return row
    out = dict(row)
    for k, v in list(out.items()):
        if isinstance(v, (datetime, date)):
            out[k] = v.strftime("%Y-%m-%d %H:%M:%S" if isinstance(v, datetime) else "%Y-%m-%d")
    return out


def next_sn() -> int:
    if not has_col("sn"):
        return 0
    row = fetch_one(f"SELECT COALESCE(MAX(sn), 0) AS max_sn FROM {TABLE}")
    return int((row or {}).get("max_sn") or 0) + 1


def exists_duplicate(business_number: str, exclude_id: int = 0) -> bool:
    """运单号唯一（同一 AWB 只保留一条）。"""
    if not business_number:
        return False
    row = fetch_one(
        f"SELECT id FROM {TABLE} WHERE business_number=%s AND id<>%s LIMIT 1",
        (business_number, exclude_id),
    )
    return row is not None


def build_insert(data: Dict[str, Any], creator: str) -> Tuple[str, tuple]:
    fields: List[str] = []
    values: List[str] = []
    params: List[Any] = []
    for key, col in FIELD_MAP.items():
        if key in data and data[key] is not None and has_col(col):
            fields.append(col)
            values.append("%s")
            params.append(data[key])
    fields += ["creator", "flag", "dbsplitcode"]
    values += ["%s", "%s", "%s"]
    params += [creator, 0, "1"]
    sql = f"INSERT INTO {TABLE} ({', '.join(fields)}) VALUES ({', '.join(values)})"
    return sql, tuple(params)


def build_update(data: Dict[str, Any], id: int, modifier: str = "") -> Tuple[str, tuple]:
    sets: List[str] = []
    params: List[Any] = []
    for key, col in FIELD_MAP.items():
        if key == "sn":
            continue  # 序号系统维护，编辑不改
        if key in data and data[key] is not None and has_col(col):
            sets.append(f"{col}=%s")
            params.append(data[key])
    if has_col("modifier"):
        sets.append("modifier=%s")
        params.append(modifier or "auto")
    if has_col("modifytime"):
        sets.append("modifytime=%s")
        params.append(datetime.now())
    if not sets:
        return "", ()
    params.append(id)
    return f"UPDATE {TABLE} SET {', '.join(sets)} WHERE id=%s", tuple(params)


def create_air_shipment(data: Dict[str, Any], creator: str) -> Dict[str, Any]:
    data = dict(data)
    if has_col("sn") and not data.get("sn"):
        data["sn"] = next_sn()
    sql, params = build_insert(data, creator)
    with pool.transaction() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            new_id = cur.lastrowid
        with conn.cursor() as cur:
            cur.execute(f"SELECT * FROM {TABLE} WHERE id=%s", (new_id,))
            row = cur.fetchone()
    return _row_to_dict(row)


def update_air_shipment(data: Dict[str, Any], id: int, modifier: str = "") -> Optional[Dict[str, Any]]:
    sql, params = build_update(data, id, modifier)
    if not sql:
        return get_air_shipment(id)
    execute(sql, params)
    return get_air_shipment(id)


def get_air_shipment(id: int) -> Optional[Dict[str, Any]]:
    return _row_to_dict(fetch_one(f"SELECT * FROM {TABLE} WHERE id=%s", (id,)))


def delete_air_shipment(id: int) -> bool:
    return execute(f"DELETE FROM {TABLE} WHERE id=%s", (id,)) > 0


def query_air_shipments(
    filters: Dict[str, Any], page: int = 1, page_size: int = 20
) -> Tuple[int, List[Dict[str, Any]]]:
    if not _table_ready():
        raise RuntimeError("空运跟踪数据表尚未创建，请先执行 deploy/sql/bidb_transit_air_shipment.sql")

    where: List[str] = []
    params: List[Any] = []

    def eq(col: str, val: Any):
        if val is not None and str(val).strip() != "":
            where.append(f"{col}=%s")
            params.append(val)

    def like(col: str, val: Any):
        if val and str(val).strip():
            where.append(f"{col} LIKE %s")
            params.append(f"%{str(val).strip()}%")

    eq("carrier_code", filters.get("carrier_code"))
    eq("status", filters.get("status"))
    eq("is_direct", filters.get("is_direct"))
    like("business_number", filters.get("business_number"))
    like("origin_name", filters.get("origin"))
    like("dest_name", filters.get("dest"))
    if filters.get("creator") and str(filters["creator"]).strip():
        where.append("creator LIKE %s")
        params.append(f"%{str(filters['creator']).strip()}%")
    if filters.get("eta_from"):
        where.append("eta>=%s")
        params.append(filters["eta_from"])
    if filters.get("eta_to"):
        where.append("eta<=%s")
        params.append(filters["eta_to"])

    where_sql = " AND ".join(where) if where else "1=1"
    total = int((fetch_one(f"SELECT COUNT(*) AS cnt FROM {TABLE} WHERE {where_sql}", tuple(params)) or {}).get("cnt") or 0)
    offset = (page - 1) * page_size
    rows = fetch_all(
        f"SELECT * FROM {TABLE} WHERE {where_sql} ORDER BY id DESC LIMIT %s OFFSET %s",
        tuple(params) + (page_size, offset),
    )
    return total, [_row_to_dict(r) for r in rows]
