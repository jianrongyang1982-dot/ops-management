"""
集装箱数据访问服务：录入、查询、编辑、导入
"""
import logging
from datetime import date, datetime
from typing import Dict, List, Optional, Any, Tuple

from app.core.database import fetch_all, fetch_one, execute, pool
from app.core.ports import port_display_name

logger = logging.getLogger(__name__)

TABLE = "transit_containers"

def _table_columns() -> set:
    """动态读取表实际字段，兼容 sn/voyage 等字段是否存在"""
    try:
        return {r["Field"] for r in fetch_all(f"SHOW COLUMNS FROM {TABLE}")}
    except Exception:
        return set()

COLUMNS = _table_columns()

def has_col(name: str) -> bool:
    return name in COLUMNS

# 录入字段 -> 表字段（sn/voyage 视实际情况启用）
FIELD_MAP = {
    "sn": "sn",
    "brand": "brand",
    "wh": "wh",
    "forwarder": "forwarder",
    "cargotype": "cargotype",
    "bl": "bl",
    "ship_co": "ship_co",
    "ship_name": "ship_name",
    "container_no": "container_no",
    "warehousebinno": "warehousebinno",
    "pol": "pol",
    "pod": "pod",
    "load_date": "load_date",
    "eta": "eta",
    "remark": "remark",
}

# 计算列
PERIOD_SQL = "DATEDIFF(eta, load_date) AS period"
# 实际天数 = 提柜日期(stcsdate) - 装船日期(loaddate)
# 计划天数 = 计划到达(plandate) - 装船日期(loaddate)，plandate 为空时为 NULL（不计算）
DAYS_SQL = (
    "DATEDIFF(stcsdate, loaddate) AS actual_days, "
    "DATEDIFF(plandate, loaddate) AS plan_days"
)
# 状态只表达业务阶段：在途 / 待提柜 / 已到港 / 已完成。
# “延误”不再是状态值，而是独立维度 is_delay，可与任意状态组合查询。
STATUS_SQL = (
    "CASE "
    "WHEN acdate IS NOT NULL AND rcvedate IS NOT NULL THEN '已完成' "
    "WHEN acdate IS NOT NULL AND stcsdate IS NULL THEN '待提柜' "
    "WHEN acdate IS NOT NULL THEN '已到港' "
    "ELSE '在途' END AS status"
)
# 未到港且预计到港日已过 = 延误；到港后不再算延误
DELAY_COND = "acdate IS NULL AND eta IS NOT NULL AND eta<CURDATE()"
DELAY_FLAG_SQL = f"CASE WHEN {DELAY_COND} THEN 1 ELSE 0 END AS is_delay"
DELAY_SQL = (
    f"CASE WHEN {DELAY_COND} "
    "THEN DATEDIFF(CURDATE(), eta) ELSE 0 END AS delay_days"
)


def _row_to_dict(row: Dict[str, Any]) -> Dict[str, Any]:
    """序列化日期为字符串；pol 附带英文城市名 pol_name 供页面展示"""
    if not row:
        return row
    out = dict(row)
    for k, v in list(out.items()):
        if isinstance(v, (datetime, date)):
            out[k] = v.strftime("%Y-%m-%d %H:%M:%S" if isinstance(v, datetime) else "%Y-%m-%d")
    if out.get("pol"):
        out["pol_name"] = port_display_name(out["pol"])
    return out


def compute_period(load_date, eta) -> Optional[int]:
    if load_date and eta:
        try:
            ld = load_date.date() if isinstance(load_date, datetime) else load_date
            ed = eta.date() if isinstance(eta, datetime) else eta
            return (ed - ld).days
        except Exception:
            return None
    return None


def find_duplicate(brand: str, bl: Optional[str], container_no: str, exclude_id: int = 0) -> Optional[Dict[str, Any]]:
    """按 brand + bl + container_no 查找已存在记录（返回 id 与 cargotype）"""
    sql = (
        f"SELECT id, cargotype FROM {TABLE} WHERE brand=%s AND container_no=%s "
        "AND ((bl=%s) OR (bl IS NULL AND %s IS NULL)) AND id<>%s "
        "ORDER BY id LIMIT 1"
    )
    return fetch_one(sql, (brand, container_no, bl, bl, exclude_id))


def exists_duplicate(brand: str, bl: Optional[str], container_no: str, exclude_id: int = 0) -> bool:
    """去重：brand + bl + container_no"""
    return find_duplicate(brand, bl, container_no, exclude_id) is not None


def update_cargotype_only(id: int, cargotype: int) -> bool:
    """重复导入时只覆盖 cargotype，不改动其它业务字段与审计字段"""
    if not has_col("cargotype"):
        return False
    return execute(
        f"UPDATE {TABLE} SET cargotype=%s WHERE id=%s AND "
        "(cargotype<>%s OR cargotype IS NULL)",
        (cargotype, id, cargotype),
    ) > 0


