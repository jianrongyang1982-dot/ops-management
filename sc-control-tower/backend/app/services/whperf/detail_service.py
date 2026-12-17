"""明细数据层服务（第二阶段）。

覆盖：
  · 员工定级       bidb.wh_perf_employee
  · 作业小组       bidb.wh_perf_team
  · 小组成员       bidb.wh_perf_team_member
  · 考勤与月度系数 bidb.wh_perf_attendance（资格×积分兑现，自动计算）
  · 作业量采集     bidb.wh_perf_workload（手工 / Excel 导入）

不建重复主数据：岗位/人员主数据只读 ucsdb；本层只存分配映射与名称快照。
表未建立时统一降级（list 返回 tableReady=false，写操作抛可读错误）。
"""
from __future__ import annotations

from io import BytesIO
from typing import Any, Dict, List, Optional, Tuple

from openpyxl import Workbook, load_workbook

from app.core import bidb_database as db

from .common import ci_get, is_missing_table_error, num, row_out, rows_out, s, to_int

T_EMP = "bidb.wh_perf_employee"
T_TEAM = "bidb.wh_perf_team"
T_TMEM = "bidb.wh_perf_team_member"
T_ATT = "bidb.wh_perf_attendance"
T_WL = "bidb.wh_perf_workload"
T_POST = "ucsdb.ent_post"
T_ACCOUNT = "ucsdb.account"

# 积分等级 → 兑现比例（来自制度：A=100% B=95% C=90% D=80% E=70% F=50% G=0%）
POINTS_RATIO = {"A": 1.0, "B": 0.95, "C": 0.9, "D": 0.8, "E": 0.7, "F": 0.5, "G": 0.0}


def _missing(msg: str) -> ValueError:
    return ValueError(msg + "（表尚未建立，请先执行 仓库计效系统_数据库变更_v2_明细表.sql）")


# ---------------------------------------------------------------------------
# 参数选项（只读主数据）
# ---------------------------------------------------------------------------
def post_options() -> List[Dict[str, Any]]:
    """P06 岗位树（WH 仓库岗位）下拉。"""
    try:
        rows = db.fetch_all(
            f"SELECT postcode, postname FROM {T_POST} "
            "WHERE postcode LIKE 'P06%' ORDER BY postcode"
        )
    except Exception:
        return []
    return [{"postcode": s(r.get("postcode")), "postname": s(r.get("postname"))} for r in rows]


# ---------------------------------------------------------------------------
# 员工定级
# ---------------------------------------------------------------------------
def employee_list(keyword: Optional[str] = None, bu_code: Optional[str] = None,
                  grade_code: Optional[str] = None, status: Optional[int] = None) -> Dict[str, Any]:
    clauses, params = [], []
    if keyword:
        kw = f"%{s(keyword)}%"
        clauses.append("(usercode LIKE %s OR accountname LIKE %s OR postname LIKE %s)")
        params.extend([kw, kw, kw])
    if bu_code:
        clauses.append("bu_code=%s"); params.append(s(bu_code))
    if grade_code:
        clauses.append("grade_code=%s"); params.append(s(grade_code))
    if status is not None:
        clauses.append("status=%s"); params.append(status)
    where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
    try:
        rows = db.fetch_all(f"SELECT * FROM {T_EMP}{where} ORDER BY bu_code, postcode, usercode", tuple(params))
    except Exception as exc:
        if is_missing_table_error(exc):
            return {"items": [], "total": 0, "tableReady": False, "message": "wh_perf_employee 表未建立"}
        raise
    items = rows_out(rows)
    return {"items": items, "total": len(items), "tableReady": True}


def _emp_norm(d: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "usercode": s(d.get("usercode")),
        "accountname": s(d.get("accountname")) or None,
        "postcode": s(d.get("postcode")) or None,
        "postname": s(d.get("postname")) or None,
        "grade_code": s(d.get("grade_code")) or None,
        "bu_code": s(d.get("bu_code")) or None,
        "warehouse_code": s(d.get("warehouse_code")) or None,
        "status": to_int(d.get("status"), 1),
        "remark": s(d.get("remark")) or None,
    }


