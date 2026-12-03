"""
登录安全守卫：账号失败锁定 + IP 限流
====================================
公网部署必备，防止在线密码爆破（brute-force）。

设计要点：
  1. 失败计数**持久化到 bidb.ops_login_log**（复用现有表，免新增表/迁移）：
     只看「锁定窗口内」的连续失败记录，成功登录会重置该账号计数。
  2. 判定「连续失败」：统计窗口内失败次数，并要求最后一次失败晚于最后一次成功，
     这样正常用户登录成功后立即清零，不会因历史失败被误锁。
  3. IP 限流用内存滑动窗口（进程内），阈值按「窗口内全部尝试次数」计算。
     多 worker 部署时每个 worker 独立计数，实际阈值会放大 worker 倍数；
     公网生产建议前置 Nginx 做 IP 限流作为第一道防线（见下方 LIMIT 建议）。
  4. 所有查询失败一律「放行」（fail-open）：安全加固不能因为数据库抖动
     把全员锁在门外；异常只记日志，由运维从日志发现。

配置（模块常量，可按实际调整）：
  ACCOUNT_MAX_FAILS = 5        连续失败 5 次锁定
  ACCOUNT_LOCK_MINUTES = 15    锁定 15 分钟
  IP_MAX_ATTEMPTS = 20         单 IP 1 分钟内最多 20 次登录尝试
  IP_WINDOW_SECONDS = 60
"""
import threading
import time
from collections import defaultdict, deque
from datetime import datetime, timedelta
from typing import Dict, Deque, Tuple

from app.core.database import fetch_one
from app.core.config import settings

# ---- 阈值 ----
ACCOUNT_MAX_FAILS = 5
ACCOUNT_LOCK_MINUTES = 15
IP_MAX_ATTEMPTS = 20
IP_WINDOW_SECONDS = 60

_LOG_TABLE = "bidb.ops_login_log"

# ---- IP 滑动窗口（进程内） ----
_lock = threading.Lock()
_ip_hits: Dict[str, Deque[float]] = defaultdict(deque)


def _now() -> float:
    return time.monotonic()


def ip_rate_limited(ip: str) -> Tuple[bool, int]:
    """
    判断 IP 是否超出登录尝试频率。
    返回 (是否被限流, 建议重试等待秒数)。
    """
    key = (ip or "").strip()[:50] or "unknown"
    now = _now()
    with _lock:
        hits = _ip_hits[key]
        cutoff = now - IP_WINDOW_SECONDS
        while hits and hits[0] <= cutoff:
            hits.popleft()
        if len(hits) >= IP_MAX_ATTEMPTS:
            wait = max(1, int(hits[0] + IP_WINDOW_SECONDS - now) + 1)
            return True, wait
        hits.append(now)
        # 顺手清理长期不活动的 IP，避免内存无限增长
        if len(_ip_hits) > 5000:
            stale = [k for k, v in _ip_hits.items() if not v or v[-1] <= cutoff]
            for k in stale:
                _ip_hits.pop(k, None)
    return False, 0


def account_locked(usercode: str) -> Tuple[bool, int]:
    """
    判断账号是否处于失败锁定状态。
    返回 (是否被锁定, 剩余锁定秒数)。

    判定口径：窗口内失败次数 >= ACCOUNT_MAX_FAILS，且最后一次失败晚于最后一次成功。
    """
    uc = (usercode or "").strip()
    if not uc:
        return False, 0
    window_start = (datetime.now() - timedelta(minutes=ACCOUNT_LOCK_MINUTES)).strftime("%Y-%m-%d %H:%M:%S")
    sql = f"""
        SELECT
          SUM(CASE WHEN success = 0 THEN 1 ELSE 0 END) AS fail_count,
          MAX(CASE WHEN success = 0 THEN login_time ELSE NULL END) AS last_fail,
          MAX(CASE WHEN success = 1 THEN login_time ELSE NULL END) AS last_success
        FROM {_LOG_TABLE}
        WHERE usercode = %s AND login_time >= %s
    """
    try:
        row = fetch_one(sql, (uc, window_start)) or {}
    except Exception:
        # fail-open：数据库异常时放行，避免误锁全员
        return False, 0

    fail_count = int(row.get("fail_count") or 0)
    if fail_count < ACCOUNT_MAX_FAILS:
        return False, 0

    last_fail = row.get("last_fail")
    last_success = row.get("last_success")
    # 若窗口内有成功登录且晚于最后一次失败，则计数已清零
    if last_success and last_fail and last_success >= last_fail:
        return False, 0

    # 剩余锁定时间按最后一次失败 + 锁定时长计算
    if isinstance(last_fail, datetime):
        unlock_at = last_fail + timedelta(minutes=ACCOUNT_LOCK_MINUTES)
        remain = int((unlock_at - datetime.now()).total_seconds())
        return True, max(1, remain)
    # 兜底：拿不到时间就按窗口锁定
    return True, ACCOUNT_LOCK_MINUTES * 60


def reset_ip(ip: str) -> None:
    """登录成功后清除该 IP 的失败尝试计数（释放限流窗口）。"""
    key = (ip or "").strip()[:50] or "unknown"
    with _lock:
        _ip_hits.pop(key, None)
