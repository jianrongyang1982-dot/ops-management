"""
飞驼开放平台同步服务
1. 获取 Token 并缓存（过期前刷新）
2. 用提单号查询轨迹
3. 解析 eventCode -> 日期字段，回写数据库
4. 同一 bl 多品牌批量回写
"""
import json
import logging
import threading
import time
from datetime import datetime, date
from typing import Dict, List, Any, Optional, Tuple

import httpx

from app.core.config import settings
from app.core.database import fetch_all, execute, pool
from app.core.ports import to_port_code
from app.core import freightower_logger as flog

logger = logging.getLogger(__name__)

# eventCode -> 表字段
EVENT_FIELD_MAP = {
    "STSP": "stspdate",     # 提空箱
    "LOBD": "loaddate",     # 装船
    "DLPT": "departdate",   # 离港
    "STCS": "stcsdate",     # 提柜
    "RCVE": "rcvedate",     # 还空箱
}

# 起始港（表 pol）-> 飞驼 portCode（UN/LOCODE）
# 权威映射在 app/core/ports.py（PORT_CODE_NAMES），这里仅做兼容转发；
# 库里存代码（CNNGB）时原样使用，存城市名（NINGBO/Shenzhen）时自动转换。
def to_feituo_port_code(pol: Optional[str]) -> str:
    return to_port_code(pol)


class TokenManager:
    """Token 缓存管理：线程安全，过期前60秒自动刷新"""

    def __init__(self):
        self._token: Optional[str] = None
        self._expire_at: float = 0.0
        self._lock = threading.Lock()

    def get_token(self, force: bool = False) -> str:
        with self._lock:
            now = time.time()
            if not force and self._token and now < self._expire_at - 60:
                return self._token
            token, expires_in = self._fetch_token()
            self._token = token
            self._expire_at = now + expires_in
            logger.info("飞驼 Token 已刷新，有效期 %s 秒", expires_in)
            return token

    def _fetch_token(self) -> Tuple[str, int]:
        payload = {
            "clientId": settings.FREIGHTOWER_CLIENT_ID,
            "secret": settings.FREIGHTOWER_SECRET,
        }
        t0 = time.time()
        try:
            resp = httpx.post(
                settings.FREIGHTOWER_TOKEN_URL, json=payload, timeout=20.0
            )
            data = resp.json()
        except Exception as e:
            flog.log_token(False, f"请求异常：{e}", int((time.time() - t0) * 1000))
            raise RuntimeError(f"请求飞驼 Token 失败：{e}")

        elapsed = int((time.time() - t0) * 1000)
        if data.get("statusCode") != 20000:
            flog.log_token(False, f"{data.get('message')} ({data.get('statusCode')})", elapsed)
            raise RuntimeError(f"飞驼 Token 获取失败：{data.get('message')} ({data.get('statusCode')})")

        token = (data.get("data") or {}).get("access_token")
        if not token:
            flog.log_token(False, "响应缺少 access_token", elapsed)
            raise RuntimeError("飞驼 Token 响应中缺少 access_token")
        flog.log_token(True, f"statusCode=20000 token={str(token)[:8]}...", elapsed)
        try:
            expires_in = int((data["data"].get("expires_in") or 7200))
        except (ValueError, TypeError):
            expires_in = 7200
        return token, expires_in


token_manager = TokenManager()


