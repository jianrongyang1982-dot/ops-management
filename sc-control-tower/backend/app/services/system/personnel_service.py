# -*- coding: utf-8 -*-
"""
人员查询（系统管理 → 人员查询）
================================
只读聚合 ERP 账号数据，供管理员查询人员并重置密码。

数据源：
  账号      ucsdb.account
               usercode / accountname / accounttype / gender / status
               empno / email / mobileno / entrydate / resigndate / createtime
  岗位      ucsdb.ent_account_dept_post（该账号的全部岗位，非仅主岗）
            → ucsdb.ent_post（postcode → postname）
            同一账号存在大量重复行，按岗位名去重后分别展示
  业务员工类型  bidb.ops_staff_type_cfg（postcode → staff_type_name）
            该表由 deploy/sql/bidb_staff_type_cfg.sql 建立，可能尚未部署；
            此时降级为空列表，不影响账号查询。

写操作：
  重置密码  ucsdb.account.pwd / salt（与登录链路一致的 SHA-256 双层哈希）
            统一重置为初始密码 DEFAULT_RESET_PASSWORD（默认 123456），
            并同步更新该账号全部主库行，保证任一候选行都能登录。
"""
from __future__ import annotations

import random
from typing import Any, Dict, List, Optional

from app.core.auth import hash_password
from app.core.database import execute, fetch_all, fetch_one

T_ACCOUNT = "ucsdb.account"
T_ADP = "ucsdb.ent_account_dept_post"
T_POST = "ucsdb.ent_post"
T_DEPT = "ucsdb.ent_dept"
T_DEPT_SHOP = "ucsdb.ent_dept_shop"
T_SHOP = "mdmbasedb.shop"
T_STAFF = "bidb.ops_staff_type_cfg"

#: 重置密码后的统一初始密码
DEFAULT_RESET_PASSWORD = "123456"

#: 账号类型字典（ucsdb.account.accounttype）
ACCOUNT_TYPE_LABELS = {0: "正式用户", 1: "临时用户", 9: "系统用户"}


def _s(val: Any) -> str:
    return "" if val is None else str(val).strip()


def _dt(val: Any) -> str:
    """日期/时间统一转字符串（仅取到日期部分）。"""
    if val is None:
        return ""
    return str(val)[:10]


def account_type_label(t: Any) -> str:
    try:
        n = int(t)
    except (TypeError, ValueError):
        return _s(t)
    return ACCOUNT_TYPE_LABELS.get(n, f"其他({n})")


# ---------------------------------------------------------------------------
# 岗位 / 员工类型 聚合
# ---------------------------------------------------------------------------
def _posts_map(codes: List[str]) -> Dict[str, List[str]]:
    """按账号聚合岗位名称（去重、主岗在前）。"""
    if not codes:
        return {}
    ph = ",".join(["%s"] * len(codes))
    rows = fetch_all(
        f"""
        SELECT e.usercode, p.postname, e.ismain
        FROM {T_ADP} e
        LEFT JOIN {T_POST} p ON p.postcode = e.postcode AND p.dbsplitcode = '1'
        WHERE e.dbsplitcode = '1' AND e.usercode IN ({ph})
        ORDER BY e.usercode, e.ismain DESC, e.id
        """,
        tuple(codes),
    )
    out: Dict[str, List[str]] = {}
    for r in rows:
        code = _s(r.get("usercode"))
        name = _s(r.get("postname"))
        if not code or not name:
            continue
        lst = out.setdefault(code, [])
        if name not in lst:  # 去重（同一岗位可能挂在多个部门下重复出现）
            lst.append(name)
    return out


def _shop_name_map(shop_ids: List[str]) -> Dict[str, str]:
    """门店编码 -> 门店名称（mdmbasedb.shop；查询异常时返回空）。"""
    if not shop_ids:
        return {}
    ph = ",".join(["%s"] * len(shop_ids))
    try:
        rows = fetch_all(
            f"SELECT shopid AS c, shopname AS n FROM {T_SHOP} WHERE shopid IN ({ph})",
            tuple(shop_ids),
        )
    except Exception:
        return {}
    return {_s(r.get("c")): _s(r.get("n")) for r in rows}


