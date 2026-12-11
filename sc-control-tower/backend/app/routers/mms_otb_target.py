"""
MMS 2027 OTB 采买目标 · API

权威计算全部在 engine.py，本层只负责：鉴权、字段权限校验、文档读写、审计与返回重算结果。
"""
from __future__ import annotations

from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.core.auth import get_current_user
from app.core.config import settings
from app.core.database import fetch_one
from app.services.mms_otb import engine, store

router = APIRouter(prefix=f"{settings.API_PREFIX}/mms-otb-target", tags=["MMS2027采买目标"])


# ---------------------------------------------------------------------------
# 请求模型
# ---------------------------------------------------------------------------
class CellIn(BaseModel):
    sheet: str
    cellKey: str
    value: Any
    fiscalYear: int = 2027


class AllocateIn(BaseModel):
    cat: str
    q: int = 1
    fiscalYear: int = 2027


class CarryIn(BaseModel):
    cat: str
    q: int = 1
    fiscalYear: int = 2027


class ResetIn(BaseModel):
    fiscalYear: int = 2027


class StoreImportIn(BaseModel):
    bu: str = "MMS"
    rows: List[List[float]] = []
    fileName: str = ""
    fiscalYear: int = 2027


class OwnerItem(BaseModel):
    usercode: str
    userName: str = ""
    category: str


class OwnersIn(BaseModel):
    items: List[OwnerItem] = []


# ---------------------------------------------------------------------------
# 工具
# ---------------------------------------------------------------------------
def _usercode(user: dict) -> str:
    return str(user.get("usercode") or user.get("accountname") or "").strip()


def _display_name(user: dict) -> str:
    return str(user.get("accountname") or user.get("user_name") or _usercode(user)).strip()


def _admin(usercode: str) -> bool:
    if not usercode:
        return False
    try:
        row = fetch_one(
            "SELECT 1 AS ok FROM bidb.ops_user_role WHERE usercode=%s AND role_code='ADMIN' LIMIT 1",
            (usercode,),
        )
        return bool(row)
    except Exception:
        return False


def _allowed_categories(user: dict) -> List[str]:
    rows = store.owner_list()
    code = _usercode(user)
    name = _display_name(user)
    return [r["category"] for r in rows if r["usercode"] in (code, name)]


def _state(doc: Dict[str, Any], user: dict) -> Dict[str, Any]:
    derived = engine.compute_all(doc)
    meta = store.get_doc_meta(doc.get("fiscalYear", 2027))
    return {
        "meta": {
            "fiscalYear": doc.get("fiscalYear", 2027),
            "source": "MMS2027_OTB采买目标_流程与呈现规格_终版.html",
            "version": "终版对齐 1.0",
        },
        "doc": doc,
        "derived": derived,
        "kpis": derived["kpis"],
        "permissions": {
            "usercode": _usercode(user),
            "userName": _display_name(user),
            "isAdmin": _admin(_usercode(user)),
            "categories": _allowed_categories(user),
        },
        "versionNo": meta.get("versionNo", 0),
        "status": meta.get("status", "none"),
    }


# ---------------------------------------------------------------------------
# 读取
# ---------------------------------------------------------------------------
@router.get("/state")
def get_state(fiscalYear: int = 2027, user: dict = Depends(get_current_user)):
    try:
        doc = store.get_doc(fiscalYear)
        return _state(doc, user)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"MMS OTB 数据不可用：{exc}")


@router.get("/audit")
def get_audit(limit: int = 200, user: dict = Depends(get_current_user)):
    return {"items": store.audit_list(limit)}


@router.get("/owners")
def get_owners(user: dict = Depends(get_current_user)):
    return {"items": store.owner_list()}


@router.get("/export")
def export_state(fiscalYear: int = 2027, user: dict = Depends(get_current_user)):
    doc = store.get_doc(fiscalYear)
    derived = engine.compute_all(doc)
    return {"doc": doc, "derived": derived, "exportedBy": _usercode(user)}


