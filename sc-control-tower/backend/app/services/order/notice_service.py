"""
通知公告服务：发布通知 / 通知管理 / 通知列表。

- 接收范围四类可组合：全部人员 / 指定部门（含下级）/ 指定角色 / 指定人员。
- 发布时把范围展开为接收人回执（ops_notice_receipt），列表按回执查询已读/未读。
- 内容摘要从富文本 HTML 中提取纯文本前 N 字。
"""
import json
import logging
import re
from html import unescape
from typing import Any, Dict, List, Optional, Set, Tuple

from app.core.database import fetch_all, fetch_one, execute

logger = logging.getLogger(__name__)

T_NOTICE = "bidb.ops_notice"
T_SCOPE = "bidb.ops_notice_scope"
T_RECEIPT = "bidb.ops_notice_receipt"
T_ACCOUNT = "ucsdb.account"
T_ADP = "ucsdb.ent_account_dept_post"
T_DEPT = "ucsdb.ent_dept"
T_ROLE = "bidb.ops_role"
T_USER_ROLE = "bidb.ops_user_role"

MODE_IMMEDIATE = 1
MODE_SCHEDULED = 2
ST_DRAFT = 0
ST_PUBLISHED = 1
ST_PENDING = 2


def _table_ready() -> bool:
    try:
        fetch_one(f"SELECT 1 FROM {T_NOTICE} LIMIT 1")
        return True
    except Exception:
        return False


def _assert_ready() -> None:
    if not _table_ready():
        raise RuntimeError("通知公告表尚未创建，请先执行 deploy/sql/bidb_notice.sql")


def _dt(v: Any) -> str:
    if v is None:
        return ""
    return v.strftime("%Y-%m-%d %H:%M:%S") if hasattr(v, "strftime") else str(v)


def strip_html(html: str, limit: int = 120) -> str:
    """从富文本 HTML 提取纯文本摘要。"""
    if not html:
        return ""
    text = re.sub(r"<[^>]+>", " ", html)
    text = unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:limit]


# ---------------------------------------------------------------------------
# 接收范围数据源
# ---------------------------------------------------------------------------

def departments() -> List[Dict[str, Any]]:
    try:
        rows = fetch_all(
            f"SELECT deptcode, deptname FROM {T_DEPT} WHERE dbsplitcode='1' ORDER BY deptcode"
        )
        return [{"value": _dt(r.get("deptcode")), "label": _dt(r.get("deptname"))} for r in rows]
    except Exception as exc:
        logger.warning("查询部门失败: %s", exc)
        return []


def roles() -> List[Dict[str, Any]]:
    try:
        rows = fetch_all(
            f"SELECT role_code, role_name, role_name_en FROM {T_ROLE} WHERE status=1 ORDER BY role_code"
        )
        return [{"value": r.get("role_code"), "label": r.get("role_name") or r.get("role_name_en")} for r in rows]
    except Exception as exc:
        logger.warning("查询角色失败: %s", exc)
        return []


def users(keyword: str = "", limit: int = 200) -> List[Dict[str, Any]]:
    where = "dbsplitcode='1'"
    params: List[Any] = []
    if keyword:
        where += " AND (usercode LIKE %s OR accountname LIKE %s)"
        kw = f"%{keyword}%"
        params.extend([kw, kw])
    try:
        rows = fetch_all(
            f"SELECT usercode, accountname FROM {T_ACCOUNT} WHERE {where} ORDER BY usercode LIMIT %s",
            tuple(params) + (min(500, max(1, int(limit))),),
        )
        return [{"value": r.get("usercode"), "label": r.get("accountname") or r.get("usercode")} for r in rows]
    except Exception as exc:
        logger.warning("查询人员失败: %s", exc)
        return []


def _dept_with_children(codes: List[str]) -> Set[str]:
    """展开部门（含下级）。尝试 parentcode 字段，失败则退回精确匹配。"""
    result: Set[str] = set(codes)
    if not codes:
        return result
    marks = ",".join(["%s"] * len(codes))
    try:
        # 递归 CTE 展开下级
        rows = fetch_all(
            f"""
            WITH RECURSIVE dept_tree AS (
              SELECT deptcode FROM {T_DEPT} WHERE dbsplitcode='1' AND deptcode IN ({marks})
              UNION ALL
              SELECT d.deptcode FROM {T_DEPT} d
              INNER JOIN dept_tree t ON d.parentcode = t.deptcode
              WHERE d.dbsplitcode='1'
            )
            SELECT deptcode FROM dept_tree
            """,
            tuple(codes),
        )
        result = {r.get("deptcode") for r in rows if r.get("deptcode")}
    except Exception as exc:
        logger.warning("展开部门下级失败（可能无 parentcode 字段），按精确匹配: %s", exc)
    return result