def _dept_shop_map(deptcodes: List[str]) -> Dict[str, List[str]]:
    """部门编码 -> 店权限列表（shopid；'ALL' 表示全部门店；查询异常时返回空）。"""
    if not deptcodes:
        return {}
    ph = ",".join(["%s"] * len(deptcodes))
    try:
        rows = fetch_all(
            f"""
            SELECT deptcode, shopid
            FROM {T_DEPT_SHOP}
            WHERE dbsplitcode = '1' AND deptcode IN ({ph})
            ORDER BY deptcode, shopid
            """,
            tuple(deptcodes),
        )
    except Exception:
        return {}
    raw: Dict[str, List[str]] = {}
    for r in rows:
        dc = _s(r.get("deptcode"))
        sid = _s(r.get("shopid"))
        if not dc or not sid:
            continue
        raw.setdefault(dc, []).append(sid)
    shop_ids = sorted({s for lst in raw.values() for s in lst if s != "ALL"})
    name_map = _shop_name_map(shop_ids)
    out: Dict[str, List[str]] = {}
    for dc, lst in raw.items():
        out[dc] = [
            "ALL" if s == "ALL" else (f"{s} {name_map[s]}".strip() if name_map.get(s) else s)
            for s in lst
        ]
    return out


def _depts_map(codes: List[str]) -> Dict[str, List[Dict[str, Any]]]:
    """按账号聚合部门（编码+名称）及店权限（去重、主岗部门在前）。"""
    if not codes:
        return {}
    ph = ",".join(["%s"] * len(codes))
    rows = fetch_all(
        f"""
        SELECT e.usercode, e.deptcode, d.deptname, e.ismain
        FROM {T_ADP} e
        LEFT JOIN {T_DEPT} d ON d.deptcode = e.deptcode AND d.dbsplitcode = '1'
        WHERE e.dbsplitcode = '1' AND e.usercode IN ({ph})
        ORDER BY e.usercode, e.ismain DESC, e.id
        """,
        tuple(codes),
    )
    out: Dict[str, List[Dict[str, Any]]] = {}
    seen: Dict[str, set] = {}
    for r in rows:
        code = _s(r.get("usercode"))
        deptcode = _s(r.get("deptcode"))
        name = _s(r.get("deptname"))
        if not code or not deptcode or not name:
            continue
        sset = seen.setdefault(code, set())
        if deptcode in sset:  # 同一部门可能挂多岗重复出现，去重
            continue
        sset.add(deptcode)
        out.setdefault(code, []).append(
            {"deptcode": deptcode, "deptname": name, "shops": [], "shop_count": 0, "all": False}
        )
    all_deptcodes = sorted({d["deptcode"] for lst in out.values() for d in lst})
    shopmap = _dept_shop_map(all_deptcodes)
    for lst in out.values():
        for d in lst:
            sc = shopmap.get(d["deptcode"], [])
            d["all"] = "ALL" in sc
            d["shops"] = [s for s in sc if s != "ALL"] if d["all"] else sc
            d["shop_count"] = len(d["shops"])
    return out


def _staff_types_map(codes: List[str]) -> Dict[str, List[str]]:
    """按账号聚合业务员工类型名称（来自岗位-类型映射表；表缺失时返回空）。"""
    if not codes:
        return {}
    ph = ",".join(["%s"] * len(codes))
    try:
        rows = fetch_all(
            f"""
            SELECT e.usercode, s.staff_type, s.staff_type_name
            FROM {T_ADP} e
            JOIN {T_STAFF} s ON s.postcode = e.postcode AND s.status = 1
            WHERE e.dbsplitcode = '1' AND e.usercode IN ({ph})
            ORDER BY e.usercode, s.staff_type
            """,
            tuple(codes),
        )
    except Exception:  # 表未建（尚未执行 bidb_staff_type_cfg.sql）→ 降级为空
        return {}
    out: Dict[str, List[str]] = {}
    for r in rows:
        code = _s(r.get("usercode"))
        name = _s(r.get("staff_type_name")) or _s(r.get("staff_type"))
        if not code or not name:
            continue
        lst = out.setdefault(code, [])
        if name not in lst:
            lst.append(name)
    return out


