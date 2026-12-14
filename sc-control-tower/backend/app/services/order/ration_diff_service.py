# -*- coding: utf-8 -*-
"""
配送差异单查询（特殊）服务
==========================
临时用于查询「配送差异」中**入库数量为 0**（即门店未收到货）的处理情况，
并支持把 `ipcmdb.rationdiff.locname` 打上标记，表示该差异已处理。

数据来源（主业务库 ipcmdb）：
  - 差异明细：ipcmdb.rationdiffitem（sheetid / outqty / inqty / entid）
  - 差异主表：ipcmdb.rationdiff（sheetid / refsheetid / inshopid / editdate /
              checkdate / rationtype / locname / entid）

查询口径沿用用户给定 SQL：
  SELECT i.sheetid, SUM(i.outqty) AS total_outqty, SUM(i.inqty) AS total_inqty,
         r.refsheetid, r.inshopid, r.editdate, r.checkdate, r.locname
  FROM rationdiffitem i LEFT JOIN rationdiff r ON r.sheetid = i.sheetid
  WHERE i.entid = '1' AND r.rationtype = 'I'
  GROUP BY i.sheetid, r.refsheetid, r.inshopid, r.editdate, r.checkdate, r.locname
  HAVING SUM(i.inqty) = 0;

标记口径：
  - 标记已处理：locname = '已处理 YYYY-MM-DD'（varchar(20)，长度截断保护）
  - 取消标记  ：locname = NULL
  - 「只看未处理」= locname IS NULL OR locname = ''

注意：locname 原本为「存货地名称」字段，当前全表均为 NULL，故借用作「已处理」标记。
"""
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

from app.core import database as db

logger = logging.getLogger(__name__)

T_ITEM = "ipcmdb.rationdiffitem"
T_DIFF = "ipcmdb.rationdiff"
ENT_ID = "1"

# locname 为 varchar(20)，标记文本不可超过 20 字符
_LOCNAME_MAX = 20
_MARK_PREFIX = "已处理"

_EMPTY: Dict[str, Any] = {"rows": [], "total": 0, "page": 1, "page_size": 50}

_GROUP = (
    "GROUP BY i.sheetid, r.refsheetid, r.inshopid, r.editdate, r.checkdate, r.locname "
    "HAVING SUM(i.inqty) = 0"
)
_SELECT_COLS = (
    "i.sheetid AS sheetid, "
    "SUM(i.outqty) AS total_outqty, "
    "SUM(i.inqty) AS total_inqty, "
    "r.refsheetid AS refsheetid, "
    "r.inshopid AS inshopid, "
    "r.editdate AS editdate, "
    "r.checkdate AS checkdate, "
    "r.locname AS locname"
)


# ---------------------------------------------------------------------------
# 工具
# ---------------------------------------------------------------------------
def _s(v: Any) -> str:
    return "" if v is None else str(v).strip()


def _to_float(v: Any) -> float:
    if v is None or v == "":
        return 0.0
    try:
        return float(str(v))
    except (TypeError, ValueError):
        return 0.0


def _dt(v: Any) -> str:
    if v is None:
        return ""
    if isinstance(v, datetime):
        return v.strftime("%Y-%m-%d %H:%M:%S")
    return _s(v)


def _where(sheetid: Optional[str], refsheetid: Optional[str],
           inshopid: Optional[str], only_unprocessed: bool):
    """构造 WHERE 附加条件与参数（基于别名的 LIKE 模糊匹配，空值忽略）。"""
    clauses: List[str] = ["i.entid = %s", "r.rationtype = 'I'"]
    args: List[Any] = [ENT_ID]

    sid = _s(sheetid)
    if sid:
        clauses.append("i.sheetid LIKE %s")
        args.append(f"%{sid}%")
    ref = _s(refsheetid)
    if ref:
        clauses.append("r.refsheetid LIKE %s")
        args.append(f"%{ref}%")
    shop = _s(inshopid)
    if shop:
        clauses.append("r.inshopid LIKE %s")
        args.append(f"%{shop}%")
    if only_unprocessed:
        clauses.append("(r.locname IS NULL OR r.locname = '')")

    return " WHERE " + " AND ".join(clauses), args