def employee_save(data: Dict[str, Any], row_id: Optional[int] = None, user: str = "sys") -> Dict[str, Any]:
    d = _emp_norm(data)
    if not d["usercode"]:
        raise ValueError("员工工号不能为空")
    try:
        if row_id:
            db.execute(
                f"UPDATE {T_EMP} SET usercode=%s, accountname=%s, postcode=%s, postname=%s, "
                "grade_code=%s, bu_code=%s, warehouse_code=%s, status=%s, remark=%s, modifier=%s WHERE id=%s",
                (d["usercode"], d["accountname"], d["postcode"], d["postname"], d["grade_code"],
                 d["bu_code"], d["warehouse_code"], d["status"], d["remark"], user, row_id),
            )
            nid = row_id
        else:
            nid = db.insert(
                f"INSERT INTO {T_EMP} (usercode, accountname, postcode, postname, grade_code, bu_code, "
                "warehouse_code, status, remark, dbsplitcode, creator, modifier) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,'1',%s,%s)",
                (d["usercode"], d["accountname"], d["postcode"], d["postname"], d["grade_code"],
                 d["bu_code"], d["warehouse_code"], d["status"], d["remark"], user, user),
            )
    except Exception as exc:
        if is_missing_table_error(exc):
            raise _missing("员工定级保存失败")
        if "Duplicate" in str(exc) or "1062" in str(exc):
            raise ValueError(f"员工 {d['usercode']} 在该 BU 下已存在")
        raise
    return row_out(db.fetch_one(f"SELECT * FROM {T_EMP} WHERE id=%s", (nid,)))  # type: ignore


def employee_delete(row_id: int) -> Dict[str, Any]:
    return {"id": row_id, "deleted": db.execute(f"DELETE FROM {T_EMP} WHERE id=%s", (row_id,))}


# ---------------------------------------------------------------------------
# 作业小组
# ---------------------------------------------------------------------------
def team_list(keyword: Optional[str] = None, post_code: Optional[str] = None,
              bu_code: Optional[str] = None) -> Dict[str, Any]:
    clauses, params = [], []
    if keyword:
        kw = f"%{s(keyword)}%"
        clauses.append("(team_code LIKE %s OR team_name LIKE %s)")
        params.extend([kw, kw])
    if post_code:
        clauses.append("post_code=%s"); params.append(s(post_code))
    if bu_code:
        clauses.append("bu_code=%s"); params.append(s(bu_code))
    where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
    try:
        rows = db.fetch_all(f"SELECT * FROM {T_TEAM}{where} ORDER BY bu_code, post_code, team_code", tuple(params))
        # 附带成员数
        cnt = {}
        if rows:
            try:
                ids = [r["id"] for r in rows]
                ph = ",".join(["%s"] * len(ids))
                mc = db.fetch_all(
                    f"SELECT team_id, COUNT(*) AS n FROM {T_TMEM} WHERE team_id IN ({ph}) AND status=1 GROUP BY team_id",
                    tuple(ids),
                )
                cnt = {r["team_id"]: r["n"] for r in mc}
            except Exception:
                cnt = {}
    except Exception as exc:
        if is_missing_table_error(exc):
            return {"items": [], "total": 0, "tableReady": False, "message": "wh_perf_team 表未建立"}
        raise
    items = rows_out(rows)
    for it in items:
        it["member_count"] = cnt.get(it["id"], 0)
    return {"items": items, "total": len(items), "tableReady": True}