def build_insert(data: Dict[str, Any], creator: str) -> Tuple[str, tuple]:
    """构建 INSERT SQL。creator 存 usercode，dbsplitcode 默认1，period 计算，flag 默认0"""
    fields = []
    values = []
    params = []
    for key, col in FIELD_MAP.items():
        if key in data and data[key] is not None and has_col(col):
            fields.append(col)
            values.append("%s")
            params.append(data[key])
    # period
    period = compute_period(data.get("load_date"), data.get("eta"))
    if period is not None and has_col("period"):
        fields.append("period")
        values.append("%s")
        params.append(period)
    # 系统字段
    fields += ["creator", "flag", "dbsplitcode"]
    values += ["%s", "%s", "%s"]
    params += [creator, 0, "1"]
    sql = f"INSERT INTO {TABLE} ({', '.join(fields)}) VALUES ({', '.join(values)})"
    return sql, tuple(params)


def build_update(data: Dict[str, Any], id: int, modifier: str = "") -> Tuple[str, tuple]:
    sets = []
    params = []
    for key, col in FIELD_MAP.items():
        # 序号由系统维护（新增自动累加），编辑时不允许改
        if key == "sn":
            continue
        if key in data and data[key] is not None and has_col(col):
            sets.append(f"{col}=%s")
            params.append(data[key])
    period = compute_period(data.get("load_date"), data.get("eta"))
    if period is not None and has_col("period"):
        sets.append("period=%s")
        params.append(period)
    # 人工编辑同样更新审计字段；自动同步由 freightower_service.writeback 负责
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


def next_sn() -> int:
    """新增时自动累加序号：当前最大值 + 1（表里没有 sn 字段时返回 0）"""
    if not has_col("sn"):
        return 0
    row = fetch_one(f"SELECT COALESCE(MAX(sn), 0) AS max_sn FROM {TABLE}")
    return int((row or {}).get("max_sn") or 0) + 1


def _normalize_codes(data: Dict[str, Any]) -> Dict[str, Any]:
    """编码列落地前统一转大写：集装箱号 / 提单号 / 船公司(carrierCode)。

    飞驼接口 carrierCode 大小写敏感，人工录入与导入都统一为大写，避免查不到轨迹。
    """
    for key in ("container_no", "bl", "ship_co"):
        v = data.get(key)
        if isinstance(v, str) and v.strip():
            data[key] = v.strip().upper()
    return data


def create_container(data: Dict[str, Any], creator: str) -> Dict[str, Any]:
    """新增记录：未传 sn 时自动取 MAX(sn)+1，前端无需填写序号"""
    data = _normalize_codes(dict(data))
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


def update_container(data: Dict[str, Any], id: int, modifier: str = "") -> Optional[Dict[str, Any]]:
    data = _normalize_codes(dict(data))
    sql, params = build_update(data, id, modifier)
    if not sql:
        return fetch_one(f"SELECT * FROM {TABLE} WHERE id=%s", (id,))
    execute(sql, params)
    return _row_to_dict(fetch_one(f"SELECT * FROM {TABLE} WHERE id=%s", (id,)))


def get_container(id: int) -> Optional[Dict[str, Any]]:
    return _row_to_dict(fetch_one(f"SELECT * FROM {TABLE} WHERE id=%s", (id,)))


def delete_container(id: int) -> bool:
    return execute(f"DELETE FROM {TABLE} WHERE id=%s", (id,)) > 0


def reset_flag(id: int) -> bool:
    """把 flag 从 100 重置为 0，使记录恢复自动同步"""
    return execute(f"UPDATE {TABLE} SET flag=0 WHERE id=%s AND flag=100", (id,)) > 0