def _parse_date(value: Optional[str]) -> Optional[date]:
    """解析飞驼日期 YYYY/MM/DD HH:mm:ss -> date（不换算时区，取日期部分）"""
    if not value:
        return None
    s = str(value).strip()
    for fmt in ("%Y/%m/%d %H:%M:%S", "%Y/%m/%d", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(s[:19] if len(s) >= 19 else s, fmt).date()
        except ValueError:
            continue
    return None


def execute_query(payload: Dict[str, Any], mode: str = "unknown") -> Dict[str, Any]:
    """执行一次轨迹查询，返回明细：{result, payload, status_code, message, ok}。

    - result：飞驼 data.result（未命中/无数据时为 None）
    - payload：**实际发送给飞驼的完整 9 字段报文**（供日志/排查使用）
    - status_code / message：飞驼返回的业务码与消息（20000=有数据；20001=订阅成功但暂无数据；其它=失败）
    - ok：是否拿到 result
    文件日志（logs/freightower.log）会完整记录本次发送报文、耗时、返回码与消息。
    """
    token = token_manager.get_token()
    base_payload = {
        "billNo": "",
        "containerNo": "",
        "carrierCode": "",
        "portCode": "",
        "isExport": "",
        "businessNo": "",
        "billCategory": "",
        "polCode": "",
        "podCode": "",
    }
    base_payload.update(payload)
    headers = {"Authorization": f"Bearer {token}"}
    t0 = time.time()
    try:
        resp = httpx.post(
            settings.FREIGHTOWER_QUERY_URL, json=base_payload, headers=headers, timeout=30.0
        )
        data = resp.json()
    except Exception as e:
        flog.log_query(mode, base_payload, False, int((time.time() - t0) * 1000), error=str(e))
        raise RuntimeError(f"查询轨迹失败：{e}")

    elapsed = int((time.time() - t0) * 1000)
    status_code = data.get("statusCode")
    message = data.get("message") or ""

    if status_code != 20000:
        logger.warning("飞驼查询未命中：%s (%s)", message, status_code)
        flog.log_query(mode, base_payload, False, elapsed, status_code, message)
        return {"result": None, "payload": base_payload, "status_code": status_code, "message": message, "ok": False}

    result = ((data.get("data") or {}).get("result")) or {}
    if not result:
        flog.log_query(mode, base_payload, False, elapsed, status_code, "无 result 数据")
        return {"result": None, "payload": base_payload, "status_code": status_code, "message": message or "无 result 数据", "ok": False}

    flog.log_query(mode, base_payload, True, elapsed, status_code, message)
    return {"result": result, "payload": base_payload, "status_code": status_code, "message": message, "ok": True}


def _do_query(payload: Dict[str, Any], mode: str = "unknown") -> Optional[Dict[str, Any]]:
    """执行一次轨迹查询，返回 data.result；业务错误或无数据返回 None（兼容旧调用）。"""
    return execute_query(payload, mode=mode).get("result")


def _norm_carrier(v: Optional[str]) -> str:
    """船公司代码统一转大写（飞驼 carrierCode 大小写敏感，库里可能混入小写）。"""
    return (v or "").strip().upper()


def build_tracking_payload(
    bill_no: str = "",
    container_no: str = "",
    carrier_code: str = "",
    port_code: str = "",
    is_export: str = "E",
    business_no: str = "",
    bill_category: str = "",
    pol_code: str = "",
    pod_code: str = "",
) -> Dict[str, Any]:
    """构建发往飞驼的固定 9 字段报文（供查询与日志共用，确保「记录的就是实际发送的」）。

    规则：
    - billNo / containerNo / carrierCode(大写) / portCode(由调用方 to_port_code 转义)
    - isExport：飞驼限制「进出口标识非空时，港口代码或起始港+目的港为必填」。因此当本次
      没有 portCode / polCode / podCode 时，自动把 isExport 置空，避免返回 40000；
      有港口时才默认 'E'。
    """
    port = (port_code or "").strip()
    pol = (pol_code or "").strip()
    pod = (pod_code or "").strip()
    exp = (is_export or "E").strip()
    if exp and not (port or pol or pod):
        exp = ""
    return {
        "billNo": (bill_no or "").strip(),
        "containerNo": (container_no or "").strip(),
        "carrierCode": _norm_carrier(carrier_code),
        "portCode": port,
        "isExport": exp,
        "businessNo": business_no or "",
        "billCategory": bill_category or "",
        "polCode": pol,
        "podCode": pod,
    }


def query_tracking_single(
    bill_no: str = "",
    container_no: str = "",
    carrier_code: str = "",
    port_code: str = "",
    is_export: str = "E",
    business_no: str = "",
    bill_category: str = "",
    pol_code: str = "",
    pod_code: str = "",
) -> Optional[Dict[str, Any]]:
    """统一查询方式：一次请求固定 9 字段报文（原「按提单号 / 按柜号+船公司+起运港」合并为一种）。

    - isExport 默认 'E'，但无港口时自动置空（飞驼限制，见 build_tracking_payload）
    - carrierCode 统一转大写
    - portCode 由调用方先经 to_port_code 转义为 UN/LOCODE（如 NINGBO -> CNNGB）
    - billNo / containerNo / carrierCode / portCode 由调用方按记录填充，其余留空

    日志 mode：有提单号记 billNo，否则有柜号记 containerNo，都没有记 single。
    """
    mode = "billNo" if (bill_no or "").strip() else ("containerNo" if (container_no or "").strip() else "single")
    payload = build_tracking_payload(
        bill_no=bill_no, container_no=container_no, carrier_code=carrier_code,
        port_code=port_code, is_export=is_export, business_no=business_no,
        bill_category=bill_category, pol_code=pol_code, pod_code=pod_code,
    )
    return _do_query(payload, mode=mode)


def _payload_from_row(row: Dict[str, Any]) -> Dict[str, Any]:
    """从业务记录（transit_containers 行）构建统一 9 字段查询参数。

    ⚠️ 关键：飞驼在报文同时带 billNo 时，会按「（支线）提单」解析，只回支线段事件
    （GITM/PASS/TMPS/FDLB/FDDP 等），**拿不到 STSP 提空箱 / LOBD 装船 / DLPT 离港 / 目的港 ATA**；
    只有「不带 billNo、仅按集装箱号」查询才会回完整海运航程。因此有箱号时一律按箱号查
    （billNo 置空），无箱号时才退回按提单号查。
    """
    cn = (row.get("container_no") or "").strip()
    bl = (row.get("bl") or "").strip()
    return dict(
        bill_no="" if cn else bl,
        container_no=cn,
        carrier_code=(row.get("ship_co") or "").strip(),
        port_code=to_feituo_port_code(row.get("pol")),
        is_export="E",
    )


def query_tracking(bill_no: str) -> Optional[Dict[str, Any]]:
    """按提单号查询轨迹（兼容旧调用，内部走统一单一报文）。"""
    return query_tracking_single(bill_no=bill_no)


def query_by_container(container_no: str, carrier_code: str, port_code: str) -> Optional[Dict[str, Any]]:
    """按柜号 + 船公司代码 + 起运港查询（兼容旧调用，内部走统一单一报文）。"""
    return query_tracking_single(
        container_no=container_no, carrier_code=carrier_code, port_code=port_code
    )


def parse_tracking(result: Dict[str, Any], container_no: Optional[str] = None) -> Dict[str, Any]:
    """
    解析轨迹结果为可回写字段字典
    - 从 containers[].status[] 按 eventCode 取 eventTime
    - plandate（预计到达）取 delivery.eta，eta 为空时回退取 delivery.sta
    - acdate（实际到达）取 delivery.ata
    - voyage 取 firstVessel.voyage
    - currentStatus 存 result.currentStatus 的 JSON 字符串
    - statusEsti 存 containers[].status[].isEsti 映射（Y=计划，N=实际）
    - containers 多条时按 container_no 匹配，匹配不到取第一条
    """
    fields: Dict[str, Any] = {}

    containers = result.get("containers") or []
    target = None
    if container_no:
        for c in containers:
            if str(c.get("containerNo", "")).strip().upper() == str(container_no).strip().upper():
                target = c
                break
    if target is None and containers:
        target = containers[0]

    esti_map: Dict[str, str] = {}
    event_dates: Dict[str, date] = {}
    if target:
        for st in target.get("status") or []:
            code = st.get("eventCode")
            # isEsti: Y=计划（未实际发生），N=实际
            if code and st.get("isEsti") is not None:
                esti_map[code] = str(st.get("isEsti")).upper()
            if code in EVENT_FIELD_MAP:
                d = _parse_date(st.get("eventTime"))
                if d:
                    event_dates[EVENT_FIELD_MAP[code]] = d
    # 四个里程碑日期以「本次响应」为准：响应中未出现的事件一律写 None，清除历史遗留的错误/过期值。
    # 例：某票已无 RCVE(还柜)/LOBD(装船) 事件，但库里仍残留旧日期，此前只覆盖出现的字段、未清空，导致界面显示本不该有的日期。
    # 仅当本次确实解析到 status 列表时才清空，避免接口偶发返回空 status 时误清正常数据。
    if target and (target.get("status") or []):
        for col in ("stspdate", "loaddate", "departdate", "stcsdate", "rcvedate"):
            fields[col] = event_dates.get(col)
        # 离港日期回退：无 DLPT 离港事件时，取首段航线 polAtd（实际）/ polEtd（计划）
        if not fields.get("departdate"):
            routes = result.get("routes") or []
            if routes:
                md = routes[0].get("modeDetails") or {}
                d_dep = _parse_date(md.get("polAtd")) or _parse_date(md.get("polEtd"))
                if d_dep:
                    fields["departdate"] = d_dep
    # 供前端链路条上色：plan 节点固定为计划，actual 节点固定为实际
    esti_map["PLAN"] = "Y"
    esti_map["ACTUAL"] = "N"
    fields["statusEsti"] = json.dumps(esti_map, ensure_ascii=False, separators=(",", ":"))

    # 当前状态（整段 JSON 字符串），如 currentStatus.currentStatusCode / descriptionCn / eventTime
    current_status = result.get("currentStatus")
    if current_status:
        fields["currentStatus"] = json.dumps(current_status, ensure_ascii=False, separators=(",", ":"))
        # 当前状态为还空箱(RCVE)时，标记任务完成 flag=100
        if str(current_status.get("eventCode") or "").strip().upper() == "RCVE":
            fields["flag"] = 100

    # 预计到达(plandate)：delivery.eta，为空回退 delivery.sta
    # 实际到达(acdate)：delivery.ata
    delivery = result.get("delivery") or {}
    d_eta = _parse_date(delivery.get("eta"))
    d_sta = _parse_date(delivery.get("sta"))
    d_ata = _parse_date(delivery.get("ata"))
    d_plan = d_eta or d_sta
    if d_plan:
        fields["plandate"] = d_plan
    # 实际到达取 ata；ata 为空时显式写 None 清空旧值（避免历史 sta 残留被误判为已到达）
    fields["acdate"] = d_ata

    voyage = (result.get("firstVessel") or {}).get("voyage")
    if not voyage:
        routes = result.get("routes") or []
        if routes:
            voyage = (routes[0].get("modeDetails") or {}).get("voyage")
    if voyage:
        fields["voyage"] = str(voyage)

    # 飞驼详情链接：优先短链 iframeShortUrl，其次 iframeUrl
    url = result.get("iframeShortUrl") or result.get("iframeUrl")
    if url:
        fields["url"] = str(url)[:500]

    # 订舱状态：booking.bookingStatus == 'Cancelled' 表示「订舱已取消」，
    # 页面据此标注并提醒人员去修改新的订舱单号（bookingStatusCn 为中文描述）。
    booking = result.get("booking") or {}
    b_status = str(booking.get("bookingStatus") or "").strip()
    if b_status:
        fields["booking_status"] = b_status
        fields["booking_status_cn"] = str(booking.get("bookingStatusCn") or "").strip()

    return fields


def writeback(ids: List[int], fields: Dict[str, Any], modifier: str = "auto") -> int:
    """回写日期字段到数据库（批量 ID），自动跳过表中不存在的字段。

    飞驼请求成功后同时更新「更新人员 / 更新时间」：
    - 定时任务等自动请求：modifier='auto'
    - 人工单行调用：modifier=当前登录 usercode（由 sync 路由传入）
    """
    from app.services.inventory.container_service import has_col
    fields = {k: v for k, v in fields.items() if has_col(k)}
    if has_col("modifier"):
        fields["modifier"] = modifier or "auto"
    if has_col("modifytime"):
        fields["modifytime"] = datetime.now()
    if not fields or not ids:
        return 0
    sets = ", ".join(f"{k}=%s" for k in fields.keys())
    values = list(fields.values())
    placeholders = ", ".join(["%s"] * len(ids))
    sql = f"UPDATE transit_containers SET {sets} WHERE id IN ({placeholders})"
    with pool.transaction() as conn:
        with conn.cursor() as cur:
            return cur.execute(sql, tuple(values) + tuple(ids))


def sync_by_container(rows: List[Dict[str, Any]], modifier: str = "auto") -> Dict[str, Any]:
    """按统一单一报文逐条查询（提单号缺失时使用，柜号 + 船公司 + 起运港一并作为参数）。

    carrierCode 会统一转大写；portCode 经 to_feituo_port_code 转义。
    """
    synced = 0
    no_data = 0
    for r in rows:
        container_no = (r.get("container_no") or "").strip()
        if not container_no and not (r.get("bl") or "").strip():
            no_data += 1
            continue
        try:
            result = query_tracking_single(**_payload_from_row(r))
        except Exception as e:
            logger.warning("柜号 %s 查询异常：%s", container_no, e)
            no_data += 1
            continue
        if not result:
            no_data += 1
            continue
        fields = parse_tracking(result, container_no)
        if fields:
            synced += writeback([r["id"]], fields, modifier)
    return {"status": "ok" if synced else "no_data", "synced": synced, "no_data": no_data}


def sync_one_bl(bl: str, rows: List[Dict[str, Any]], modifier: str = "auto") -> Dict[str, Any]:
    """同步同一提单号的一组记录：用统一单一报文请求一次，批量回写所有品牌记录。

    payload 取自第一条记录：billNo=bl、containerNo、carrierCode、portCode、isExport=E。
    不再「先提单后柜号」二次回退——一次请求即包含全部可用字段。
    """
    if not rows:
        return {"bl": bl, "status": "no_data", "synced": 0}
    try:
        result = query_tracking_single(**_payload_from_row(rows[0]))
    except Exception as e:
        logger.warning("提单号 %s 查询异常：%s", bl, e)
        return {"bl": bl, "status": "error", "error": str(e), "synced": 0}
    if not result:
        return {"bl": bl, "status": "no_data", "synced": 0}

    container_no = rows[0].get("container_no")
    fields = parse_tracking(result, container_no)
    if not fields:
        return {"bl": bl, "status": "no_fields", "synced": 0}

    ids = [r["id"] for r in rows]
    n = writeback(ids, fields, modifier)
    return {"bl": bl, "status": "ok", "synced": n, "fields": {k: str(v) for k, v in fields.items()}}


def sync_all(modifier: str = "auto") -> Dict[str, Any]:
    """全量同步未关单数据（后台定时任务调用，不依赖页面打开）

    - 有提单号：同一 bl 只调一次接口
    - 没提单号：按「柜号 + 船公司 + 起运港」逐条查询
    """
    from app.services.inventory.container_service import get_all_for_sync

    rows = get_all_for_sync()
    grouped: Dict[str, List[Dict[str, Any]]] = {}
    no_bl_rows: List[Dict[str, Any]] = []
    for r in rows:
        bl = (r.get("bl") or "").strip() if r.get("bl") else ""
        if bl:
            grouped.setdefault(bl, []).append(r)
        else:
            no_bl_rows.append(r)

    scanned = len(rows)
    synced = 0
    failed = 0
    details = []
    t0 = time.time()

    for bl, bl_rows in grouped.items():
        try:
            res = sync_one_bl(bl, bl_rows, modifier)
            details.append(res)
            synced += res.get("synced", 0)
        except Exception as e:
            failed += 1
            details.append({"bl": bl, "status": "error", "error": str(e)})
            logger.exception("同步提单 %s 失败", bl)

    # 没有提单号的记录：按柜号兜底查询
    if no_bl_rows:
        try:
            res = sync_by_container(no_bl_rows, modifier)
            details.append({"bl": None, "status": res["status"], "synced": res["synced"]})
            synced += res["synced"]
        except Exception as e:
            failed += 1
            details.append({"bl": None, "status": "error", "error": str(e)})
            logger.exception("按柜号同步失败")

    flog.log_sync_summary(scanned, synced, failed, int((time.time() - t0) * 1000))
    return {
        "success": True,
        "message": "同步完成",
        "scanned": scanned,
        "synced": synced,
        "skipped": 0,
        "failed": failed,
        "details": details,
    }


def sync_single_row(id: int, modifier: str = "auto") -> Dict[str, Any]:
    """
    单条记录手动调用飞驼：按统一单一报文（9 字段）请求一次，命中后回写 url 及六个日期字段。
    不再「先提单后柜号」二次回退——billNo / containerNo / carrierCode / portCode 一次带齐。
    """
    from app.services.inventory.container_service import get_container

    row = get_container(id)
    if not row:
        return {"success": False, "message": "记录不存在", "id": id}

    # 已完成(flag=100)不再调用飞驼，需先点“重置”把状态改回 0
    if row.get("flag") is not None and int(row["flag"]) == 100:
        return {"success": False, "id": id, "message": "该记录已完成(flag=100)，请先重置后再调用"}

    kwargs = _payload_from_row(row)
    container_no = kwargs["container_no"]
    if not kwargs["bill_no"] and not container_no:
        return {"success": False, "id": id, "mode": None, "message": "缺少提单号与集装箱号，无法查询"}

    mode = "billNo" if kwargs["bill_no"] else "containerNo"
    payload = build_tracking_payload(**kwargs)
    try:
        q = execute_query(payload, mode=mode)
    except Exception as e:
        logger.warning("记录 %s 查询异常：%s", id, e)
        return {"success": False, "id": id, "mode": mode, "message": f"查询失败：{e}"}

    status_code = q.get("status_code")
    fw_msg = q.get("message") or ""
    result = q.get("result")

    if not result:
        # 20001=订阅成功，但飞驼目前没有该柜的新轨迹数据（常见于已完成/已还柜的柜）——这不是失败：
        # 绝不能覆盖现有轨迹，也应在把消息如实告诉前台（无新数据），而不是笼统报「调用失败」。
        if status_code == 20001:
            return {
                "success": False,
                "no_data": True,
                "id": id,
                "mode": mode,
                "status_code": status_code,
                "message": "飞驼订阅成功，暂无新的轨迹数据（该柜可能已完成或数据尚未更新），已保留现有轨迹",
            }
        if status_code == 40000:
            return {
                "success": False, "id": id, "mode": mode, "status_code": status_code,
                "message": f"飞驼拒绝查询：{fw_msg}" if fw_msg else "飞驼拒绝查询",
            }
        return {
            "success": False, "id": id, "mode": mode, "status_code": status_code,
            "message": "未查询到轨迹数据" + (f"（{fw_msg}）" if fw_msg else ""),
        }

    fields = parse_tracking(result, container_no)
    n = writeback([id], fields, modifier) if fields else 0
    flog.logger.info(
        "WRITEBACK | id=%s mode=%s records=%s fields=%s",
        id, mode, n, flog._safe_json({k: str(v) for k, v in fields.items()}),
    )
    return {
        "success": True,
        "id": id,
        "mode": mode,
        "message": "同步成功",
        "synced": n,
        "fields": {k: str(v) for k, v in fields.items()},
        "statusCategory": result.get("statusCategory"),
        "description": result.get("statusDescription"),
    }


# ---------------------------------------------------------------------------
# 只读轨迹展示：把飞驼查询结果整理为前端「集装箱查询」页面用的结构。
# 纯解析，不回写数据库（对应页面「只要查询、无需存储」的诉求）。
# ---------------------------------------------------------------------------

def _fmt_dt(value: Optional[str]) -> str:
    """飞驼时间串 -> 'YYYY-MM-DD HH:MM'；空值返回空串。"""
    if not value:
        return ""
    s = str(value).strip()
    for fmt in ("%Y/%m/%d %H:%M:%S", "%Y/%m/%d %H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
        try:
            return datetime.strptime(s, fmt).strftime("%Y-%m-%d %H:%M")
        except ValueError:
            continue
    return s.replace("/", "-")[:16]


def build_track_view(result: Dict[str, Any], container_no: Optional[str] = None) -> Dict[str, Any]:
    """把飞驼 query 结果整理为可展示的轨迹视图（只读，不写库）。

    返回：
      - summary：提单号/箱号、承运人、船名、航次、起运港、中转港、目的港、当前状态、更新时间、详情链接
      - routes：航线分段（每段起运/目的港、船名航次、离港/到港计划与实际时间）
      - containers[]：每个箱子的当前状态、关键节点时间（提空箱/装船/离港/预计到达/实际到达/提柜/还柜）、完整事件列表
    """
    if not result:
        return {"summary": {}, "routes": [], "containers": []}

    routes = result.get("routes") or []
    delivery = result.get("delivery") or {}
    receipt = result.get("receipt") or {}
    fv = result.get("firstVessel") or {}
    carrier = result.get("carrier") or {}

    # 起运港：第一条航线 pol，回退 receipt
    if routes:
        pol = {"code": str(routes[0].get("polCode") or ""), "name": str(routes[0].get("polName") or "")}
    else:
        pol = {"code": str(receipt.get("code") or ""), "name": str(receipt.get("name") or "")}

    # 目的港：delivery，回退最后一段航线的 pod
    pod = {"code": str(delivery.get("code") or ""), "name": str(delivery.get("name") or "")}
    if not pod["name"] and routes:
        pod = {"code": str(routes[-1].get("podCode") or ""), "name": str(routes[-1].get("podName") or "")}

    # 中转港：多段航线的中间卸货港（剔除最终目的港）
    transit_ports: List[Dict[str, str]] = []
    if len(routes) > 1:
        for rt in routes[:-1]:
            nm = str(rt.get("podName") or "")
            cd = str(rt.get("podCode") or "")
            if nm and nm.strip().upper() != (pod.get("name") or "").strip().upper():
                transit_ports.append({"code": cd, "name": nm})

    # 航线分段
    route_list: List[Dict[str, Any]] = []
    for rt in routes:
        md = rt.get("modeDetails") or {}
        route_list.append({
            "route": rt.get("route"),
            "transportMode": rt.get("transportMode"),
            "polCode": rt.get("polCode"), "polName": rt.get("polName"),
            "podCode": rt.get("podCode"), "podName": rt.get("podName"),
            "vessel": md.get("vessel"), "voyage": md.get("voyage"),
            "polEtd": _fmt_dt(md.get("polEtd")), "polAtd": _fmt_dt(md.get("polAtd")),
            "podEta": _fmt_dt(md.get("podEta")), "podAta": _fmt_dt(md.get("podAta")),
        })

    default_vessel = fv.get("vessel") or (route_list[0]["vessel"] if route_list else "")
    default_voyage = fv.get("voyage") or (route_list[0]["voyage"] if route_list else "")

    summary = {
        "billNo": result.get("billNo") or "",
        "containerNo": result.get("containerNo") or "",
        "carrier": {"code": str(carrier.get("code") or ""), "name": str(carrier.get("name") or "")},
        "statusCategory": result.get("statusCategory") or "",
        "statusDescription": result.get("statusDescription") or "",
        "updateTime": _fmt_dt(result.get("updateTime")),
        "vessel": default_vessel or "",
        "voyage": default_voyage or "",
        "pol": pol, "pod": pod, "transitPorts": transit_ports,
        "url": result.get("iframeShortUrl") or result.get("iframeUrl") or "",
    }

    # 容器：指定箱号优先排前
    containers = result.get("containers") or []
    if container_no:
        containers = sorted(
            containers,
            key=lambda c: 0 if str(c.get("containerNo", "")).strip().upper() == container_no.strip().upper() else 1,
        )

    containers_out: List[Dict[str, Any]] = []
    for c in containers:
        events: List[Dict[str, Any]] = []
        evmap: Dict[str, Dict[str, Any]] = {}
        for st in c.get("status") or []:
            code = st.get("eventCode")
            if not code:
                continue
            node = {
                "code": code,
                "time": _fmt_dt(st.get("eventTime")),
                "esti": str(st.get("isEsti") or "").upper() == "Y",
                "descCn": st.get("descriptionCn") or "",
                "descEn": st.get("descriptionEn") or "",
                "place": st.get("eventPlace") or "",
                "portCode": st.get("portCode") or "",
            }
            events.append(node)
            evmap.setdefault(code, node)  # 同码取最早
        events.sort(key=lambda x: x.get("time") or "")

        # 离港：DLPT 事件优先，回退第一段 polAtd（实际）/polEtd（计划）
        departure = evmap.get("DLPT")
        if not departure and route_list:
            r0 = route_list[0]
            if r0.get("polAtd") or r0.get("polEtd"):
                departure = {
                    "code": "DLPT",
                    "time": r0.get("polAtd") or r0.get("polEtd"),
                    "esti": not r0.get("polAtd"),
                    "descCn": "离港", "descEn": "Departure",
                    "place": r0.get("polName") or "", "portCode": r0.get("polCode") or "",
                }

        ata = _fmt_dt(delivery.get("ata"))
        nodes = {
            "emptyPickup": evmap.get("STSP"),
            "loaded": evmap.get("LOBD"),
            "departure": departure,
            "eta": {"time": _fmt_dt(delivery.get("eta") or delivery.get("sta")), "esti": not ata},
            "ata": ({"time": ata, "esti": False} if ata else None),
            "pickup": evmap.get("STCS"),
            "return": evmap.get("RCVE"),
        }

        containers_out.append({
            "containerNo": c.get("containerNo") or "",
            "containerType": c.get("containerType") or "",
            "containerSize": c.get("containerSize") or "",
            "sealNo": c.get("sealNo") or "",
            "currentStatus": {
                "code": c.get("currentStatusCode") or "",
                "descCn": c.get("currentStatusDescriptionCn") or "",
                "descEn": c.get("currentStatusDescriptionEn") or "",
                "place": c.get("eventPlace") or "",
            },
            "voyage": default_voyage or "",
            "vessel": default_vessel or "",
            "nodes": nodes,
            "events": events,
        })

    return {"summary": summary, "routes": route_list, "containers": containers_out}


# ---------------------------------------------------------------------------
# 空运查询：飞驼「航空货运跟踪」两步式接口
#   1) POST /air/subscribe {businessNumber}  -> data 为「订阅ID」
#   2) GET  /air/observer/{订阅ID}           -> data 为该运单的跟踪信息数组
# 只读查询，不回写任何业务数据表。
# ---------------------------------------------------------------------------

# 空运节点码 -> 中文名称（来源：飞驼《节点状态码》文档三张表）
AIR_EVENT_CN = {
    # 运输事件 transportEventCategory
    "DEP": "起飞",
    "ARR": "抵达",
    # 货物动态事件 equipmentEventCategory
    "FOH": "货物入仓",
    "RCS": "航司收货",
    "RCF": "货物抵达",
    "DLV": "货物已签收(提货)",
    "DDL": "货物已送达",
    # 单证事件 shipmentEventCategory
    "PRE": "预制舱单",
    "MAN": "正式舱单",
    "BKD": "订舱完成",
    "BKG": "货物订舱",
    "CRC": "海关申报",
    "CCD": "海关放行",
    "NFD": "到货通知",
    "AWR": "装运文件已送达",
    "AWD": "装运文件已送达",
    "FWB": "装运文件已送达",
}

# locationCategory -> 中文（起始/中转/目的）
AIR_LOC_CATEGORY_CN = {"PRE": "起始地", "PTR": "中转地", "PDE": "目的地"}


def air_subscribe(business_number: str, subscribe_customs: bool = False) -> str:
    """订阅空运运单，返回订阅ID（后续用于 observer 查询）。

    注意：subscribeCustoms=true 会订阅海关数据并产生费用，默认不订阅。
    """
    token = token_manager.get_token()
    payload: Dict[str, Any] = {"businessNumber": str(business_number).strip()}
    if subscribe_customs:
        payload["subscribeCustoms"] = "true"
    headers = {"Authorization": f"Bearer {token}"}
    t0 = time.time()
    try:
        resp = httpx.post(settings.FREIGHTOWER_AIR_SUBSCRIBE_URL, json=payload, headers=headers, timeout=30.0)
        data = resp.json()
    except Exception as e:  # noqa: BLE001
        flog.log_query("air_subscribe", payload, False, int((time.time() - t0) * 1000), error=str(e))
        raise RuntimeError(f"空运订阅请求失败：{e}")

    elapsed = int((time.time() - t0) * 1000)
    if data.get("statusCode") != 20000:
        flog.log_query("air_subscribe", payload, False, elapsed, data.get("statusCode"), data.get("message"))
        raise RuntimeError(data.get("message") or f"空运订阅失败({data.get('statusCode')})")
    sub_id = data.get("data")
    if not sub_id:
        flog.log_query("air_subscribe", payload, False, elapsed, data.get("statusCode"), "缺少订阅ID")
        raise RuntimeError("空运订阅响应中缺少订阅ID")
    flog.log_query("air_subscribe", payload, True, elapsed, data.get("statusCode"), data.get("message"))
    return str(sub_id)


def air_observer(subscription_id: str) -> List[Dict[str, Any]]:
    """按订阅ID查询空运跟踪信息，返回 data 数组（每元素为一票运单）。"""
    token = token_manager.get_token()
    headers = {"Authorization": f"Bearer {token}"}
    url = f"{settings.FREIGHTOWER_AIR_OBSERVER_URL}/{subscription_id}"
    t0 = time.time()
    try:
        resp = httpx.get(url, headers=headers, timeout=30.0)
        data = resp.json()
    except Exception as e:  # noqa: BLE001
        flog.log_query("air_observer", {"subscriptionId": subscription_id}, False, int((time.time() - t0) * 1000), error=str(e))
        raise RuntimeError(f"空运查询请求失败：{e}")

    elapsed = int((time.time() - t0) * 1000)
    if data.get("statusCode") != 20000:
        flog.log_query("air_observer", {"subscriptionId": subscription_id}, False, elapsed, data.get("statusCode"), data.get("message"))
        raise RuntimeError(data.get("message") or f"空运查询失败({data.get('statusCode')})")
    payload = data.get("data")
    flog.log_query("air_observer", {"subscriptionId": subscription_id}, True, elapsed, data.get("statusCode"), data.get("message"))
    if isinstance(payload, dict):
        return [payload]
    return payload or []


def _air_loc_brief(loc_item: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """整理单个 shipmentLocations 元素（含 location 与 detail）。"""
    loc_item = loc_item or {}
    lo = loc_item.get("location") or {}
    cat = str(loc_item.get("locationCategory") or "")
    detail = loc_item.get("detail") or {}
    return {
        "code": lo.get("locationCode") or "",
        "name": lo.get("locationName") or "",
        "city": lo.get("locationCity") or "",
        "category": cat,
        "categoryCn": AIR_LOC_CATEGORY_CN.get(cat, cat),
        "sta": _fmt_dt(detail.get("sta")),
        "eta": _fmt_dt(detail.get("eta")),
        "ata": _fmt_dt(detail.get("ata")),
    }


def _air_event_view(ev: Dict[str, Any], kind: str) -> Dict[str, Any]:
    """把 transportEvents / equipmentEvents / shipmentEvents 统一整理为时间线节点。"""
    if kind == "transport":
        code = str(ev.get("transportEventCategory") or ev.get("eventCode") or "")
    elif kind == "equipment":
        code = str(ev.get("equipmentEventCategory") or ev.get("eventCode") or "")
    else:  # shipment 单证
        code = str(ev.get("shipmentEventCategory") or ev.get("eventCode") or "")
    tc = ev.get("transportCall") or {}
    lo = tc.get("location") or {}
    classifier = str(ev.get("eventClassifier") or "").upper()
    return {
        "kind": kind,
        "code": code,
        "labelCn": AIR_EVENT_CN.get(code, ev.get("description") or code),
        "desc": ev.get("description") or "",
        "esti": classifier == "EST",  # true=预计, false=实际
        "classifier": classifier,
        "time": _fmt_dt(ev.get("eventTime")),
        "flight": tc.get("flight") or ev.get("flight") or "",
        "locCode": lo.get("locationCode") or "",
        "locName": lo.get("locationName") or "",
    }


def _air_flight_view(t: Dict[str, Any]) -> Dict[str, Any]:
    """整理 shipmentTransports 的一个航段。"""
    load = t.get("loadTransportCall") or {}
    dis = t.get("dischargeTransportCall") or {}
    llo = load.get("location") or {}
    dlo = dis.get("location") or {}

    def _pick(call: Dict[str, Any]) -> Dict[str, Any]:
        evs = call.get("events") or []
        if not evs:
            return {"time": "", "esti": False, "desc": ""}
        e = evs[0]
        return {
            "time": _fmt_dt(e.get("eventTime")),
            "esti": str(e.get("eventClassifier") or "").upper() == "EST",
            "desc": e.get("description") or "",
        }

    return {
        "flight": t.get("flight") or load.get("flight") or dis.get("flight") or "",
        "depCode": llo.get("locationCode") or "",
        "depName": llo.get("locationName") or "",
        "dep": _pick(load),
        "arrCode": dlo.get("locationCode") or "",
        "arrName": dlo.get("locationName") or "",
        "arr": _pick(dis),
        "cargo": t.get("cargo") or {},
    }


def build_air_view(shipment: Dict[str, Any]) -> Dict[str, Any]:
    """把单票空运跟踪数据整理为前端「空运查询」页面可直接渲染的结构。"""
    if not shipment:
        return {"summary": {}, "locations": [], "flights": [], "timeline": [], "warnings": []}

    carrier = shipment.get("carrier") or {}
    cargo = shipment.get("cargo") or {}

    # 地点：按 locationCategory 归并起运/中转/目的
    locations = [_air_loc_brief(x) for x in (shipment.get("shipmentLocations") or [])]
    origin = next((x for x in locations if x["category"] == "PRE"), None)
    dest = next((x for x in locations if x["category"] == "PDE"), None)
    transits = [x for x in locations if x["category"] == "PTR"]

    # 航段
    flights = [_air_flight_view(t) for t in (shipment.get("shipmentTransports") or [])]

    # 时间线：合并三类事件并按时间排序
    timeline: List[Dict[str, Any]] = []
    for ev in shipment.get("shipmentEvents") or []:
        timeline.append(_air_event_view(ev, "shipment"))
    for ev in shipment.get("transportEvents") or []:
        timeline.append(_air_event_view(ev, "transport"))
    for ev in shipment.get("equipmentEvents") or []:
        timeline.append(_air_event_view(ev, "equipment"))
    timeline = [e for e in timeline if e.get("time")]
    timeline.sort(key=lambda x: x["time"])

    # 异常预警
    warnings = []
    for w in shipment.get("warnings") or []:
        warnings.append({
            "time": _fmt_dt(w.get("eventTime")),
            "code": w.get("eventCode") or "",
            "descCn": w.get("description") or "",
            "descEn": w.get("descriptionEn") or "",
            "locCode": w.get("locationCode") or "",
            "locName": w.get("locationName") or "",
        })

    summary = {
        "businessNumber": shipment.get("businessNumber") or "",
        "carrier": {
            "code": carrier.get("carrierCode") or "",
            "name": carrier.get("carrierName") or "",
            "nameEn": carrier.get("carrierNameEn") or "",
            "prefix": carrier.get("carrierPrefix") or "",
        },
        "cargo": {
            "pieces": cargo.get("pieces"),
            "weight": cargo.get("weight"),
            "volume": cargo.get("volume"),
        },
        "status": shipment.get("status") or "",
        "direct": bool(shipment.get("direct")),
        "updateTime": _fmt_dt(shipment.get("updateTime")),
        "url": shipment.get("iframeShortUrl") or "",
        "origin": origin,
        "destination": dest,
        "transits": transits,
    }

    return {
        "summary": summary,
        "locations": locations,
        "flights": flights,
        "timeline": timeline,
        "warnings": warnings,
    }


def query_air(business_number: str) -> Tuple[Optional[Dict[str, Any]], str]:
    """空运查询主流程：订阅 -> 按订阅ID查询 -> 结构化。

    返回 (view, subscription_id)；view 为 None 表示未查到数据。
    """
    sub_id = air_subscribe(business_number)
    shipments = air_observer(sub_id)
    if not shipments:
        return None, sub_id
    # 优先匹配传入运单号，否则取第一条
    target = shipments[0]
    for sh in shipments:
        if str(sh.get("businessNumber") or "").strip() == str(business_number).strip():
            target = sh
            break
    return build_air_view(target), sub_id