def team_save(data: Dict[str, Any], row_id: Optional[int] = None, user: str = "sys") -> Dict[str, Any]:
    code = s(data.get("team_code"))
    name = s(data.get("team_name"))
    if not code or not name:
        raise ValueError("小组编码与名称不能为空")
    vals = (code, name, s(data.get("post_code")) or None, s(data.get("post_name")) or None,
            s(data.get("bu_code")) or None, s(data.get("warehouse_code")) or None,
            s(data.get("team_type")) or None, to_int(data.get("status"), 1), s(data.get("remark")) or None)
    try:
        if row_id:
            db.execute(
                f"UPDATE {T_TEAM} SET team_code=%s, team_name=%s, post_code=%s, post_name=%s, bu_code=%s, "
                "warehouse_code=%s, team_type=%s, status=%s, remark=%s, modifier=%s WHERE id=%s",
                vals + (user, row_id),
            )
            nid = row_id
        else:
            nid = db.insert(
                f"INSERT INTO {T_TEAM} (team_code, team_name, post_code, post_name, bu_code, warehouse_code, "
                "team_type, status, remark, dbsplitcode, creator, modifier) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,'1',%s,%s)",
                vals + (user, user),
            )
    except Exception as exc:
        if is_missing_table_error(exc):
            raise _missing("小组保存失败")
        if "Duplicate" in str(exc) or "1062" in str(exc):
            raise ValueError(f"小组编码 {code} 已存在")
        raise
    return row_out(db.fetch_one(f"SELECT * FROM {T_TEAM} WHERE id=%s", (nid,)))  # type: ignore


def team_delete(row_id: int) -> Dict[str, Any]:
    try:
        db.execute(f"DELETE FROM {T_TMEM} WHERE team_id=%s", (row_id,))
    except Exception:
        pass
    return {"id": row_id, "deleted": db.execute(f"DELETE FROM {T_TEAM} WHERE id=%s", (row_id,))}


def team_members(team_id: int) -> Dict[str, Any]:
    try:
        rows = db.fetch_all(
            f"SELECT * FROM {T_TMEM} WHERE team_id=%s ORDER BY role DESC, usercode", (team_id,)
        )
    except Exception as exc:
        if is_missing_table_error(exc):
            return {"items": [], "tableReady": False}
        raise
    return {"items": rows_out(rows), "tableReady": True}


def team_member_save(team_id: int, items: List[Dict[str, Any]], user: str = "sys") -> Dict[str, Any]:
    """全量替换某小组的成员。"""
    team = db.fetch_one(f"SELECT team_code FROM {T_TEAM} WHERE id=%s", (team_id,))
    team_code = s(team.get("team_code")) if team else None
    try:
        with db.transaction() as conn:
            with conn.cursor() as cur:
                cur.execute(f"DELETE FROM {T_TMEM} WHERE team_id=%s", (team_id,))
                for it in items or []:
                    uc = s(it.get("usercode"))
                    if not uc:
                        continue
                    cur.execute(
                        f"INSERT INTO {T_TMEM} (team_id, team_code, usercode, accountname, role, status, "
                        "dbsplitcode, creator, modifier) VALUES (%s,%s,%s,%s,%s,%s,'1',%s,%s)",
                        (team_id, team_code, uc, s(it.get("accountname")) or None,
                         s(it.get("role")) or "member", to_int(it.get("status"), 1), user, user),
                    )
    except Exception as exc:
        if is_missing_table_error(exc):
            raise _missing("小组成员保存失败")
        raise
    return {"team_id": team_id, "count": len(items or [])}


# ---------------------------------------------------------------------------
# 考勤与月度系数
# ---------------------------------------------------------------------------
def compute_factor(days: Any, leave_days: Any, leave_times: Any, unapproved: Any,
                   probation: Any, points_level: Any) -> Tuple[int, float]:
    """按制度计算 (是否具备资格, 月度系数)。

    归零条件（资格=0）：试用期内 / 请假>3天 或 请假>2次 / 未批准缺勤>0。
    具备资格时：系数 = 积分兑现比例（A=1.0 … G=0）。
    """
    if to_int(probation, 0) == 1:
        return 0, 0.0
    if num(leave_days) > 3 or to_int(leave_times) > 2:
        return 0, 0.0
    if to_int(unapproved) > 0:
        return 0, 0.0
    lvl = s(points_level).upper()
    ratio = POINTS_RATIO.get(lvl, 1.0)
    return 1, ratio