def query_containers(
    filters: Dict[str, Any], page: int = 1, page_size: int = 20
) -> Tuple[int, List[Dict[str, Any]]]:
    where = []
    params: List[Any] = []

    def eq(col, val):
        if val is not None and str(val).strip() != "":
            where.append(f"{col}=%s")
            params.append(val)

    eq("brand", filters.get("brand"))
    eq("wh", filters.get("wh"))
    eq("forwarder", filters.get("forwarder"))
    eq("ship_co", filters.get("ship_co"))
    eq("cargotype", filters.get("cargotype"))
    eq("flag", filters.get("flag"))

    for key in ("bl", "container_no", "ship_name", "warehousebinno"):
        val = filters.get(key)
        if val and str(val).strip():
            where.append(f"{key} LIKE %s")
            params.append(f"%{val}%")

    # 导入人（creator，存 usercode）：支持模糊查询
    if filters.get("creator") and str(filters["creator"]).strip():
        where.append("creator LIKE %s")
        params.append(f"%{str(filters['creator']).strip()}%")
    if filters.get("pol"):
        where.append("pol LIKE %s")
        params.append(f"%{filters['pol']}%")
    if filters.get("pod"):
        where.append("pod LIKE %s")
        params.append(f"%{filters['pod']}%")

    if filters.get("load_date_from"):
        where.append("load_date>=%s")
        params.append(filters["load_date_from"])
    if filters.get("load_date_to"):
        where.append("load_date<=%s")
        params.append(filters["load_date_to"] + " 23:59:59")
    if filters.get("eta_from"):
        where.append("eta>=%s")
        params.append(filters["eta_from"])
    if filters.get("eta_to"):
        where.append("eta<=%s")
        params.append(filters["eta_to"] + " 23:59:59")

    status = filters.get("status")
    if status:
        # 四个筛选必须和 STATUS_SQL 的判定顺序完全一致、互不重叠：
        # 已完成优先于其它状态；已到港/待提柜都要排除已还柜记录。
        status_map = {
            "在途": "acdate IS NULL",
            "已到港": "acdate IS NOT NULL AND rcvedate IS NULL AND stcsdate IS NOT NULL",
            "待提柜": "acdate IS NOT NULL AND rcvedate IS NULL AND stcsdate IS NULL",
            "已完成": "acdate IS NOT NULL AND rcvedate IS NOT NULL",
        }
        if status in status_map:
            where.append(status_map[status])

    # 延误独立筛选，与状态是“与”关系：可查「已完成 + 延误」等组合
    delay = filters.get("delay")
    if delay == "yes":
        where.append(DELAY_COND)
    elif delay == "no":
        where.append(f"NOT ({DELAY_COND})")

    # 订舱取消独立筛选：yes=仅看飞驼判定已取消(booking_status=CANCELLED)，no=仅看未取消
    booking_cancelled = filters.get("booking_cancelled")
    if booking_cancelled == "yes":
        where.append("UPPER(booking_status)='CANCELLED'")
    elif booking_cancelled == "no":
        where.append("(booking_status IS NULL OR UPPER(booking_status)<>'CANCELLED')")

    where_sql = " AND ".join(where) if where else "1=1"
    total = fetch_one(f"SELECT COUNT(*) AS cnt FROM {TABLE} WHERE {where_sql}", tuple(params))["cnt"]

    cols = (
        "*, (SELECT brandname FROM mdmbasedb.brand b "
        f"WHERE (b.note={TABLE}.brand OR b.brandid={TABLE}.brand) "
        "AND b.dbsplitcode=1 LIMIT 1) AS brand_name, "
        f"{PERIOD_SQL}, {DAYS_SQL}, {STATUS_SQL}, {DELAY_FLAG_SQL}, {DELAY_SQL} "
    )
    offset = (page - 1) * page_size
    sql = (
        f"SELECT {cols} FROM {TABLE} WHERE {where_sql} "
        f"ORDER BY id DESC LIMIT %s OFFSET %s"
    )
    rows = fetch_all(sql, tuple(params) + (page_size, offset))
    return total, [_row_to_dict(r) for r in rows]


# 定时同步的「未完成」口径：
# ① flag=100 表示还空箱后任务已收口，不再请求飞驼/物流（页面「重置」把 flag 改回 0 可恢复）；
# ② 已到港(acdate)且已还柜(rcvedate)的记录，即使 flag 未置位也不必再查。
_NOT_DONE_SQL = (
    "((flag IS NULL OR flag<>100) "
    "AND NOT (acdate IS NOT NULL AND rcvedate IS NOT NULL))"
)


def get_all_for_sync() -> List[Dict[str, Any]]:
    """获取飞驼待同步数据：跳过 flag=100 与已到港+还柜的记录

    提单号与柜号有一个就能查（提单号优先，缺失时按「柜号+船公司+起运港」兜底），
    所以这里把 ship_co / pol 一并带出来；同一提单由 sync_all 合并为一次调用。
    """
    return fetch_all(
        f"SELECT id, brand, bl, container_no, ship_co, pol FROM {TABLE} "
        f"WHERE {_NOT_DONE_SQL} "
        "AND ((bl IS NOT NULL AND bl<>'') OR (container_no IS NOT NULL AND container_no<>'')) "
        "ORDER BY bl, id"
    )


def get_all_for_logistics_sync() -> List[Dict[str, Any]]:
    """获取物流待同步数据：跳过 flag=100 与已到港+还柜的记录；cargotype=1 为商品，NULL 的历史数据按商品处理"""
    return fetch_all(
        f"SELECT id, brand, container_no FROM {TABLE} "
        f"WHERE {_NOT_DONE_SQL} "
        "AND (cargotype=1 OR cargotype IS NULL) "
        "AND container_no IS NOT NULL AND container_no<>'' "
        "ORDER BY id"
    )
