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
     OTB_purchase_split.q*_new_status / q*_old_status（及季节表 OTB_purchase_split_season）
     OTB_purchase_split_line（table_code='A' 新品 / 'B' 老品 / 'C' 总目标）的 q*_total。
     ⚠️ 引入商品企划前必须「新品」「老品」采购目标均已确认，否则总采买金额未定 → 拒绝引入。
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
    quarter: str = "Q1"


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
    """返回允许的品类集合；None 表示不限制（该员工完全未配置品类授权时）。

    说明：本页「品类规则」的品类按钮**严格按员工品类数据权限过滤**，
    即使 ADMIN 也按已勾选的品类授权过滤（便于验证真实员工可见范围）；
    只有在该员工完全没有任何品类授权时（allowed_categories 返回 None）才不限制。
    """
    uc = _uc(user)
    allowed = perm.allowed_categories(uc)  # 未配置授权时返回 None
    if allowed is None:
        return None
    return {str(a).strip() for a in allowed if str(a).strip()}


def _s(v: Any) -> str:
    return "" if v is None else str(v).strip()


def _row_key(subsub_en: str, subsub_cn: str, band: str) -> str:
    name = _s(subsub_en) or _s(subsub_cn)
    return f"{name}|{_s(band)}"


def _int0(v: Any) -> int:
    try:
        return int(float(v or 0))
    except (TypeError, ValueError):
        return 0


def _plan_season(fiscal_year: str, quarter: str) -> str:
    """品类规则季度 → 「季度类别设定」season 编码：FY2027 + Q2 → 2027Q2。"""
    fy = _s(fiscal_year).upper()
    year = fy[2:] if fy.startswith("FY") else _s(fiscal_year)
    return f"{year}{_s(quarter) or 'Q1'}"


def _full_plan_map(fiscal_year: str, bu_code: str, brand: str, category_id: str,
                   quarter: str) -> Dict[str, Dict[str, int]]:
    """从「季度类别设定 OTB_merchandise_plan」取该季 Full Plan SPU/SKC/SKU。

    以 {小类|价格带: {spu,skc,sku}} 返回；plan 按 season 维度存储，此处按
    season=财年+季度 精确匹配。表/列为空时返回空 dict（优雅降级）。
    """
    try:
        where = "fiscal_year=%s AND bu_code=%s AND category_id=%s AND season=%s"
        params: List[Any] = [fiscal_year, bu_code, category_id, _plan_season(fiscal_year, quarter)]
        if brand and store.column_exists("plan", "brand"):
            where += " AND brand=%s"
            params.append(brand)
        prows = store.list_rows("plan", where, tuple(params))
    except Exception:  # noqa: BLE001
        return {}
    out: Dict[str, Dict[str, int]] = {}
    for p in prows:
        k = _row_key(p.get("subsub_name_en"), p.get("subsub_name"), p.get("band"))
        out[k] = {
            "spu": _int0(p.get("spu_qty")),
            "skc": _int0(p.get("skc_qty")),
            "sku": _int0(p.get("sku_qty")),
        }
    return out


def _norm_strategy(v: Any) -> str:
    s = _s(v).lower()
    return s if s in _STRATEGY_SET else ""


def _table_ready() -> bool:
    try:
        return store.column_exists("category_rule", "id")
    except Exception:  # noqa: BLE001
        return False


