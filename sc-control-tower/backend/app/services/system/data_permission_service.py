# -*- coding: utf-8 -*-
"""
数据权限管理（系统管理 → 数据权限管理）
=========================================
人员维度的品类 / 品牌授权，全局生效（不分财年、不分 BU）。

表：
  bidb.ops_user_category  人员 → 品类
  bidb.ops_user_brand     人员 → 品牌

说明：
  - 授权口径为「覆盖式保存」：保存时先清空该人员旧授权，再写入本次勾选结果；
    这样取消勾选才能生效（新增/删除混合的差量算法容易漏删）。
  - 品类源：mdmbasedb.category 的 3 位业务品类，按 categoryid 去重（主数据存在重复行）。
  - 品牌源：mdmbasedb.brand（dbsplitcode=1），按品牌名去重。
  - 岗位：ucsdb.account → ent_account_dept_post(ismain=1) → ent_post，与 OTB 口径一致。
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from app.core.database import execute, fetch_all, fetch_one, pool

T_CAT = "bidb.ops_user_category"
T_BRAND = "bidb.ops_user_brand"
T_ACCOUNT = "ucsdb.account"

_SCHEMA = "bidb"


def _assert_ready() -> None:
    """表未建时给出可执行的提示，而不是抛 1054。"""
    try:
        fetch_one(f"SELECT COUNT(*) AS n FROM {T_CAT} LIMIT 1")
        fetch_one(f"SELECT COUNT(*) AS n FROM {T_BRAND} LIMIT 1")
    except Exception as exc:  # noqa: BLE001
        raise RuntimeError("数据权限数据表尚未创建，请先执行 deploy/sql/bidb_data_permission.sql") from exc


def _s(val: Any) -> str:
    return "" if val is None else str(val).strip()


# ---------------------------------------------------------------------------
# 下拉数据
# ---------------------------------------------------------------------------
def user_options(keyword: str = "", limit: int = 100) -> List[Dict[str, Any]]:
    kw = f"%{_s(keyword)}%"
    rows = fetch_all(
        f"SELECT usercode, accountname FROM {T_ACCOUNT} "
        "WHERE dbsplitcode='1' AND (usercode LIKE %s OR accountname LIKE %s) "
        "ORDER BY usercode LIMIT %s",
        (kw, kw, limit),
    )
    return [{"usercode": _s(r.get("usercode")), "accountname": _s(r.get("accountname"))} for r in rows]


def resolve_position(usercode: str) -> str:
    """主岗位名称：ucsdb.account → ent_account_dept_post(ismain=1) → ent_post。"""
    rows = fetch_all(
        "SELECT p.postname FROM ucsdb.account a "
        "LEFT JOIN ucsdb.ent_account_dept_post e ON e.usercode=a.usercode AND e.dbsplitcode='1' "
        "LEFT JOIN ucsdb.ent_post p ON p.postcode=e.postcode AND p.dbsplitcode='1' "
        "WHERE a.usercode=%s AND a.dbsplitcode='1' ORDER BY e.ismain DESC, a.id",
        (usercode,),
    )
    names = []
    for r in rows:
        name = _s(r.get("postname"))
        if name and name not in names:
            names.append(name)
    return " / ".join(names)


def category_options(keyword: str = "") -> List[Dict[str, Any]]:
    """品类下拉：3 位业务品类，按 categoryid 去重（主数据有重复行）。"""
    rows = fetch_all(
        "SELECT categoryid, categoryname, note FROM mdmbasedb.category "
        "WHERE dbsplitcode='1' AND LENGTH(categoryid)=3 AND `id` IN "
        "(SELECT MIN(`id`) FROM mdmbasedb.category WHERE dbsplitcode='1' GROUP BY categoryid) "
        "ORDER BY categoryid"
    )
    kw = _s(keyword).upper()
    out: List[Dict[str, Any]] = []
    seen = set()
    for r in rows:
        cid = _s(r.get("categoryid"))
        if not cid or cid in seen:
            continue
        seen.add(cid)
        name = _s(r.get("categoryname"))
        note = _s(r.get("note"))
        if kw and kw not in cid.upper() and kw not in name.upper() and kw not in note.upper():
            continue
        out.append({"categoryid": cid, "categoryname": name, "note": note})
    return out


def brand_options(keyword: str = "") -> List[Dict[str, Any]]:
    """品牌下拉：mdmbasedb.brand，按品牌名去重。"""
    rows = fetch_all(
        "SELECT brandid, brandname, note FROM mdmbasedb.brand "
        "WHERE dbsplitcode='1' ORDER BY brandid"
    )
    kw = _s(keyword).upper()
    out: List[Dict[str, Any]] = []
    seen = set()
    for r in rows:
        name = _s(r.get("brandname"))
        if not name or name in seen:
            continue
        seen.add(name)
        note = _s(r.get("note"))
        if kw and kw not in name.upper() and kw not in note.upper() and kw not in _s(r.get("brandid")).upper():
            continue
        out.append({"brand_name": name, "brandid": _s(r.get("brandid")), "note": note})
    return out


# ---------------------------------------------------------------------------
# 查询
# ---------------------------------------------------------------------------
def _users_with_permission(keyword: str = "") -> List[Dict[str, Any]]:
    """有授权记录的人员（两张表并集）。"""
    kw = f"%{_s(keyword)}%"
    return fetch_all(
        f"SELECT u.usercode, MAX(u.accountname) AS accountname, MIN(u.createtime) AS createtime, "
        f"       MAX(u.creator) AS creator "
        f"FROM (SELECT usercode, accountname, createtime, creator FROM {T_CAT} "
        f"      UNION ALL SELECT usercode, accountname, createtime, creator FROM {T_BRAND}) u "
        "WHERE u.usercode LIKE %s OR u.accountname LIKE %s "
        "GROUP BY u.usercode ORDER BY u.usercode",
        (kw, kw),
    )


def list_users(keyword: str = "", page: int = 1, page_size: int = 20) -> Dict[str, Any]:
    """列表：每个人员一行，附带授权品类 / 品牌明细（服务端分页）。"""
    _assert_ready()
    users_all = _users_with_permission(keyword)
    total = len(users_all)
    try:
        page = max(1, int(page or 1))
        page_size = int(page_size or 20)
    except (TypeError, ValueError):
        page, page_size = 1, 20
    if page_size > 0:
        start = (page - 1) * page_size
        users = users_all[start:start + page_size]
    else:
        users = users_all
    if not users:
        return {"items": [], "total": total}
    codes = [u["usercode"] for u in users]
    ph = ",".join(["%s"] * len(codes))

    cats = fetch_all(
        f"SELECT usercode, categoryid, category_name, category_name_en, status FROM {T_CAT} "
        f"WHERE usercode IN ({ph}) ORDER BY categoryid",
        tuple(codes),
    )
    brands = fetch_all(
        f"SELECT usercode, brandid, brand_name, brand_note, status FROM {T_BRAND} "
        f"WHERE usercode IN ({ph}) ORDER BY brand_name",
        tuple(codes),
    )
    posts = fetch_all(
        "SELECT a.usercode, p.postname, e.ismain FROM ucsdb.account a "
        "LEFT JOIN ucsdb.ent_account_dept_post e ON e.usercode=a.usercode AND e.dbsplitcode='1' "
        "LEFT JOIN ucsdb.ent_post p ON p.postcode=e.postcode AND p.dbsplitcode='1' "
        f"WHERE a.dbsplitcode='1' AND a.usercode IN ({ph}) "
        "ORDER BY a.usercode, e.ismain DESC, a.id",
        tuple(codes),
    )

    cat_map: Dict[str, List[Dict[str, Any]]] = {}
    for r in cats:
        cat_map.setdefault(_s(r["usercode"]), []).append({
            "categoryid": _s(r.get("categoryid")),
            "categoryname": _s(r.get("category_name")),
            "categoryname_en": _s(r.get("category_name_en")),
            "status": int(r.get("status") or 1),
        })
    brand_map: Dict[str, List[Dict[str, Any]]] = {}
    for r in brands:
        brand_map.setdefault(_s(r["usercode"]), []).append({
            "brandid": _s(r.get("brandid")),
            "brand_name": _s(r.get("brand_name")),
            "brand_note": _s(r.get("brand_note")),
            "status": int(r.get("status") or 1),
        })
    post_map: Dict[str, str] = {}
    for r in posts:
        code = _s(r.get("usercode"))
        name = _s(r.get("postname"))
        if not code or not name:
            continue
        names = post_map.get(code)
        if names is None:
            post_map[code] = name
        elif name not in names.split(" / "):
            post_map[code] = f"{names} / {name}"

    items = []
    for u in users:
        code = _s(u["usercode"])
        items.append({
            "usercode": code,
            "accountname": _s(u.get("accountname")),
            "postname": post_map.get(code, ""),
            "categories": cat_map.get(code, []),
            "brands": brand_map.get(code, []),
            "category_count": len(cat_map.get(code, [])),
            "brand_count": len(brand_map.get(code, [])),
            "creator": _s(u.get("creator")),
            "createtime": u.get("createtime"),
        })
    return {"items": items, "total": total}


def get_user(usercode: str) -> Dict[str, Any]:
    """单个人员的授权明细（编辑回显）。"""
    _assert_ready()
    code = _s(usercode)
    account = fetch_one(
        f"SELECT usercode, accountname FROM {T_ACCOUNT} WHERE usercode=%s AND dbsplitcode='1' LIMIT 1",
        (code,),
    )
    cats = fetch_all(
        f"SELECT categoryid, category_name, category_name_en FROM {T_CAT} WHERE usercode=%s ORDER BY categoryid",
        (code,),
    )
    brands = fetch_all(
        f"SELECT brandid, brand_name, brand_note FROM {T_BRAND} WHERE usercode=%s ORDER BY brand_name",
        (code,),
    )
    return {
        "usercode": code,
        "accountname": _s(account.get("accountname")) if account else "",
        "postname": resolve_position(code),
        "categoryids": [_s(r["categoryid"]) for r in cats],
        "categories": [
            {"categoryid": _s(r["categoryid"]), "categoryname": _s(r.get("category_name")),
             "categoryname_en": _s(r.get("category_name_en"))}
            for r in cats
        ],
        "brands": [
            {"brandid": _s(r.get("brandid")), "brand_name": _s(r.get("brand_name")),
             "brand_note": _s(r.get("brand_note"))}
            for r in brands
        ],
    }


# ---------------------------------------------------------------------------
# 保存 / 删除
# ---------------------------------------------------------------------------
def save_user(payload: Dict[str, Any], operator: str) -> Dict[str, Any]:
    """覆盖式保存：先清空该人员旧授权，再写入本次结果（同一事务）。"""
    _assert_ready()
    code = _s(payload.get("usercode"))
    if not code:
        raise ValueError("人员不能为空")

    account = fetch_one(
        f"SELECT accountname FROM {T_ACCOUNT} WHERE usercode=%s AND dbsplitcode='1' LIMIT 1",
        (code,),
    )
    accountname = _s(account.get("accountname")) if account else _s(payload.get("accountname"))

    cats = payload.get("categories") or []
    brands = payload.get("brands") or []

    with pool.transaction() as conn:
        with conn.cursor() as cur:
            cur.execute(f"DELETE FROM {T_CAT} WHERE usercode=%s", (code,))
            cur.execute(f"DELETE FROM {T_BRAND} WHERE usercode=%s", (code,))

            for c in cats:
                cid = _s(c.get("categoryid"))
                if not cid:
                    continue
                cur.execute(
                    f"INSERT INTO {T_CAT} (usercode, accountname, categoryid, category_name, "
                    "category_name_en, status, creator, modifier) VALUES (%s,%s,%s,%s,%s,1,%s,%s)",
                    (code, accountname, cid, _s(c.get("categoryname")),
                     _s(c.get("categoryname_en")), operator, operator),
                )
            for b in brands:
                name = _s(b.get("brand_name"))
                if not name:
                    continue
                cur.execute(
                    f"INSERT INTO {T_BRAND} (usercode, accountname, brandid, brand_name, brand_note, "
                    "status, creator, modifier) VALUES (%s,%s,%s,%s,%s,1,%s,%s)",
                    (code, accountname, _s(b.get("brandid")) or None, name,
                     _s(b.get("brand_note")) or None, operator, operator),
                )

    return {"ok": True, "usercode": code, "categories": len(cats), "brands": len(brands)}


def delete_user(usercode: str) -> Dict[str, Any]:
    """清空某人员的全部数据授权。"""
    _assert_ready()
    code = _s(usercode)
    if not code:
        raise ValueError("人员不能为空")
    removed = execute(f"DELETE FROM {T_CAT} WHERE usercode=%s", (code,))
    removed += execute(f"DELETE FROM {T_BRAND} WHERE usercode=%s", (code,))
    return {"ok": True, "removed": removed}


# ---------------------------------------------------------------------------
# 供其他模块调用：取某人员被授权的品类 / 品牌
# ---------------------------------------------------------------------------
def allowed_categories(usercode: str) -> Optional[List[str]]:
    """返回授权品类编码列表；未配置任何品类授权时返回 None（表示不限制）。"""
    try:
        rows = fetch_all(f"SELECT categoryid FROM {T_CAT} WHERE usercode=%s AND status=1", (_s(usercode),))
    except Exception:  # noqa: BLE001
        return None
    if not rows:
        return None
    return [_s(r["categoryid"]) for r in rows]


def allowed_brands(usercode: str) -> Optional[List[str]]:
    """返回授权品牌名称列表；未配置任何品牌授权时返回 None（表示不限制）。"""
    try:
        rows = fetch_all(f"SELECT brand_name FROM {T_BRAND} WHERE usercode=%s AND status=1", (_s(usercode),))
    except Exception:  # noqa: BLE001
        return None
    if not rows:
        return None
    return [_s(r["brand_name"]) for r in rows]