def attendance_list(period: Optional[str] = None, keyword: Optional[str] = None) -> Dict[str, Any]:
    clauses, params = [], []
    if period:
        clauses.append("period=%s"); params.append(s(period))
    if keyword:
        kw = f"%{s(keyword)}%"
        clauses.append("(usercode LIKE %s OR accountname LIKE %s)")
        params.extend([kw, kw])
    where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
    try:
        rows = db.fetch_all(f"SELECT * FROM {T_ATT}{where} ORDER BY period DESC, usercode", tuple(params))
    except Exception as exc:
        if is_missing_table_error(exc):
            return {"items": [], "total": 0, "tableReady": False, "message": "wh_perf_attendance 表未建立"}
        raise
    items = rows_out(rows)
    return {"items": items, "total": len(items), "tableReady": True}


def attendance_save(data: Dict[str, Any], user: str = "sys") -> Dict[str, Any]:
    period = s(data.get("period"))
    uc = s(data.get("usercode"))
    if not period or not uc:
        raise ValueError("期间与工号不能为空")
    eligible, factor = compute_factor(data.get("attendance_days"), data.get("leave_days"),
                                      data.get("leave_times"), data.get("unapproved_absent"),
                                      data.get("probation"), data.get("points_level"))
    # 若显式传入 monthly_factor，则以手工值为准
    if data.get("monthly_factor") is not None and str(data.get("monthly_factor")) != "":
        factor = num(data.get("monthly_factor"))
        eligible = 1 if factor > 0 else 0
    try:
        exist = db.fetch_one(f"SELECT id FROM {T_ATT} WHERE period=%s AND usercode=%s", (period, uc))
        vals = (period, uc, s(data.get("accountname")) or None, num(data.get("attendance_days")),
                num(data.get("leave_days")), to_int(data.get("leave_times")),
                to_int(data.get("unapproved_absent")), to_int(data.get("probation"), 0),
                s(data.get("points_level")) or None, factor, eligible, s(data.get("remark")) or None)
        if exist:
            db.execute(
                f"UPDATE {T_ATT} SET period=%s, usercode=%s, accountname=%s, attendance_days=%s, leave_days=%s, "
                "leave_times=%s, unapproved_absent=%s, probation=%s, points_level=%s, monthly_factor=%s, "
                "eligible=%s, remark=%s, modifier=%s WHERE id=%s",
                vals + (user, exist["id"]),
            )
            nid = exist["id"]
        else:
            nid = db.insert(
                f"INSERT INTO {T_ATT} (period, usercode, accountname, attendance_days, leave_days, leave_times, "
                "unapproved_absent, probation, points_level, monthly_factor, eligible, remark, dbsplitcode, "
                "creator, modifier) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'1',%s,%s)",
                vals + (user, user),
            )
    except Exception as exc:
        if is_missing_table_error(exc):
            raise _missing("考勤保存失败")
        raise
    return row_out(db.fetch_one(f"SELECT * FROM {T_ATT} WHERE id=%s", (nid,)))  # type: ignore


def attendance_delete(row_id: int) -> Dict[str, Any]:
    return {"id": row_id, "deleted": db.execute(f"DELETE FROM {T_ATT} WHERE id=%s", (row_id,))}


def attendance_factor_preview(data: Dict[str, Any]) -> Dict[str, Any]:
    eligible, factor = compute_factor(data.get("attendance_days"), data.get("leave_days"),
                                      data.get("leave_times"), data.get("unapproved_absent"),
                                      data.get("probation"), data.get("points_level"))
    return {"eligible": eligible, "monthly_factor": factor}