def _resolve_receivers(scopes: List[Dict[str, Any]]) -> List[Tuple[str, str]]:
    """根据范围明细展开接收人，返回 [(usercode, username)]，去重。"""
    receivers: Dict[str, str] = {}

    def add(uc: str, name: str = "") -> None:
        uc = (uc or "").strip()
        if uc and uc not in receivers:
            receivers[uc] = name or uc

    all_flag = False
    dept_codes: List[str] = []
    role_codes: List[str] = []
    user_codes: List[str] = []
    for s in scopes or []:
        st = s.get("scope_type")
        sv = s.get("scope_value")
        if st == "all":
            all_flag = True
        elif st == "dept" and sv:
            dept_codes.append(sv)
        elif st == "role" and sv:
            role_codes.append(sv)
        elif st == "user" and sv:
            user_codes.append(sv)

    # 规则：一旦指定了「人员」，则只发给这些指定人员，忽略部门/角色/全部
    # （避免"指定某人"却因同时挂了部门/角色而扩散到整部门/整角色）。
    if user_codes:
        marks = ",".join(["%s"] * len(user_codes))
        for r in fetch_all(
            f"SELECT usercode, accountname FROM {T_ACCOUNT} WHERE dbsplitcode='1' AND usercode IN ({marks})",
            tuple(user_codes),
        ):
            add(r.get("usercode"), r.get("accountname"))
        # 即使账号表查不到也保留账号本身
        for uc in user_codes:
            add(uc)
        return list(receivers.items())

    if all_flag:
        for r in fetch_all(
            f"SELECT usercode, accountname FROM {T_ACCOUNT} WHERE dbsplitcode='1'"
        ):
            add(r.get("usercode"), r.get("accountname"))
        return list(receivers.items())

    if dept_codes:
        codes = _dept_with_children(dept_codes)
        marks = ",".join(["%s"] * len(codes))
        for r in fetch_all(
            f"""
            SELECT DISTINCT a.usercode, a.accountname
            FROM {T_ADP} e
            INNER JOIN {T_ACCOUNT} a ON e.usercode = a.usercode AND a.dbsplitcode='1'
            WHERE e.dbsplitcode='1' AND e.deptcode IN ({marks})
            """,
            tuple(codes),
        ):
            add(r.get("usercode"), r.get("accountname"))

    if role_codes:
        marks = ",".join(["%s"] * len(role_codes))
        for r in fetch_all(
            f"""
            SELECT DISTINCT a.usercode, a.accountname
            FROM {T_USER_ROLE} ur
            INNER JOIN {T_ACCOUNT} a ON ur.usercode = a.usercode AND a.dbsplitcode='1'
            WHERE ur.role_code IN ({marks})
            """,
            tuple(role_codes),
        ):
            add(r.get("usercode"), r.get("accountname"))

    return list(receivers.items())


def _scope_text(scopes: List[Dict[str, Any]]) -> str:
    parts: List[str] = []
    for s in scopes or []:
        st = s.get("scope_type")
        label = s.get("scope_name") or s.get("scope_value") or ""
        if not label:
            continue
        if st == "all":
            parts.append("全部人员")
        elif st == "dept":
            parts.append(f"部门:{label}")
        elif st == "role":
            parts.append(f"角色:{label}")
        elif st == "user":
            parts.append(f"人员:{label}")
    return "、".join(parts) if parts else "—"


# ---------------------------------------------------------------------------
# 发布 / 编辑
# ---------------------------------------------------------------------------

def _save_scopes(notice_id: int, scopes: List[Dict[str, Any]]) -> None:
    execute(f"DELETE FROM {T_SCOPE} WHERE notice_id=%s", (notice_id,))
    for s in scopes or []:
        execute(
            f"""
            INSERT INTO {T_SCOPE} (notice_id, scope_type, scope_value, scope_name, created_time)
            VALUES (%s, %s, %s, %s, NOW())
            """,
            (
                notice_id,
                (s.get("scope_type") or "")[:20],
                str(s.get("scope_value") or "")[:100],
                str(s.get("scope_name") or "")[:200],
            ),
        )


