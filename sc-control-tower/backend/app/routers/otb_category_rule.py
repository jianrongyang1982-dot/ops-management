# -*- coding: utf-8 -*-
"""
品类规则 · API（原「品类分解」页 /otb/otb_category_plan 改造）
================================================================
职责：
  1) 查询：财年 / BU / 品牌 / 品类（品类按「数据权限管理」的人员-品类授权过滤）
  2) 自动引入：从「商品企划 OTB_merchandise_plan」带出结构（品类/大类/中类/小类）、
     价格带 band、均价 avg_price；从「类别价格带设定 OTB_category_price_band」
     带出 Strategy（category_tag：key=重点 / normal=常规 / other=其它）。
  3) 季度新老品确认：状态与金额取自「采购分解」
     OTB_purchase_split.q*_new_status / q*_old_status
     OTB_purchase_split_line（table_code='A' 新品 / 'B' 老品 / 'C' 总目标）的 q*_total。
     tc_amount（表 C 采买总额）用于品类规则表 TTL 汇总行的「采买金额」。
  4) 保存：Strategy / 价格带 / 均价 可人工编辑并落库（OTB_category_rule）。

所有业务表在 bidb 库；表未创建或加列脚本未执行时统一优雅降级，不抛 1054。
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.core.auth import get_current_user
from app.core.config import settings
from app.core.database import fetch_one
from app.services.otb_planning import store
from app.services.system import data_permission_service as perm

router = APIRouter(prefix=f"{settings.API_PREFIX}/otb-category-rule", tags=["OTB品类规则"])

_STRATEGY_SET = {"key", "normal", "other"}


# ---------------------------------------------------------------------------
# 请求模型
# ---------------------------------------------------------------------------
class ImportIn(BaseModel):
    fiscalYear: str = "FY2027"
    buCode: str = ""
    brand: str = ""
    categoryId: str = ""


class SaveIn(BaseModel):
    fiscalYear: str = "FY2027"
    buCode: str = ""
    brand: str = ""
    categoryId: str = ""
    rows: List[Dict[str, Any]] = []


# ---------------------------------------------------------------------------
# 工具
# ---------------------------------------------------------------------------
def _uc(user: dict) -> str:
    return str(user.get("usercode") or user.get("accountname") or "").strip()


def _is_admin(uc: str) -> bool:
    if not uc:
        return False
    try:
        row = fetch_one(
            "SELECT 1 AS ok FROM bidb.ops_user_role WHERE usercode=%s AND role_code='ADMIN' LIMIT 1",
            (uc,),
        )
        return bool(row)
    except Exception:  # noqa: BLE001
        return False


def _permitted(user: dict) -> Optional[set]:
    """返回允许的品类集合；None 表示不限制（管理员或未配置品类授权）。"""
    uc = _uc(user)
    if _is_admin(uc):
        return None
    allowed = perm.allowed_categories(uc)  # 未配置授权时返回 None
    if allowed is None:
        return None
    return {str(a).strip() for a in allowed if str(a).strip()}


def _s(v: Any) -> str:
    return "" if v is None else str(v).strip()


def _row_key(subsub_en: str, subsub_cn: str, band: str) -> str:
    name = _s(subsub_en) or _s(subsub_cn)
    return f"{name}|{_s(band)}"


def _norm_strategy(v: Any) -> str:
    s = _s(v).lower()
    return s if s in _STRATEGY_SET else ""


def _table_ready() -> bool:
    try:
        return store.column_exists("category_rule", "id")
    except Exception:  # noqa: BLE001
        return False


# ---------------------------------------------------------------------------
# 下拉：品牌 / 品类（权限过滤）
# ---------------------------------------------------------------------------
@router.get("/brands")
def list_brands(buCode: str = "", user: dict = Depends(get_current_user)):
    cats = store.brand_categories(buCode or None)
    names: List[str] = []
    seen = set()
    for c in cats:
        b = _s(c.get("brand_name"))
        if b and b not in seen:
            seen.add(b)
            names.append(b)
    return {"items": [{"value": b, "label": b} for b in names]}


@router.get("/categories")
def list_categories(buCode: str = "", brand: str = "", user: dict = Depends(get_current_user)):
    cats = store.brand_categories(buCode or None)
    allowed = _permitted(user)
    out: List[Dict[str, Any]] = []
    seen = set()
    for c in cats:
        cid = _s(c.get("categoryid"))
        if not cid or cid in seen:
            continue
        if brand and _s(c.get("brand_name")) != brand:
            continue
        if allowed is not None and cid not in allowed:
            continue
        seen.add(cid)
        out.append({
            "categoryid": cid,
            "categoryname": _s(c.get("categoryname")),
            "category_note": _s(c.get("category_note")),
            "brand_name": _s(c.get("brand_name")),
        })
    return {"items": out, "restricted": allowed is not None}


# ---------------------------------------------------------------------------
# 查询：品类规则行
# ---------------------------------------------------------------------------
@router.get("/rows")
def list_rows(fiscalYear: str = "FY2027", buCode: str = "", brand: str = "",
              categoryId: str = "", user: dict = Depends(get_current_user)):
    if not _table_ready():
        return {"items": [], "ready": False,
                "hint": "品类规则表尚未创建，请先执行 deploy/sql/bidb_otb_category_rule.sql"}
    allowed = _permitted(user)
    if allowed is not None and categoryId and categoryId not in allowed:
        raise HTTPException(status_code=403, detail="无该品类的数据权限")
    where = "fiscal_year=%s AND bu_code=%s AND brand=%s AND category_id=%s"
    params = [fiscalYear, buCode, brand, categoryId]
    rows = store.list_rows("category_rule", where, tuple(params), "sort_no, group_name, subgroup_name, subsub_name, band")
    return {"items": rows, "ready": True}


# ---------------------------------------------------------------------------
# 季度新老品确认状态与金额
# ---------------------------------------------------------------------------
@router.get("/confirm")
def get_confirm(fiscalYear: str = "FY2027", buCode: str = "", categoryId: str = "",
                user: dict = Depends(get_current_user)):
    empty = {f"q{q}": {"new_status": "draft", "old_status": "draft",
                       "new_amount": 0, "old_amount": 0, "tc_amount": 0} for q in range(1, 5)}
    try:
        master = store.find_one("purchase_split", "fiscal_year=%s AND bu_code=%s", (fiscalYear, buCode))
    except Exception:  # noqa: BLE001
        master = None
    if not master:
        return {"quarters": empty, "confirmed": False}
    lines = store.list_rows(
        "purchase_split_line", "split_id=%s AND category_id=%s", (int(master["id"]), categoryId)
    ) if categoryId else []
    by_code = {str(l.get("table_code")): l for l in lines}
    new_line = by_code.get("A") or {}
    old_line = by_code.get("B") or {}
    tc_line = by_code.get("C") or {}
    result: Dict[str, Any] = {}
    for q in range(1, 5):
        result[f"q{q}"] = {
            "new_status": _s(master.get(f"q{q}_new_status")) or "draft",
            "old_status": _s(master.get(f"q{q}_old_status")) or "draft",
            "new_amount": float(new_line.get(f"q{q}_total") or 0),
            "old_amount": float(old_line.get(f"q{q}_total") or 0),
            "tc_amount": float(tc_line.get(f"q{q}_total") or 0),
        }
    confirmed = all(
        result[f"q{q}"]["new_status"] == "confirmed" and result[f"q{q}"]["old_status"] == "confirmed"
        for q in range(1, 5)
    )
    return {"quarters": result, "confirmed": confirmed}


# ---------------------------------------------------------------------------
# 自动引入（商品企划 + 类别价格带设定 → 品类规则）
# ---------------------------------------------------------------------------
def _price_band_tag_map(fiscal_year: str, bu_code: str, brand: str, category_id: str) -> Dict[str, str]:
    """小类 -> Strategy（category_tag）。按 subsub_id / 英文名 / 中文名 归一匹配。"""
    try:
        rows = store.list_rows(
            "price_band",
            "fiscal_year=%s AND bu_code=%s AND brand=%s AND category_id=%s",
            (fiscal_year, bu_code, brand, category_id),
        )
        # 当前品牌无设定时回退到「全部品牌(brand='')」
        if not rows and (brand or "").strip():
            rows = store.list_rows(
                "price_band",
                "fiscal_year=%s AND bu_code=%s AND brand=%s AND category_id=%s",
                (fiscal_year, bu_code, "", category_id),
            )
    except Exception:  # noqa: BLE001
        return {}
    m: Dict[str, str] = {}
    for r in rows:
        tag = _norm_strategy(r.get("category_tag"))
        if not tag:
            continue
        for k in (r.get("subsub_id"), r.get("subsub_name_en"), r.get("subsub_name")):
            kk = _s(k).lower()
            if kk:
                m.setdefault(kk, tag)
    return m


@router.post("/import")
def import_from_plan(payload: ImportIn, user: dict = Depends(get_current_user)):
    if not _table_ready():
        raise HTTPException(status_code=400,
                            detail="品类规则表尚未创建，请先执行 deploy/sql/bidb_otb_category_rule.sql")
    if not payload.categoryId:
        raise HTTPException(status_code=400, detail="请先选择品类")
    allowed = _permitted(user)
    if allowed is not None and payload.categoryId not in allowed:
        raise HTTPException(status_code=403, detail="无该品类的数据权限")

    fy, bu, brand, cid = payload.fiscalYear, payload.buCode, payload.brand, payload.categoryId

    # 商品企划行（结构 + band + avg_price 来源）
    where = "fiscal_year=%s AND bu_code=%s AND category_id=%s"
    params = [fy, bu, cid]
    if brand and store.column_exists("plan", "brand"):
        where += " AND brand=%s"
        params.append(brand)
    plan_rows = store.list_rows("plan", where, tuple(params), "sort_no, band")

    tag_map = _price_band_tag_map(fy, bu, brand, cid)

    inserted = updated = skipped = 0
    for i, p in enumerate(plan_rows):
        band = _s(p.get("band"))
        if band in ("", "DEFAULT"):
            skipped += 1
            continue
        subsub_en = _s(p.get("subsub_name_en"))
        subsub_cn = _s(p.get("subsub_name"))
        rk = _row_key(subsub_en, subsub_cn, band)
        strategy = (
            tag_map.get(subsub_en.lower())
            or tag_map.get(subsub_cn.lower())
            or ""
        )
        data = {
            "fiscal_year": fy, "bu_code": bu, "brand": brand, "category_id": cid,
            "category_name": _s(p.get("category_name")),
            "category_name_en": _s(p.get("category_name_en")),
            "group_name": _s(p.get("group_name")),
            "group_name_en": _s(p.get("group_name_en")),
            "subgroup_name": _s(p.get("subgroup_name")),
            "subgroup_name_en": _s(p.get("subgroup_name_en")),
            "subsub_name": subsub_cn,
            "subsub_name_en": subsub_en,
            "strategy": strategy,
            "band": band,
            "avg_price": float(p.get("avg_price") or 0),
            "row_key": rk,
            "sort_no": i,
            "status": 1,
        }
        existing = store.find_one(
            "category_rule",
            "fiscal_year=%s AND bu_code=%s AND brand=%s AND category_id=%s AND row_key=%s",
            (fy, bu, brand, cid, rk),
        )
        try:
            if existing:
                # 仅补齐空值，不覆盖人工已录的 strategy/band/avg_price
                upd: Dict[str, Any] = {"modifier": _uc(user)}
                if not _s(existing.get("strategy")) and strategy:
                    upd["strategy"] = strategy
                if not float(existing.get("avg_price") or 0) and data["avg_price"]:
                    upd["avg_price"] = data["avg_price"]
                store.update_row("category_rule", int(existing["id"]), upd)
                updated += 1
            else:
                data["creator"] = _uc(user)
                store.insert_row("category_rule", data)
                inserted += 1
        except Exception:  # noqa: BLE001
            skipped += 1
    store.audit("category_rule", "import", _uc(user), new_value=f"{fy}/{bu}/{brand}/{cid}")
    return {"inserted": inserted, "updated": updated, "skipped": skipped, "total": len(plan_rows)}


# ---------------------------------------------------------------------------
# 保存（编辑 Strategy / 价格带 / 均价）
# ---------------------------------------------------------------------------
@router.post("/save")
def save_rows(payload: SaveIn, user: dict = Depends(get_current_user)):
    if not _table_ready():
        raise HTTPException(status_code=400, detail="品类规则表尚未创建")
    allowed = _permitted(user)
    if allowed is not None and payload.categoryId and payload.categoryId not in allowed:
        raise HTTPException(status_code=403, detail="无该品类的数据权限")
    saved = 0
    for r in payload.rows:
        rid = r.get("id")
        if not rid:
            continue
        band = _s(r.get("band"))
        upd = {
            "strategy": _norm_strategy(r.get("strategy")),
            "band": band,
            "avg_price": float(r.get("avg_price") or 0),
            "row_key": _row_key(_s(r.get("subsub_name_en")), _s(r.get("subsub_name")), band),
            "modifier": _uc(user),
        }
        try:
            store.update_row("category_rule", int(rid), upd)
            saved += 1
        except Exception:  # noqa: BLE001
            continue
    store.audit("category_rule", "save", _uc(user), new_value=str(saved))
    return {"saved": saved}


@router.delete("/{row_id}")
def delete_row(row_id: int, user: dict = Depends(get_current_user)):
    try:
        store.delete_row("category_rule", row_id)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=str(exc))
    store.audit("category_rule", "delete", _uc(user), row_id)
    return {"ok": True}