def _season_confirm_state(fy: str, bu: str, quarter: str) -> tuple[bool, bool]:
    """返回该季 (新品是否已确认, 老品是否已确认)。

    以「采购分解季节表」为准；季节表未启用或该季无记录时，回退旧
    purchase_split.q{q}_new_status / q{q}_old_status（仅 Q1–Q4 语义）。
    未生成采购目标或无法定位时一律视为未确认。
    """
    q = _s(quarter) or "Q1"
    try:
        master = store.find_one("purchase_split", "fiscal_year=%s AND bu_code=%s", (fy, bu))
    except Exception:  # noqa: BLE001
        master = None
    if not master:
        return False, False
    split_id = int(master["id"])
    season_ready = False
    try:
        season_ready = store.column_exists("purchase_split_season", "id")
    except Exception:  # noqa: BLE001
        season_ready = False
    if season_ready:
        try:
            sm = store.find_one(
                "purchase_split_season", "split_id=%s AND season_code=%s", (split_id, q)
            )
        except Exception:  # noqa: BLE001
            sm = None
        if sm:
            return (
                str(sm.get("new_status")) == "confirmed",
                str(sm.get("old_status")) == "confirmed",
            )
        # 季节表已启用但该季尚无记录 → 视为未确认（草稿）；默认 Q1–Q4 允许回退旧列
    import re as _re
    m = _re.match(r"^Q([1-4])$", q)
    if m:
        i = m.group(1)
        return (
            str(master.get(f"q{i}_new_status") or "draft") == "confirmed",
            str(master.get(f"q{i}_old_status") or "draft") == "confirmed",
        )
    return False, False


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
def list_rows(fiscalYear: str = "FY2027", quarter: str = "Q1", buCode: str = "", brand: str = "",
              categoryId: str = "", user: dict = Depends(get_current_user)):
    if not _table_ready():
        return {"items": [], "ready": False,
                "hint": "品类规则表尚未创建，请先执行 deploy/sql/bidb_otb_category_rule.sql"}
    allowed = _permitted(user)
    if allowed is not None and categoryId and categoryId not in allowed:
        raise HTTPException(status_code=403, detail="无该品类的数据权限")
    where = "fiscal_year=%s AND bu_code=%s AND brand=%s AND category_id=%s"
    params = [fiscalYear, buCode, brand, categoryId]
    # 季度维度：表已升级 fiscal_quarter 时按季度隔离；未升级时历史数据视为 Q1，
    # 查询非 Q1 季直接返回空，满足「未引入商品企划的季度应为空」。
    if store.column_exists("category_rule", "fiscal_quarter"):
        where += " AND fiscal_quarter=%s"
        params.append(_s(quarter) or "Q1")
    elif (_s(quarter) or "Q1") != "Q1":
        return {"items": [], "ready": True}
    rows = store.list_rows("category_rule", where, tuple(params), "sort_no, group_name, subgroup_name, subsub_name, band")
    # Full Plan SPU/SKC/SKU：从「季度类别设定」带出（只读）；Plan SPU/SKC/SKU 未录入时回退为 Full Plan 值
    fp_map = _full_plan_map(fiscalYear, buCode, brand, categoryId, _s(quarter) or "Q1")
    try:
        has_plan_cols = store.column_exists("category_rule", "plan_spu")
    except Exception:  # noqa: BLE001
        has_plan_cols = False
    for row in rows:
        rk = _row_key(row.get("subsub_name_en"), row.get("subsub_name"), row.get("band"))
        fp = fp_map.get(rk) or {}
        row["full_plan_spu"] = fp.get("spu")
        row["full_plan_skc"] = fp.get("skc")
        row["full_plan_sku"] = fp.get("sku")
        if has_plan_cols:
            # Plan 列（可编辑）初始值：优先已存值，否则带出 Full Plan 作为初值
            if row.get("plan_spu") is None:
                row["plan_spu"] = fp.get("spu")
            if row.get("plan_skc") is None:
                row["plan_skc"] = fp.get("skc")
            if row.get("plan_sku") is None:
                row["plan_sku"] = fp.get("sku")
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