def _row_out(r: Dict[str, Any]) -> Dict[str, Any]:
    locname = _s(r.get("locname"))
    return {
        "sheetid": _s(r.get("sheetid")),
        "total_outqty": round(_to_float(r.get("total_outqty")), 3),
        "total_inqty": round(_to_float(r.get("total_inqty")), 3),
        "refsheetid": _s(r.get("refsheetid")),
        "inshopid": _s(r.get("inshopid")),
        "editdate": _dt(r.get("editdate")),
        "checkdate": _dt(r.get("checkdate")),
        "locname": locname,
        "processed": bool(locname),
    }


# ---------------------------------------------------------------------------
# 查询（分页）
# ---------------------------------------------------------------------------
def query(sheetid: Optional[str] = None, refsheetid: Optional[str] = None,
          inshopid: Optional[str] = None, only_unprocessed: bool = False,
          page: int = 1, page_size: int = 50) -> Dict[str, Any]:
    """按单据号 / 相关单号 / 门店号查询入库数量为 0 的配送差异，分页返回。"""
    page = max(1, int(page or 1))
    page_size = min(500, max(1, int(page_size or 50)))
    offset = (page - 1) * page_size

    where_sql, args = _where(sheetid, refsheetid, inshopid, only_unprocessed)

    count_sql = (
        f"SELECT COUNT(*) AS c FROM ("
        f"SELECT i.sheetid FROM {T_ITEM} i LEFT JOIN {T_DIFF} r "
        f"ON r.sheetid = i.sheetid{where_sql} {_GROUP}"
        f") t"
    )
    total_row = db.fetch_one(count_sql, tuple(args)) or {}
    total = int(total_row.get("c") or 0)

    data_sql = (
        f"SELECT {_SELECT_COLS} FROM {T_ITEM} i LEFT JOIN {T_DIFF} r "
        f"ON r.sheetid = i.sheetid{where_sql} {_GROUP} "
        f"ORDER BY r.editdate DESC, i.sheetid LIMIT %s OFFSET %s"
    )
    rows = db.fetch_all(data_sql, tuple(args) + (page_size, offset))

    return {
        "rows": [_row_out(r) for r in rows],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


# ---------------------------------------------------------------------------
# 标记 / 取消标记
# ---------------------------------------------------------------------------
def _mark_text() -> str:
    """生成标记文本：'已处理 YYYY-MM-DD'，超长截断到 20 字符。"""
    txt = f"{_MARK_PREFIX} {datetime.now().strftime('%Y-%m-%d')}"
    return txt[:_LOCNAME_MAX]


def mark(sheetids: Optional[List[str]], processed: bool = True,
         operator: str = "") -> Dict[str, Any]:
    """把给定单据号的 locname 打标记（processed=True）或清除标记（False）。

    返回 {"updated": 影响行数}。
    """
    ids = [s for s in dict.fromkeys(_s(x) for x in (sheetids or [])) if s]
    if not ids:
        return {"updated": 0}

    ph = ",".join(["%s"] * len(ids))
    if processed:
        sql = f"UPDATE {T_DIFF} SET locname = %s WHERE entid = %s AND sheetid IN ({ph})"
        args: tuple = (_mark_text(), ENT_ID, *ids)
    else:
        sql = f"UPDATE {T_DIFF} SET locname = NULL WHERE entid = %s AND sheetid IN ({ph})"
        args = (ENT_ID, *ids)

    n = db.execute(sql, args)
    logger.info(
        "配送差异标记: operator=%s processed=%s count=%s affected=%s",
        operator, processed, len(ids), n,
    )
    return {"updated": n}