def _save_receipts(notice_id: int, receivers: List[Tuple[str, str]]) -> None:
    execute(f"DELETE FROM {T_RECEIPT} WHERE notice_id=%s", (notice_id,))
    for uc, name in receivers:
        execute(
            f"""
            INSERT INTO {T_RECEIPT} (notice_id, usercode, username, is_read, created_time)
            VALUES (%s, %s, %s, 0, NOW())
            """,
            (notice_id, uc, name[:128]),
        )


def create_notice(data: Dict[str, Any], operator: str, operator_name: str) -> Dict[str, Any]:
    _assert_ready()
    title = (data.get("title") or "").strip()
    if not title:
        raise ValueError("通知标题不能为空")
    content = data.get("content") or ""
    mode = int(data.get("publish_mode") or MODE_IMMEDIATE)
    scheduled = data.get("scheduled_time") or None
    if mode == MODE_SCHEDULED and not scheduled:
        raise ValueError("定时发布请选择发布时间")

    scopes = data.get("scopes") or []
    receivers = _resolve_receivers(scopes)
    status = ST_PUBLISHED if mode == MODE_IMMEDIATE else ST_PENDING
    published_time = "NOW()" if mode == MODE_IMMEDIATE else "NULL"
    scheduled_sql = "%s" if scheduled else "NULL"

    execute(
        f"""
        INSERT INTO {T_NOTICE}
          (title, summary, content, publish_mode, scheduled_time, scope_all, scope_text,
           status, publisher, publisher_name, published_time, created_time, updated_time)
        VALUES (%s, %s, %s, %s, {scheduled_sql}, %s, %s, %s, %s, %s, {published_time}, NOW(), NOW())
        """,
        (
            title[:200],
            strip_html(content)[:500],
            content,
            mode,
            scheduled,
            1 if any(s.get("scope_type") == "all" for s in scopes) else 0,
            _scope_text(scopes)[:300],
            status,
            operator[:64],
            operator_name[:128],
        ) if scheduled else (
            title[:200], strip_html(content)[:500], content, mode,
            1 if any(s.get("scope_type") == "all" for s in scopes) else 0,
            _scope_text(scopes)[:300], status, operator[:64], operator_name[:128],
        ),
    )
    row = fetch_one(f"SELECT id FROM {T_NOTICE} ORDER BY id DESC LIMIT 1")
    notice_id = int((row or {}).get("id") or 0)
    _save_scopes(notice_id, scopes)
    if mode == MODE_IMMEDIATE:
        _save_receipts(notice_id, receivers)
    return {"id": notice_id, "status": status, "receivers": len(receivers)}