# ---------------------------------------------------------------------------
# 编辑
# ---------------------------------------------------------------------------
def _set_cell(doc: Dict[str, Any], sheet: str, key: str, raw: Any) -> Any:
    """返回旧值；非法键抛 ValueError。"""
    parts = key.split("-")

    def num(v: Any) -> float:
        try:
            return float(v)
        except (TypeError, ValueError):
            return 0.0

    if sheet == "store":
        i, j = int(parts[0]), int(parts[1])
        old = doc["storeTargets"][i][j]
        doc["storeTargets"][i][j] = num(raw)
        return old

    if sheet == "fx":
        i = int(parts[0])
        field = parts[1]
        if field in ("rate", "tax"):
            old = doc["fx"][i][field]
            doc["fx"][i][field] = num(raw)
            return old
        if field == "m":
            j = int(parts[2])
            old = doc["fx"][i]["m"][j]
            doc["fx"][i]["m"][j] = num(raw)
            return old

    if sheet == "chain2":
        i, qi = int(parts[0]), int(parts[1])
        row = doc["chain2"][i]
        old = row["qVal"][qi]
        sv = max(0.0, min(99.9, num(raw)))
        if sv > 0:
            other = sum(engine.r1(float(r["qVal"][qi] or 0))
                        for j, r in enumerate(doc["chain2"]) if j != i)
            row["qVal"][qi] = engine.r1(other * sv / (100.0 - sv))
        else:
            row["qVal"][qi] = 0.0
        return old

    if sheet == "chain3RatioQ":
        i, qi = int(parts[0]), int(parts[1])
        old = doc["chain3RatioQ"][i][qi]
        doc["chain3RatioQ"][i][qi] = num(raw)
        return old

    if sheet in ("newBuy", "oldBuy"):
        kind = parts[0]
        i = int(parts[1])
        if kind == "q":
            qi = int(parts[2])
            if sheet == "newBuy":
                while len(doc.get("qNewBuy", [])) <= i:
                    doc.setdefault("qNewBuy", []).append([])
                    doc.setdefault("qNewBuyDirty", []).append([])
                doc["qNewBuy"][i] = doc["qNewBuy"][i] or [0.0] * 4
                doc["qNewBuyDirty"][i] = doc["qNewBuyDirty"][i] or [False] * 4
                old = doc["qNewBuy"][i][qi]
                doc["qNewBuy"][i][qi] = num(raw)
                doc["qNewBuyDirty"][i][qi] = True
                return old
            while len(doc.get("qOldBuy", [])) <= i:
                doc.setdefault("qOldBuy", []).append([])
            doc["qOldBuy"][i] = doc["qOldBuy"][i] or [0.0] * 4
            old = doc["qOldBuy"][i][qi]
            doc["qOldBuy"][i][qi] = num(raw)
            return old
        j = int(parts[2])
        target = "mNewBuy" if sheet == "newBuy" else "mOldBuy"
        while len(doc.get(target, [])) <= i:
            doc.setdefault(target, []).append([])
        doc[target][i] = doc[target][i] or [0.0] * 12
        old = doc[target][i][j]
        doc[target][i][j] = num(raw)
        return old

    if sheet == "model2":
        m2 = doc["model2"]
        kind = parts[0]
        i = int(parts[1])
        if kind in ("mix", "strategy"):
            col = 8 if kind == "mix" else 4
            old = m2["rows"][i][col]
            m2["rows"][i][col] = str(raw)
            return old
        if kind == "ratio":
            old = m2["ratio"][i]
            m2["ratio"][i] = num(raw)
            return old
        if kind in ("coef", "qty"):
            qi = max(0, min(3, int(doc.get("carry", {}).get("q", 1)) - 1))
            j = int(parts[2])
            target = m2["coef"] if kind == "coef" else m2["qty"]
            old = target[i][qi][j]
            target[i][qi][j] = num(raw)
            return old
        if kind == "sku":
            col = int(parts[2])
            old = m2["rows"][i][col]
            m2["rows"][i][col] = str(int(num(raw)))
            return old
        if kind == "strategy3":
            row_i, col = int(parts[1]), int(parts[2])
            old = m2["strategy3"][row_i][col]
            m2["strategy3"][row_i][col] = str(raw)
            return old
        if kind == "qshare":
            qi = int(parts[2])
            old = m2["qShare"][i][qi]
            m2["qShare"][i][qi] = num(raw)
            return old

    if sheet == "carry":
        doc["carry"]["cat"] = str(raw) if key == "cat" else doc["carry"]["cat"]
        if key == "q":
            doc["carry"]["q"] = int(num(raw))
        return ""

    raise ValueError(f"不支持的单元格：{sheet}/{key}")


@router.post("/cell")
def set_cell(payload: CellIn, user: dict = Depends(get_current_user)):
    doc = store.get_doc(payload.fiscalYear)
    operator = _usercode(user) or "sys"

    # TTL 行只读校验：第2种模型的 mix / ratio / coef / qty 不允许写入汇总行
    if payload.sheet == "model2":
        parts = payload.cellKey.split("-")
        if parts[0] in ("mix", "ratio", "coef", "qty") and len(parts) > 1:
            i = int(parts[1])
            if i < len(doc["model2"]["rows"]) and doc["model2"]["rows"][i][0] == "TTL":
                store.log_change(0, payload.sheet, payload.cellKey, "", payload.value, operator,
                                 "rejected", "TTL 汇总行只读")
                raise HTTPException(status_code=400, detail="TTL 汇总行只读，不能编辑")

    try:
        old = _set_cell(doc, payload.sheet, payload.cellKey, payload.value)
    except (ValueError, IndexError, KeyError) as exc:
        raise HTTPException(status_code=400, detail=f"无效单元格：{exc}")

    version = store.save_doc(doc, operator, payload.fiscalYear)
    meta = store.get_doc_meta(payload.fiscalYear)
    store.log_change(meta["planId"], payload.sheet, payload.cellKey, old, payload.value, operator)
    state = _state(doc, user)
    state["versionNo"] = version
    return state