# ---------------------------------------------------------------------------
# 作业量
# ---------------------------------------------------------------------------
def workload_list(period: Optional[str] = None, post_code: Optional[str] = None,
                  scope: Optional[str] = None, bu_code: Optional[str] = None,
                  keyword: Optional[str] = None) -> Dict[str, Any]:
    clauses, params = [], []
    if period:
        clauses.append("period=%s"); params.append(s(period))
    if post_code:
        clauses.append("post_code=%s"); params.append(s(post_code))
    if scope:
        clauses.append("scope=%s"); params.append(s(scope))
    if bu_code:
        clauses.append("bu_code=%s"); params.append(s(bu_code))
    if keyword:
        kw = f"%{s(keyword)}%"
        clauses.append("(ref_code LIKE %s OR ref_name LIKE %s)")
        params.extend([kw, kw])
    where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
    try:
        rows = db.fetch_all(f"SELECT * FROM {T_WL}{where} ORDER BY period DESC, post_code, ref_code", tuple(params))
    except Exception as exc:
        if is_missing_table_error(exc):
            return {"items": [], "total": 0, "tableReady": False, "message": "wh_perf_workload 表未建立"}
        raise
    items = rows_out(rows)
    return {"items": items, "total": len(items), "tableReady": True}


def workload_save(data: Dict[str, Any], row_id: Optional[int] = None, user: str = "sys") -> Dict[str, Any]:
    period = s(data.get("period"))
    post = s(data.get("post_code"))
    if not period or not post:
        raise ValueError("期间与岗位编码不能为空")
    vals = (period, s(data.get("bu_code")) or None, post, s(data.get("post_name")) or None,
            s(data.get("scope")) or "个人", s(data.get("ref_code")) or None, s(data.get("ref_name")) or None,
            s(data.get("category")) or None, s(data.get("brand")) or None, s(data.get("line")) or None,
            num(data.get("qty")), s(data.get("unit")) or None, s(data.get("remark")) or None)
    try:
        if row_id:
            db.execute(
                f"UPDATE {T_WL} SET period=%s, bu_code=%s, post_code=%s, post_name=%s, scope=%s, ref_code=%s, "
                "ref_name=%s, category=%s, brand=%s, line=%s, qty=%s, unit=%s, remark=%s, modifier=%s WHERE id=%s",
                vals + (user, row_id),
            )
            nid = row_id
        else:
            nid = db.insert(
                f"INSERT INTO {T_WL} (period, bu_code, post_code, post_name, scope, ref_code, ref_name, category, "
                "brand, line, qty, unit, remark, dbsplitcode, creator, modifier) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'1',%s,%s)",
                vals + (user, user),
            )
    except Exception as exc:
        if is_missing_table_error(exc):
            raise _missing("作业量保存失败")
        raise
    return row_out(db.fetch_one(f"SELECT * FROM {T_WL} WHERE id=%s", (nid,)))  # type: ignore


def workload_delete(row_id: int) -> Dict[str, Any]:
    return {"id": row_id, "deleted": db.execute(f"DELETE FROM {T_WL} WHERE id=%s", (row_id,))}


# ---------------------------------------------------------------------------
# Excel 导入
# ---------------------------------------------------------------------------
def _header_map(headers: List[Any], aliases: Dict[str, List[str]]) -> Dict[str, int]:
    norm = [s(h).lower() for h in headers]
    mapping: Dict[str, int] = {}
    for field, names in aliases.items():
        for i, h in enumerate(norm):
            if h in [n.lower() for n in names]:
                mapping[field] = i
                break
    return mapping


def attendance_template() -> bytes:
    wb = Workbook(); ws = wb.active; ws.title = "考勤"
    ws.append(["period", "usercode", "accountname", "attendance_days", "leave_days",
               "leave_times", "unapproved_absent", "probation", "points_level", "remark"])
    ws.append(["2026-12", "示例工号", "张三", 22, 0, 0, 0, 0, "A", ""])
    stream = BytesIO(); wb.save(stream); return stream.getvalue()