def update_notice(notice_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
    _assert_ready()
    if not fetch_one(f"SELECT id FROM {T_NOTICE} WHERE id=%s", (notice_id,)):
        raise ValueError("通知不存在")
    title = (data.get("title") or "").strip()
    if not title:
        raise ValueError("通知标题不能为空")
    content = data.get("content") or ""
    mode = int(data.get("publish_mode") or MODE_IMMEDIATE)
    scheduled = data.get("scheduled_time") or None
    if mode == MODE_SCHEDULED and not scheduled:
        raise ValueError("定时发布请选择发布时间")

    scopes = data.get("scopes") or []
    receivers = _resolve_receivers(scopes)
    status = ST_PUBLISHED if mode == MODE_IMMEDIATE else ST_PENDING
    published_time = "NOW()" if mode == MODE_IMMEDIATE else "NULL"
    scheduled_sql = "%s" if scheduled else "NULL"

    if scheduled:
        execute(
            f"""
            UPDATE {T_NOTICE} SET title=%s, summary=%s, content=%s, publish_mode=%s,
              scheduled_time=%s, scope_all=%s, scope_text=%s, status=%s,
              published_time={published_time}, updated_time=NOW() WHERE id=%s
            """,
            (title[:200], strip_html(content)[:500], content, mode, scheduled,
             1 if any(s.get("scope_type") == "all" for s in scopes) else 0,
             _scope_text(scopes)[:300], status, notice_id),
        )
    else:
        execute(
            f"""
            UPDATE {T_NOTICE} SET title=%s, summary=%s, content=%s, publish_mode=%s,
              scheduled_time=NULL, scope_all=%s, scope_text=%s, status=%s,
              published_time={published_time}, updated_time=NOW() WHERE id=%s
            """,
            (title[:200], strip_html(content)[:500], content, mode,
             1 if any(s.get("scope_type") == "all" for s in scopes) else 0,
             _scope_text(scopes)[:300], status, notice_id),
        )
    _save_scopes(notice_id, scopes)
    _save_receipts(notice_id, receivers)
    return {"id": notice_id, "status": status, "receivers": len(receivers)}


# ---------------------------------------------------------------------------
# 查询
# ---------------------------------------------------------------------------

def _row(row: Dict[str, Any]) -> Dict[str, Any]:
    item = dict(row)
    item["publish_mode"] = int(item.get("publish_mode") or 0)
    item["scope_all"] = int(item.get("scope_all") or 0)
    item["status"] = int(item.get("status") or 0)
    for k in ("scheduled_time", "published_time", "created_time", "updated_time"):
        item[k] = _dt(item.get(k))
    return item


def manage_list(
    title: str = "", status: Optional[int] = None,
    page: int = 1, page_size: int = 20,
) -> Dict[str, Any]:
    clauses: List[str] = []
    params: List[Any] = []
    if title:
        clauses.append("title LIKE %s")
        params.append(f"%{title}%")
    if status in (0, 1, 2):
        clauses.append("status = %s")
        params.append(status)
    where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
    total = int((fetch_one(f"SELECT COUNT(*) n FROM {T_NOTICE}{where}", tuple(params)) or {}).get("n") or 0)
    page = max(1, int(page or 1))
    page_size = min(500, max(1, int(page_size or 20)))
    rows = fetch_all(
        f"SELECT * FROM {T_NOTICE}{where} ORDER BY id DESC LIMIT %s OFFSET %s",
        tuple(params) + (page_size, (page - 1) * page_size),
    )
    return {"items": [_row(r) for r in rows], "total": total, "page": page, "page_size": page_size}


def notice_detail(notice_id: int) -> Dict[str, Any]:
    row = fetch_one(f"SELECT * FROM {T_NOTICE} WHERE id=%s", (notice_id,))
    if not row:
        return {}
    item = _row(row)
    item["scopes"] = [
        {"scope_type": s.get("scope_type"), "scope_value": s.get("scope_value"), "scope_name": s.get("scope_name")}
        for s in fetch_all(f"SELECT * FROM {T_SCOPE} WHERE notice_id=%s ORDER BY id", (notice_id,))
    ]
    return item


def receipt_list(notice_id: int, is_read: Optional[int] = None) -> List[Dict[str, Any]]:
    clause = " AND is_read=%s" if is_read in (0, 1) else ""
    params: Tuple[Any, ...] = (notice_id, is_read) if is_read in (0, 1) else (notice_id,)
    rows = fetch_all(
        f"SELECT id, usercode, username, is_read, read_time FROM {T_RECEIPT} WHERE notice_id=%s{clause} ORDER BY is_read, usercode",
        params,
    )
    out = []
    for r in rows:
        out.append({
            "id": r.get("id"), "usercode": r.get("usercode"), "username": r.get("username"),
            "is_read": int(r.get("is_read") or 0), "read_time": _dt(r.get("read_time")),
        })
    return out


def receipt_stats(notice_id: int) -> Dict[str, int]:
    row = fetch_one(
        f"SELECT COUNT(*) total, SUM(CASE WHEN is_read=1 THEN 1 ELSE 0 END) done FROM {T_RECEIPT} WHERE notice_id=%s",
        (notice_id,),
    ) or {}
    return {"total": int(row.get("total") or 0), "read": int(row.get("done") or 0)}


def user_notice_list(
    usercode: str, title: str = "", is_read: Optional[int] = None,
    page: int = 1, page_size: int = 20,
) -> Dict[str, Any]:
    clauses = ["r.usercode = %s", "n.status = %s"]
    params: List[Any] = [usercode, ST_PUBLISHED]
    if title:
        clauses.append("n.title LIKE %s")
        params.append(f"%{title}%")
    if is_read in (0, 1):
        clauses.append("r.is_read = %s")
        params.append(is_read)
    where = " WHERE " + " AND ".join(clauses)
    total = int((fetch_one(
        f"SELECT COUNT(*) n FROM {T_RECEIPT} r INNER JOIN {T_NOTICE} n ON r.notice_id=n.id{where}",
        tuple(params),
    ) or {}).get("n") or 0)
    page = max(1, int(page or 1))
    page_size = min(500, max(1, int(page_size or 20)))
    rows = fetch_all(
        f"""
        SELECT n.id, n.title, n.summary, n.publisher_name, n.published_time, n.publish_mode,
               r.is_read, r.read_time
        FROM {T_RECEIPT} r INNER JOIN {T_NOTICE} n ON r.notice_id=n.id{where}
        ORDER BY n.published_time DESC, n.id DESC LIMIT %s OFFSET %s
        """,
        tuple(params) + (page_size, (page - 1) * page_size),
    )
    items = []
    for r in rows:
        item = dict(r)
        item["is_read"] = int(item.get("is_read") or 0)
        item["published_time"] = _dt(item.get("published_time"))
        item["read_time"] = _dt(item.get("read_time"))
        item["status"] = "已读" if item["is_read"] else "未读"
        items.append(item)
    return {"items": items, "total": total, "page": page, "page_size": page_size}


def user_notice_detail(usercode: str, notice_id: int) -> Dict[str, Any]:
    row = fetch_one(
        f"""
        SELECT n.*, r.is_read, r.read_time
        FROM {T_RECEIPT} r INNER JOIN {T_NOTICE} n ON r.notice_id=n.id
        WHERE r.usercode=%s AND n.id=%s
        """,
        (usercode, notice_id),
    )
    if not row:
        return {}
    item = _row(row)
    item["is_read"] = int(item.get("is_read") or 0)
    item["read_time"] = _dt(item.get("read_time"))
    return item


def mark_read(usercode: str, notice_id: int) -> bool:
    execute(
        f"UPDATE {T_RECEIPT} SET is_read=1, read_time=NOW() WHERE usercode=%s AND notice_id=%s AND is_read=0",
        (usercode, notice_id),
    )
    return True


def mark_all_read(usercode: str) -> int:
    execute(
        f"UPDATE {T_RECEIPT} SET is_read=1, read_time=NOW() WHERE usercode=%s AND is_read=0",
        (usercode,),
    )
    row = fetch_one(f"SELECT COUNT(*) n FROM {T_RECEIPT} WHERE usercode=%s AND is_read=1", (usercode,))
    return int((row or {}).get("n") or 0)


def unread_count(usercode: str) -> int:
    try:
        row = fetch_one(
            f"""
            SELECT COUNT(*) n FROM {T_RECEIPT} r INNER JOIN {T_NOTICE} n ON r.notice_id=n.id
            WHERE r.usercode=%s AND r.is_read=0 AND n.status=%s
            """,
            (usercode, ST_PUBLISHED),
        )
        return int((row or {}).get("n") or 0)
    except Exception:
        return 0


def publish_scheduled() -> int:
    """把到点的定时通知发布（生成回执）。供启动时/定时调用。"""
    if not _table_ready():
        return 0
    count = 0
    rows = fetch_all(
        f"SELECT id FROM {T_NOTICE} WHERE status=%s AND scheduled_time IS NOT NULL AND scheduled_time<=NOW()",
        (ST_PENDING,),
    )
    for r in rows:
        nid = int(r["id"])
        scopes = [
            {"scope_type": s.get("scope_type"), "scope_value": s.get("scope_value"), "scope_name": s.get("scope_name")}
            for s in fetch_all(f"SELECT * FROM {T_SCOPE} WHERE notice_id=%s", (nid,))
        ]
        receivers = _resolve_receivers(scopes)
        execute(
            f"UPDATE {T_NOTICE} SET status=%s, published_time=NOW(), updated_time=NOW() WHERE id=%s",
            (ST_PUBLISHED, nid),
        )
        _save_receipts(nid, receivers)
        count += 1
    return count


def delete_notice(notice_id: int) -> bool:
    execute(f"DELETE FROM {T_RECEIPT} WHERE notice_id=%s", (notice_id,))
    execute(f"DELETE FROM {T_SCOPE} WHERE notice_id=%s", (notice_id,))
    execute(f"DELETE FROM {T_NOTICE} WHERE id=%s", (notice_id,))
    return True