@router.post("/allocate")
def allocate(payload: AllocateIn, user: dict = Depends(get_current_user)):
    allowed = _allowed_categories(user)
    if payload.cat not in allowed and not _admin(_usercode(user)):
        raise HTTPException(status_code=403, detail=f"无权分配品类 {payload.cat}")
    q = max(1, min(4, int(payload.q or 1)))
    doc = store.get_doc(payload.fiscalYear)
    doc["carry"] = {"cat": payload.cat, "q": q}
    derived = engine.compute_all(doc)
    carry = derived["carry"]
    if not carry["amt"]:
        raise HTTPException(status_code=400, detail="该品类当季暂无采购目标金额")
    store.save_doc(doc, _usercode(user) or "sys", payload.fiscalYear)
    return {"ok": True, "carry": carry, "derived": derived, "kpis": derived["kpis"]}


@router.post("/carry")
def carry_from_c(payload: CarryIn, user: dict = Depends(get_current_user)):
    q = max(1, min(4, int(payload.q or 1)))
    doc = store.get_doc(payload.fiscalYear)
    doc["carry"] = {"cat": payload.cat, "q": q}
    derived = engine.compute_all(doc)
    store.save_doc(doc, _usercode(user) or "sys", payload.fiscalYear)
    return {"ok": True, "carry": derived["carry"], "derived": derived, "kpis": derived["kpis"]}


@router.post("/reset")
def reset(payload: ResetIn, user: dict = Depends(get_current_user)):
    doc = engine.build_initial_doc()
    store.save_doc(doc, _usercode(user) or "sys", payload.fiscalYear)
    return _state(doc, user)


@router.post("/store-targets/import")
def import_store_targets(payload: StoreImportIn, user: dict = Depends(get_current_user)):
    rows = payload.rows or []
    if not rows:
        raise HTTPException(status_code=400, detail="导入数据为空")
    for row in rows:
        if len(row) != 12:
            raise HTTPException(status_code=400, detail="每个门店必须有 1–12 月共 12 个值")
    doc = store.get_doc(payload.fiscalYear)
    doc["storeTargets"] = [list(map(float, row)) for row in rows]
    meta = store.get_doc_meta(payload.fiscalYear)
    batch = store.add_import_batch(meta["planId"], payload.bu, doc["storeTargets"],
                                   payload.fileName, _usercode(user) or "sys")
    store.save_doc(doc, _usercode(user) or "sys", payload.fiscalYear)
    state = _state(doc, user)
    state["batchNo"] = batch
    return state


@router.post("/store-targets/demo")
def use_demo_store_targets(payload: ResetIn, user: dict = Depends(get_current_user)):
    """按演示口径回填 8 门店 × 12 月目标（与原型「同步到演示口径」一致）。"""
    doc = store.get_doc(payload.fiscalYear)
    doc["storeTargets"] = [list(row) for row in doc.get("demoTargets", [])]
    store.save_doc(doc, _usercode(user) or "sys", payload.fiscalYear)
    return _state(doc, user)


@router.post("/store-targets/screenshot")
def use_screenshot_store_targets(payload: ResetIn, user: dict = Depends(get_current_user)):
    doc = store.get_doc(payload.fiscalYear)
    doc["storeTargets"] = [list(row) for row in doc.get("rawTargets", [])]
    store.save_doc(doc, _usercode(user) or "sys", payload.fiscalYear)
    return _state(doc, user)


@router.post("/owners")
def save_owners(payload: OwnersIn, user: dict = Depends(get_current_user)):
    if not _admin(_usercode(user)):
        raise HTTPException(status_code=403, detail="仅管理员可维护品类负责人")
    count = store.save_owners([i.model_dump() for i in payload.items], _usercode(user) or "sys")
    return {"ok": True, "saved": count, "items": store.owner_list()}


@router.post("/publish")
def publish(payload: ResetIn, user: dict = Depends(get_current_user)):
    version = store.publish(payload.fiscalYear, _usercode(user) or "sys")
    return {"ok": True, "versionNo": version}