def attendance_import(content: bytes, user: str = "sys") -> Dict[str, Any]:
    wb = load_workbook(BytesIO(content), data_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        raise ValueError("Excel 为空")
    aliases = {
        "period": ["period", "期间", "月份"], "usercode": ["usercode", "工号", "员工工号"],
        "accountname": ["accountname", "姓名"], "attendance_days": ["attendance_days", "出勤天数"],
        "leave_days": ["leave_days", "请假天数"], "leave_times": ["leave_times", "请假次数"],
        "unapproved_absent": ["unapproved_absent", "未批准缺勤", "未批准缺勤次数"],
        "probation": ["probation", "试用期"], "points_level": ["points_level", "积分等级", "等级"],
        "remark": ["remark", "备注"],
    }
    hmap = _header_map([c for c in rows[0]], aliases)
    if "usercode" not in hmap or "period" not in hmap:
        raise ValueError("Excel 缺少 period(期间) 或 usercode(工号) 列")
    ok, errors = 0, []
    for idx, r in enumerate(rows[1:], start=2):
        if not r or all(c is None or s(c) == "" for c in r):
            continue
        def g(field):
            i = hmap.get(field)
            return r[i] if i is not None and i < len(r) else None
        try:
            attendance_save({
                "period": g("period"), "usercode": g("usercode"), "accountname": g("accountname"),
                "attendance_days": g("attendance_days"), "leave_days": g("leave_days"),
                "leave_times": g("leave_times"), "unapproved_absent": g("unapproved_absent"),
                "probation": g("probation"), "points_level": g("points_level"), "remark": g("remark"),
            }, user)
            ok += 1
        except Exception as exc:
            errors.append({"row": idx, "error": str(exc)})
    return {"imported": ok, "failed": len(errors), "errors": errors[:50]}


def workload_template() -> bytes:
    wb = Workbook(); ws = wb.active; ws.title = "作业量"
    ws.append(["period", "bu_code", "post_code", "post_name", "scope", "ref_code", "ref_name",
               "category", "brand", "line", "qty", "unit", "remark"])
    ws.append(["2026-12", "MMS", "P06-WH-PICK", "Picking", "个人", "示例工号", "张三",
               "CAT1", "BR1", "L1", 100, "Pcs", ""])
    stream = BytesIO(); wb.save(stream); return stream.getvalue()


def workload_import(content: bytes, user: str = "sys") -> Dict[str, Any]:
    wb = load_workbook(BytesIO(content), data_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        raise ValueError("Excel 为空")
    aliases = {
        "period": ["period", "期间", "月份"], "bu_code": ["bu_code", "bu", "主体"],
        "post_code": ["post_code", "岗位编码", "岗位"], "post_name": ["post_name", "岗位名称"],
        "scope": ["scope", "维度", "计费维度"], "ref_code": ["ref_code", "工号", "小组编码", "对象编码"],
        "ref_name": ["ref_name", "姓名", "小组名称", "对象名称"],
        "category": ["category", "品类"], "brand": ["brand", "品牌"], "line": ["line", "线"],
        "qty": ["qty", "作业量", "数量"], "unit": ["unit", "单位"], "remark": ["remark", "备注"],
    }
    hmap = _header_map([c for c in rows[0]], aliases)
    if "post_code" not in hmap or "period" not in hmap or "qty" not in hmap:
        raise ValueError("Excel 缺少 period(期间) / post_code(岗位编码) / qty(作业量) 列")
    ok, errors = 0, []
    for idx, r in enumerate(rows[1:], start=2):
        if not r or all(c is None or s(c) == "" for c in r):
            continue
        def g(field):
            i = hmap.get(field)
            return r[i] if i is not None and i < len(r) else None
        try:
            workload_save({k: g(k) for k in aliases.keys()}, None, user)
            ok += 1
        except Exception as exc:
            errors.append({"row": idx, "error": str(exc)})
    return {"imported": ok, "failed": len(errors), "errors": errors[:50]}
