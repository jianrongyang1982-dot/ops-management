"""
MMS 2027 OTB 采买目标 · 文档持久化

- 复用 app.core.database.pool，不新建连接。
- 草稿 append-only：每次编辑写入 version_no+1 的新行，旧行置为 archived。
- 发布快照独立成行（status=published），永不覆盖。
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime
from typing import Any, Dict, List, Optional

from app.core.database import fetch_all, fetch_one, execute

from .engine import build_initial_doc, load_seed

DEFAULT_FISCAL_YEAR = 2027


def _dumps(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def _digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _row_doc(row: Dict[str, Any]) -> Dict[str, Any]:
    return json.loads(row["doc_json"])


# ---------------------------------------------------------------------------
# 文档
# ---------------------------------------------------------------------------
def get_doc(fiscal_year: int = DEFAULT_FISCAL_YEAR, create: bool = True) -> Optional[Dict[str, Any]]:
    row = fetch_one(
        "SELECT * FROM mms_otb_plan WHERE fiscal_year=%s AND status='draft' ORDER BY version_no DESC LIMIT 1",
        (fiscal_year,),
    )
    if row:
        return _row_doc(row)
    if not create:
        return None
    doc = build_initial_doc(load_seed())
    text = _dumps(doc)
    execute(
        "INSERT INTO mms_otb_plan (fiscal_year, version_no, status, doc_json, digest, created_by, created_time, updated_by, updated_time) "
        "VALUES (%s, %s, 'draft', %s, %s, 'system', NOW(), 'system', NOW())",
        (fiscal_year, 1, text, _digest(text)),
    )
    return doc


def get_doc_meta(fiscal_year: int = DEFAULT_FISCAL_YEAR) -> Dict[str, Any]:
    row = fetch_one(
        "SELECT id, version_no, status, updated_by, updated_time FROM mms_otb_plan "
        "WHERE fiscal_year=%s AND status='draft' ORDER BY version_no DESC LIMIT 1",
        (fiscal_year,),
    )
    if not row:
        return {"planId": 0, "versionNo": 0, "status": "none", "updatedBy": "", "updatedTime": ""}
    return {
        "planId": row["id"], "versionNo": row["version_no"], "status": row["status"],
        "updatedBy": row["updated_by"],
        "updatedTime": row["updated_time"].isoformat() if isinstance(row["updated_time"], datetime) else str(row["updated_time"]),
    }


def save_doc(doc: Dict[str, Any], operator: str, fiscal_year: int = DEFAULT_FISCAL_YEAR) -> int:
    """写入新版本草稿，返回新版本号。"""
    current = fetch_one(
        "SELECT id, version_no FROM mms_otb_plan WHERE fiscal_year=%s AND status='draft' ORDER BY version_no DESC LIMIT 1",
        (fiscal_year,),
    )
    next_version = int(current["version_no"]) + 1 if current else 1
    text = _dumps(doc)
    with _transaction() as conn:
        with conn.cursor() as cur:
            if current:
                cur.execute(
                    "UPDATE mms_otb_plan SET status='archived' WHERE id=%s",
                    (current["id"],),
                )
            cur.execute(
                "INSERT INTO mms_otb_plan (fiscal_year, version_no, status, doc_json, digest, created_by, created_time, updated_by, updated_time) "
                "VALUES (%s, %s, 'draft', %s, %s, %s, NOW(), %s, NOW())",
                (fiscal_year, next_version, text, _digest(text), operator, operator),
            )
    return next_version


def _transaction():
    from app.core.database import pool
    return pool.transaction()


def log_change(plan_id: int, sheet: str, cell_key: str, old_value: Any, new_value: Any,
               operator: str, result: str = "success", reason: str = "") -> None:
    execute(
        "INSERT INTO mms_otb_cell_log (plan_id, sheet, cell_key, old_value, new_value, operator, operated_at, result, reason) "
        "VALUES (%s, %s, %s, %s, %s, %s, NOW(), %s, %s)",
        (plan_id, sheet, cell_key, str(old_value or "")[:255], str(new_value or "")[:255],
         operator, result, reason[:255]),
    )


def audit_list(limit: int = 200) -> List[Dict[str, Any]]:
    rows = fetch_all(
        "SELECT id, plan_id, sheet, cell_key, old_value, new_value, operator, operated_at, result, reason "
        "FROM mms_otb_cell_log ORDER BY id DESC LIMIT %s",
        (limit,),
    )
    for row in rows:
        if isinstance(row.get("operated_at"), datetime):
            row["operated_at"] = row["operated_at"].isoformat()
    return rows


# ---------------------------------------------------------------------------
# 负责人
# ---------------------------------------------------------------------------
def owner_list() -> List[Dict[str, Any]]:
    return fetch_all(
        "SELECT usercode, user_name, category FROM mms_otb_owner WHERE status=1 ORDER BY user_name, category"
    )


def categories_of(usercode: str) -> List[str]:
    rows = fetch_all(
        "SELECT category FROM mms_otb_owner WHERE status=1 AND usercode=%s",
        (usercode,),
    )
    return [r["category"] for r in rows]


def save_owners(items: List[Dict[str, Any]], operator: str) -> int:
    count = 0
    for item in items:
        usercode = str(item.get("usercode") or "").strip()
        category = str(item.get("category") or "").strip()
        if not usercode or not category:
            continue
        execute(
            "INSERT INTO mms_otb_owner (usercode, user_name, category, status, updated_by, updated_time) "
            "VALUES (%s, %s, %s, 1, %s, NOW()) "
            "ON DUPLICATE KEY UPDATE user_name=VALUES(user_name), status=1, updated_by=VALUES(updated_by), updated_time=NOW()",
            (usercode, str(item.get("user_name") or item.get("userName") or ""), category, operator),
        )
        count += 1
    return count


# ---------------------------------------------------------------------------
# 导入批次 / 发布
# ---------------------------------------------------------------------------
def add_import_batch(plan_id: int, bu: str, rows: List[List[float]], file_name: str,
                     operator: str) -> str:
    batch_no = f"MMS-{datetime.now().strftime('%Y%m%d%H%M%S')}-{operator[-4:]}"
    total = sum(float(v or 0) for row in rows for v in row)
    execute(
        "INSERT INTO mms_otb_import_batch (plan_id, bu, batch_no, file_name, row_count, total_amount, payload_json, imported_by, imported_at) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, NOW())",
        (plan_id, bu, batch_no, file_name, len(rows), total, _dumps(rows), operator),
    )
    return batch_no


def publish(fiscal_year: int = DEFAULT_FISCAL_YEAR, operator: str = "system") -> int:
    doc = get_doc(fiscal_year)
    text = _dumps(doc)
    meta = get_doc_meta(fiscal_year)
    row = fetch_one(
        "SELECT id FROM mms_otb_plan WHERE fiscal_year=%s AND status='published' ORDER BY version_no DESC LIMIT 1",
        (fiscal_year,),
    )
    if row:
        execute(
            "UPDATE mms_otb_plan SET doc_json=%s, digest=%s, updated_by=%s, updated_time=NOW() WHERE id=%s",
            (text, _digest(text), operator, row["id"]),
        )
        return int(meta["versionNo"])
    execute(
        "INSERT INTO mms_otb_plan (fiscal_year, version_no, status, doc_json, digest, created_by, created_time, updated_by, updated_time) "
        "VALUES (%s, %s, 'published', %s, %s, %s, NOW(), %s, NOW())",
        (fiscal_year, meta["versionNo"], text, _digest(text), operator, operator),
    )
    return int(meta["versionNo"])