def _price_band_subsub_map(fiscal_year: str, bu_code: str, brand: str, category_id: str) -> Dict[str, str]:
    """小类名（英文/中文） -> 9 位小类编码。按「价格带设定」反查，供品类规则补齐 subsub_id。"""
    try:
        rows = store.list_rows(
            "price_band",
            "fiscal_year=%s AND bu_code=%s AND brand=%s AND category_id=%s",
            (fiscal_year, bu_code, brand, category_id),
        )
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
        sid = _s(r.get("subsub_id"))
        if not sid:
            continue
        for k in (r.get("subsub_name_en"), r.get("subsub_name")):
            kk = _s(k).lower()
            if kk:
                m.setdefault(kk, sid)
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
    qtr = _s(payload.quarter) or "Q1"
    has_q = store.column_exists("category_rule", "fiscal_quarter")
    has_plan_cols = store.column_exists("category_rule", "plan_spu")
    has_ssid = store.column_exists("category_rule", "subsub_id")

    # 门禁：该季「新品」「老品」采购目标必须均已在采购分解确认，否则总采买金额未定，不允许引入
    new_ok, old_ok = _season_confirm_state(fy, bu, qtr)
    if not (new_ok and old_ok):
        missing = []
        if not new_ok:
            missing.append("新品")
        if not old_ok:
            missing.append("老品")
        raise HTTPException(
            status_code=400,
            detail=(f"{qtr} 的{'、'.join(missing)}采购目标尚未确认，总采买金额未确定，"
                    f"不能引入商品企划。请先在「采购分解」确认新品与老品采购目标后再引入。"),
        )

    # 商品企划行（结构 + band + avg_price 来源）
    where = "fiscal_year=%s AND bu_code=%s AND category_id=%s"
    params = [fy, bu, cid]
    if brand and store.column_exists("plan", "brand"):
        where += " AND brand=%s"
        params.append(brand)
    plan_rows = store.list_rows("plan", where, tuple(params), "sort_no, band")

    tag_map = _price_band_tag_map(fy, bu, brand, cid)
    ss_map = _price_band_subsub_map(fy, bu, brand, cid)

    inserted = updated = skipped = 0
    for i, p in enumerate(plan_rows):
        band = _s(p.get("band"))
        if band in ("", "DEFAULT"):
            skipped += 1
            continue
        subsub_en = _s(p.get("subsub_name_en"))
        subsub_cn = _s(p.get("subsub_name"))
        p_subsub_id = (_s(p.get("subsub_id"))
                       or ss_map.get(subsub_en.lower())
                       or ss_map.get(subsub_cn.lower())
                       or "")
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
        if has_ssid and p_subsub_id:
            data["subsub_id"] = p_subsub_id
        if has_q:
            data["fiscal_quarter"] = qtr
        if has_plan_cols:
            # Plan SPU/SKC/SKU 初值带出「季度类别设定」对应行（后续可在品类规则页人工调整）
            data["plan_spu"] = _int0(p.get("spu_qty"))
            data["plan_skc"] = _int0(p.get("skc_qty"))
            data["plan_sku"] = _int0(p.get("sku_qty"))
        # 同「财年(×季度)×BU×品牌×品类×小类|价格带」视为同一行
        if has_q:
            existing = store.find_one(
                "category_rule",
                "fiscal_year=%s AND fiscal_quarter=%s AND bu_code=%s AND brand=%s AND category_id=%s AND row_key=%s",
                (fy, qtr, bu, brand, cid, rk),
            )
        else:
            existing = store.find_one(
                "category_rule",
                "fiscal_year=%s AND bu_code=%s AND brand=%s AND category_id=%s AND row_key=%s",
                (fy, bu, brand, cid, rk),
            )
        try:
            if existing:
                # 再次引入：在原数据行上做「更新」，绝不删除原行；
                # 结构名称/Strategy 刷新为商品企划最新值，Planned Price(avg_price) 直接更新；
                # 但人工在品类规则页录入的规划数据（otb_mix/subsub_ratio/月份系数/新品数量/Plan/开发需求）保持不变。
                upd: Dict[str, Any] = {"modifier": _uc(user)}
                if strategy:
                    upd["strategy"] = strategy
                if data["avg_price"]:
                    upd["avg_price"] = data["avg_price"]
                for f in ("category_name", "category_name_en", "group_name", "group_name_en",
                          "subgroup_name", "subgroup_name_en", "subsub_name", "subsub_name_en"):
                    if data.get(f):
                        upd[f] = data[f]
                upd["sort_no"] = i
                if has_ssid and p_subsub_id:
                    # 小类编码为后端匹配用，仅补齐/刷新为最新 9 位编码
                    upd["subsub_id"] = p_subsub_id
                if has_plan_cols:
                    # Plan 初值仅在该列尚无值时补齐，避免覆盖人工调整
                    if existing.get("plan_spu") is None:
                        upd["plan_spu"] = _int0(p.get("spu_qty"))
                    if existing.get("plan_skc") is None:
                        upd["plan_skc"] = _int0(p.get("skc_qty"))
                    if existing.get("plan_sku") is None:
                        upd["plan_sku"] = _int0(p.get("sku_qty"))
                store.update_row("category_rule", int(existing["id"]), upd)
                updated += 1
            else:
                # 新增小类或新增价格带：直接新增记录
                data["creator"] = _uc(user)
                store.insert_row("category_rule", data)
                inserted += 1
        except Exception:  # noqa: BLE001
            skipped += 1
    store.audit("category_rule", "import", _uc(user), new_value=f"{fy}/{qtr}/{bu}/{brand}/{cid}")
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
    # 增量列（未执行 bidb_otb_category_rule_mix_ratio.sql 时优雅降级，不写这两列）
    has_mix = store.column_exists("category_rule", "otb_mix")
    has_ratio = store.column_exists("category_rule", "subsub_ratio")
    # 月份分配系数 / 新品数量 / Plan SPU-SKC-SKU（未执行 bidb_otb_category_rule_plan_fields.sql 时优雅降级）
    has_mcoef = store.column_exists("category_rule", "month_coef1")
    has_qty = store.column_exists("category_rule", "new_qty1")
    has_plancols = store.column_exists("category_rule", "plan_spu")
    has_devreq = store.column_exists("category_rule", "dev_req")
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
        if has_mix:
            upd["otb_mix"] = float(r.get("otb_mix") or 0)
        if has_ratio:
            upd["subsub_ratio"] = float(r.get("subsub_ratio") or 0)
        if has_mcoef:
            for i in (1, 2, 3):
                upd[f"month_coef{i}"] = float(r.get(f"month_coef{i}") or 0)
        if has_qty:
            for i in (1, 2, 3):
                upd[f"new_qty{i}"] = _int0(r.get(f"new_qty{i}"))
        if has_plancols:
            for f in ("plan_spu", "plan_skc", "plan_sku"):
                if r.get(f) is not None:
                    upd[f] = _int0(r.get(f))
        if has_devreq:
            upd["dev_req"] = _s(r.get("dev_req"))[:255]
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