# ---------------------------------------------------------------------------
# 列表查询
# ---------------------------------------------------------------------------
def list_personnel(
    keyword: str = "",
    accounttype: Optional[int] = None,
    status: Optional[int] = None,
    page: int = 1,
    page_size: int = 20,
    postcodes: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """人员列表：账号 / 姓名过滤，按账号维度分页（同账号多行合并）。

    postcodes：按岗位编码集合过滤（含子树），命中任一岗位即纳入。
    """
    where = ["a.dbsplitcode = '1'"]
    params: List[Any] = []

    kw = _s(keyword)
    if kw:
        where.append("(a.usercode LIKE %s OR a.accountname LIKE %s)")
        params.extend([f"%{kw}%", f"%{kw}%"])
    if accounttype is not None and _s(accounttype) != "":
        where.append("a.accounttype = %s")
        params.append(int(accounttype))
    if status is not None and _s(status) != "":
        where.append("a.status = %s")
        params.append(int(status))
    codes = [_s(c) for c in (postcodes or []) if _s(c)]
    if codes:
        ph = ",".join(["%s"] * len(codes))
        where.append(
            f"EXISTS (SELECT 1 FROM {T_ADP} p WHERE p.usercode = a.usercode "
            f"AND p.dbsplitcode = '1' AND p.postcode IN ({ph}))"
        )
        params.extend(codes)
    wsql = " AND ".join(where)

    try:
        page = max(1, int(page or 1))
        page_size = int(page_size or 20)
    except (TypeError, ValueError):
        page, page_size = 1, 20
    page_size = max(1, min(page_size, 500))

    total = int(fetch_one(
        f"SELECT COUNT(DISTINCT a.usercode) AS n FROM {T_ACCOUNT} a WHERE {wsql}",
        tuple(params),
    )["n"])

    rows = fetch_all(
        f"""
        SELECT a.usercode,
               MAX(a.accountname)  AS accountname,
               MAX(a.accounttype)  AS accounttype,
               MAX(a.gender)       AS gender,
               MAX(a.status)       AS status,
               MAX(a.empno)        AS empno,
               MAX(a.email)        AS email,
               MAX(a.mobileno)     AS mobileno,
               MAX(a.entrydate)    AS entrydate,
               MAX(a.resigndate)   AS resigndate,
               MIN(a.createtime)   AS createtime
        FROM {T_ACCOUNT} a
        WHERE {wsql}
        GROUP BY a.usercode
        ORDER BY a.usercode
        LIMIT %s OFFSET %s
        """,
        tuple(params) + (page_size, (page - 1) * page_size),
    )

    codes = [_s(r.get("usercode")) for r in rows]
    posts_map = _posts_map(codes)
    depts_map = _depts_map(codes)
    staff_map = _staff_types_map(codes)

    items: List[Dict[str, Any]] = []
    for r in rows:
        code = _s(r.get("usercode"))
        items.append({
            "usercode": code,
            "accountname": _s(r.get("accountname")),
            "accounttype": int(r.get("accounttype") or 0),
            "accounttype_label": account_type_label(r.get("accounttype")),
            "gender": int(r.get("gender") or 0),
            "status": int(r.get("status") or 0),
            "empno": _s(r.get("empno")),
            "email": _s(r.get("email")),
            "mobileno": _s(r.get("mobileno")),
            "entrydate": _dt(r.get("entrydate")),
            "resigndate": _dt(r.get("resigndate")),
            "posts": posts_map.get(code, []),
            "depts": depts_map.get(code, []),
            "staff_types": staff_map.get(code, []),
        })

    return {"items": items, "total": total, "page": page, "page_size": page_size}


# ---------------------------------------------------------------------------
# 重置密码
# ---------------------------------------------------------------------------
def reset_password(usercode: str, operator: str = "") -> Dict[str, Any]:
    """将指定账号密码重置为统一初始密码（含新 salt），返回初始密码供提示。

    注意：会写入 ERP 账号表 ucsdb.account，属于敏感操作，仅管理员可调用。
    """
    uc = _s(usercode)
    if not uc:
        raise ValueError("账号不能为空")

    rows = fetch_all(
        f"SELECT id, usercode FROM {T_ACCOUNT} WHERE usercode = %s AND dbsplitcode = '1'",
        (uc,),
    )
    if not rows:
        raise ValueError("账户不存在")

    # 生成新 salt（与 pwd_tool.py 一致：6 位数字）
    salt = str(random.randint(0, 999999)).zfill(6)
    new_pwd = hash_password(uc, DEFAULT_RESET_PASSWORD, salt).upper()

    # 同步该账号全部主库行，保证任一候选行都能用初始密码登录
    execute(
        f"UPDATE {T_ACCOUNT} SET pwd = %s, salt = %s, modifier = %s, modifytime = NOW() "
        f"WHERE usercode = %s AND dbsplitcode = '1'",
        (new_pwd, salt, operator or uc, uc),
    )

    return {
        "usercode": uc,
        "updated": len(rows),
        "default_password": DEFAULT_RESET_PASSWORD,
    }


# ---------------------------------------------------------------------------
# 岗位查询（只读，ent_post；统一过滤 dbsplitcode='1'）
# ---------------------------------------------------------------------------
def _position_person_sets() -> Dict[str, set]:
    """各岗位编码 → 在 account(dbsplitcode=1) 范围内持有该岗位的去重账号集合。"""
    rows = fetch_all(
        f"""
        SELECT p.postcode AS postcode, p.usercode AS usercode
        FROM {T_ADP} p
        JOIN {T_ACCOUNT} a ON a.usercode = p.usercode AND a.dbsplitcode = '1'
        WHERE p.dbsplitcode = '1'
        """
    )
    m: Dict[str, set] = {}
    for r in rows:
        pc = _s(r.get("postcode"))
        uc = _s(r.get("usercode"))
        if not pc or not uc:
            continue
        m.setdefault(pc, set()).add(uc)
    return m


def list_positions(keyword: str = "") -> Dict[str, Any]:
    """岗位列表（只读）：按岗位编码/名称过滤，返回扁平列表供前端组树。

    count 为该岗位（含全部下级）覆盖的去重人数；total_accounts 为在册人员总数。
    """
    where = ["dbsplitcode = '1'"]
    params: List[Any] = []
    kw = _s(keyword)
    if kw:
        where.append("(postcode LIKE %s OR postname LIKE %s)")
        params.extend([f"%{kw}%", f"%{kw}%"])
    wsql = " AND ".join(where)

    rows = fetch_all(
        f"""
        SELECT postcode, postname, parentcode, postlevel, isdir, status
        FROM {T_POST}
        WHERE {wsql}
        ORDER BY codefullpath, postcode
        """,
        tuple(params),
    )
    # 全量岗位：上级名称映射 + 子级索引（避免过滤后上级/子树缺失）
    all_posts = fetch_all(
        f"SELECT postcode, postname, parentcode FROM {T_POST} WHERE dbsplitcode = '1'"
    )
    name_by_code = {_s(r.get("postcode")): _s(r.get("postname")) for r in all_posts}
    children: Dict[str, List[str]] = {}
    for r in all_posts:
        pc = _s(r.get("postcode"))
        pp = _s(r.get("parentcode"))
        if pc and pp and pp not in ("", "0"):
            children.setdefault(pp, []).append(pc)

    person_sets = _position_person_sets()

    def subtree_count(code: str) -> int:
        seen = set()
        persons: set = set()
        stack = [code]
        while stack:
            c = stack.pop()
            if not c or c in seen:
                continue
            seen.add(c)
            persons |= person_sets.get(c, set())
            stack.extend(children.get(c, []))
        return len(persons)

    items: List[Dict[str, Any]] = []
    for r in rows:
        pc = _s(r.get("parentcode"))
        code = _s(r.get("postcode"))
        items.append({
            "postcode": code,
            "postname": _s(r.get("postname")),
            "parentcode": pc,
            "parentname": "" if pc in ("", "0") else name_by_code.get(pc, ""),
            "postlevel": int(r.get("postlevel") or 0),
            "isdir": int(r.get("isdir") or 0),
            "status": int(r.get("status") or 0),
            "count": subtree_count(code),
        })

    total_accounts = int(fetch_one(
        f"SELECT COUNT(DISTINCT usercode) AS n FROM {T_ACCOUNT} WHERE dbsplitcode = '1'"
    )["n"])
    return {"items": items, "total": len(items), "total_accounts": total_accounts}
