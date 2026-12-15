"""
MMS 2027 OTB · 类别价格带设定 + 商品企划增强 API

新增能力（挂在 /api/otb-planning 前缀下，与既有 OTB 编制路由同命名空间）：
  - 类别价格带设定（新表 OTB_category_price_band，小类粒度）：
      GET    /price-band/brands          当前 BU 下可选品牌
      GET    /price-band/tree            品类树（品类→大类→中类→小类）
      GET    /price-band/rows            某树节点下所有「小类」的设定（无设定则值为空）
      POST   /price-band/save            批量保存（按 财年×BU×品牌×品类×小类 upsert）
      DELETE /price-band/{row_id}        删除一条设定
  - 商品企划增强：
      POST   /plan/init-from-band        按品类从小类设定带出 价格带/均价，生成企划行
      GET    /plan/import-template       商品企划 Excel 模板
      POST   /plan/import                导入商品企划（含 SPU/SKC/SKU 规划值）

写操作记录审计日志。所有列缺失（未执行升级脚本）时优雅降级，页面不报 500。
"""
from __future__ import annotations

import io
from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.core.auth import get_current_user
from app.core.config import settings
from app.core.database import fetch_all
from app.services.otb_planning import store

router = APIRouter(prefix=f"{settings.API_PREFIX}/otb-planning", tags=["MMS2027 OTB类别价格带"])

# mdmbasedb 主数据拆分码固定为 1
_MD_SPLIT = "1"


# ---------------------------------------------------------------------------
# 请求模型
# ---------------------------------------------------------------------------
class PriceBandSaveIn(BaseModel):
    fiscalYear: str = "FY2027"
    buCode: str = ""
    brand: str = ""
    rows: List[Dict[str, Any]] = []


class InitFromBandIn(BaseModel):
    fiscalYear: str = "FY2027"
    buCode: str = ""
    brand: str = ""
    categoryId: str = ""


def _user(user: dict) -> str:
    return (user or {}).get("username") or (user or {}).get("usercode") or "system"


def _fnum(v: Any, default: float = 0.0) -> float:
    try:
        if v is None or v == "":
            return default
        return float(v)
    except (TypeError, ValueError):
        return default


# ---------------------------------------------------------------------------
# 品类主数据索引（一次请求内缓存）
# ---------------------------------------------------------------------------
_CAT_CACHE: Dict[str, Any] = {"data": None}


def _category_index() -> Dict[str, Dict[str, Any]]:
    """code -> {code, name(中文优先), name_en, level, head}。覆盖 L2..L5。"""
    if _CAT_CACHE["data"] is not None:
        return _CAT_CACHE["data"]
    try:
        rows = fetch_all(
            "SELECT categoryid, categoryname, note, deptlevelid, headcatid "
            "FROM mdmbasedb.category "
            "WHERE dbsplitcode=%s AND deptlevelid IN (2,3,4,5) "
            "GROUP BY categoryid, categoryname, note, deptlevelid, headcatid",
            (_MD_SPLIT,),
        )
    except Exception:  # noqa: BLE001
        rows = []
    idx: Dict[str, Dict[str, Any]] = {}
    for r in rows:
        code = str(r.get("categoryid") or "").strip()
        if not code:
            continue
        cn = str(r.get("note") or "").strip()
        en = str(r.get("categoryname") or "").strip()
        display = cn or en
        cur = idx.get(code)
        if cur is None:
            try:
                lvl = int(r.get("deptlevelid") or 0)
            except (TypeError, ValueError):
                lvl = 0
            idx[code] = {
                "code": code, "name": display, "name_en": en,
                "level": lvl, "head": str(r.get("headcatid") or "").strip(),
            }
        else:
            if not cur["name"] and display:
                cur["name"] = display
            if not cur["name_en"] and en:
                cur["name_en"] = en
    _CAT_CACHE["data"] = idx
    return idx


def _path_levels(code: str, idx: Dict[str, Dict[str, Any]]) -> Dict[int, str]:
    """沿 head 链上溯，返回 {level: code}。"""
    by_level: Dict[int, str] = {}
    cur = code
    guard = 0
    while cur and cur in idx and guard < 8:
        by_level[idx[cur]["level"]] = cur
        cur = idx[cur]["head"]
        guard += 1
    return by_level


def _nm(idx: Dict[str, Dict[str, Any]], code: str, en: bool = False) -> str:
    node = idx.get(code) or {}
    return str(node.get("name_en" if en else "name") or "")


def _leaves_under(node_id: str, idx: Dict[str, Dict[str, Any]]) -> List[str]:
    node_id = (node_id or "").strip()
    out = []
    for code, v in idx.items():
        if v["level"] != 5:
            continue
        if not node_id or code.startswith(node_id):
            out.append(code)
    return sorted(out)


def _build_tree(bu_code: str, brand: str, idx: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    cats = store.brand_categories(bu_code or None)
    if brand:
        cats = [c for c in cats if str(c.get("brand_name") or "") == brand]
    # 同一品类在同一 BU 下可能多品牌重复，按 categoryid 去重（保留首条 brand_name）
    seen = set()
    roots: List[Dict[str, Any]] = []
    children_map: Dict[str, List[str]] = {}
    for code, v in idx.items():
        if v["level"] > 2:
            children_map.setdefault(v["head"], []).append(code)

    def mk(code: str) -> Dict[str, Any]:
        node = {
            "id": code, "name": _nm(idx, code), "name_en": _nm(idx, code, True),
            "level": idx[code]["level"], "children": [],
        }
        for ch in sorted(children_map.get(code, [])):
            node["children"].append(mk(ch))
        return node

    for cat in cats:
        cid = str(cat.get("categoryid") or "").strip()
        if not cid or cid in seen:
            continue
        seen.add(cid)
        root_name = str(cat.get("category_note") or "").strip() or _nm(idx, cid) or cid
        root_name_en = str(cat.get("categoryname") or "").strip() or _nm(idx, cid, True)
        roots.append({
            "id": cid, "name": root_name, "name_en": root_name_en, "level": 2,
            "children": [mk(code) for code in sorted(children_map.get(cid, []))],
        })
    return roots


# ---------------------------------------------------------------------------
# 品牌下拉
# ---------------------------------------------------------------------------
@router.get("/price-band/brands")
def price_band_brands(buCode: str = "", user: dict = Depends(get_current_user)):
    cats = store.brand_categories(buCode or None)
    brands = sorted({str(c.get("brand_name") or "").strip() for c in cats if str(c.get("brand_name") or "").strip()})
    return {"items": [{"brand_name": b} for b in brands]}


# ---------------------------------------------------------------------------
# 品类树
# ---------------------------------------------------------------------------
@router.get("/price-band/tree")
def price_band_tree(buCode: str = "", brand: str = "", user: dict = Depends(get_current_user)):
    idx = _category_index()
    return {"items": _build_tree(buCode, brand, idx)}


# ---------------------------------------------------------------------------
# 设定行（某节点下所有小类，无设定则值为空）
# ---------------------------------------------------------------------------
def _load_settings(fiscal_year: str, bu_code: str, brand: str) -> Dict[str, List[Dict[str, Any]]]:
    """按 subsub_id 聚合设定行（一个小类可有多条价格带），按 band_seq 排序。"""
    try:
        rows = store.list_rows(
            "price_band", "fiscal_year=%s AND bu_code=%s AND brand=%s",
            (fiscal_year, bu_code, brand), "id", 20000,
        )
    except Exception:  # noqa: BLE001  （未执行建表脚本时降级为空）
        return {}
    grouped: Dict[str, List[Dict[str, Any]]] = {}
    for r in rows:
        grouped.setdefault(str(r.get("subsub_id") or ""), []).append(r)
    # 以 band_seq 优先、id 次序兜底（band_seq 列未升级时全为 0，等价于按 id 排序）
    for k in grouped:
        grouped[k].sort(key=lambda r: (int(r.get("band_seq") or 0), int(r.get("id") or 0)))
    return grouped


@router.get("/price-band/rows")
def price_band_rows(
    fiscalYear: str = "FY2027", buCode: str = "", brand: str = "", nodeId: str = "",
    user: dict = Depends(get_current_user),
):
    idx = _category_index()
    smap = _load_settings(fiscalYear, buCode, brand)
    # 仅保留当前品牌下品类对应的叶子，避免未选节点时混入其它品牌的小类
    cats = store.brand_categories(buCode or None)
    if brand:
        cats = [c for c in cats if str(c.get("brand_name") or "") == brand]
    allowed = [str(c.get("categoryid") or "").strip() for c in cats if str(c.get("categoryid") or "").strip()]
    out: List[Dict[str, Any]] = []
    for code in _leaves_under(nodeId, idx):
        if allowed and not any(code.startswith(a) for a in allowed):
            continue
        path = _path_levels(code, idx)
        cat = path.get(2, "")
        grp = path.get(3, "")
        sgrp = path.get(4, "")
        s_list = smap.get(code) or []
        bands = [
            {"band": str(s.get("band") or ""), "avg_price": _fnum(s.get("avg_price"))}
            for s in s_list
        ]
        first = s_list[0] if s_list else {}
        out.append({
            "id": first.get("id"),
            "category_id": cat, "category_name": _nm(idx, cat), "category_name_en": _nm(idx, cat, True),
            "group_id": grp, "group_name": _nm(idx, grp), "group_name_en": _nm(idx, grp, True),
            "subgroup_id": sgrp, "subgroup_name": _nm(idx, sgrp), "subgroup_name_en": _nm(idx, sgrp, True),
            "subsub_id": code, "subsub_name": _nm(idx, code), "subsub_name_en": _nm(idx, code, True),
            # 多价格带：bands 为有序明细；同时保留 band/avg_price 为首条，兼容旧调用
            "bands": bands,
            "band": str(first.get("band") or ""),
            "avg_price": _fnum(first.get("avg_price")),
            "category_tag": str(first.get("category_tag") or ""),
        })
    return {"items": out, "count": len(out)}


# ---------------------------------------------------------------------------
# 批量保存设定
# ---------------------------------------------------------------------------
@router.post("/price-band/save")
def price_band_save(payload: PriceBandSaveIn, user: dict = Depends(get_current_user)):
    """批量保存设定：按「小类」重建其价格带明细。

    每个小类可携带多条 {band, avg_price}；保存时先清空该小类旧行，再按 band_seq 依次写入，
    从而天然支持「新增 / 删除 / 重排价格带」。category_tag 为小类级，写入每一条价格带行。
    """
    operator = _user(user)
    # band_seq 列是否已升级（未执行升级脚本时仅允许单价格带）
    ready = store.column_exists("price_band", "band_seq")
    saved = 0
    for row in payload.rows:
        subsub_id = str(row.get("subsub_id") or "").strip()
        if not subsub_id:
            continue
        category_id = str(row.get("category_id") or "").strip()
        tag = str(row.get("category_tag") or "").strip()
        bands = row.get("bands")
        if bands is None:  # 兼容旧格式：单条 band/avg_price
            bands = [{"band": row.get("band") or "", "avg_price": row.get("avg_price")}]
        valid: List[Dict[str, Any]] = []
        for b in (bands or []):
            band_txt = str((b or {}).get("band") or "").strip()
            avg_val = _fnum((b or {}).get("avg_price"))
            if band_txt or avg_val > 0:
                valid.append({"band": band_txt, "avg_price": avg_val})
        if not ready and len(valid) > 1:
            raise HTTPException(
                status_code=400,
                detail="当前数据库尚未升级为「多价格带」，请先执行 deploy/sql/bidb_otb_category_price_band_multi_band.sql",
            )

        # 先清空该小类旧的价格带行
        try:
            store.delete_where(
                "price_band",
                "fiscal_year=%s AND bu_code=%s AND brand=%s AND category_id=%s AND subsub_id=%s",
                (payload.fiscalYear, payload.buCode, payload.brand, category_id, subsub_id),
            )
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=400, detail=f"保存失败（清理 {subsub_id}）：{exc}")

        # 无有效价格带且无标记 → 视为清空，删完即可
        if not valid and not tag:
            continue
        if not valid:  # 仅标记、无价格带时保留一行占位（band 空、均价 0）
            valid = [{"band": "", "avg_price": 0.0}]

        base = {
            "fiscal_year": payload.fiscalYear,
            "bu_code": payload.buCode,
            "brand": payload.brand,
            "category_id": category_id,
            "category_name": row.get("category_name") or "",
            "category_name_en": row.get("category_name_en") or "",
            "group_id": row.get("group_id") or "",
            "group_name": row.get("group_name") or "",
            "group_name_en": row.get("group_name_en") or "",
            "subgroup_id": row.get("subgroup_id") or "",
            "subgroup_name": row.get("subgroup_name") or "",
            "subgroup_name_en": row.get("subgroup_name_en") or "",
            "subsub_id": subsub_id,
            "subsub_name": row.get("subsub_name") or "",
            "subsub_name_en": row.get("subsub_name_en") or "",
            "category_tag": tag,
            "status": 1,
            "creator": operator,
            "modifier": operator,
        }
        for idx, b in enumerate(valid):
            data = dict(base)
            data["band"] = b["band"]
            data["avg_price"] = b["avg_price"]
            if ready:
                data["band_seq"] = idx
            try:
                store.insert_row("price_band", data)
                saved += 1
            except Exception as exc:  # noqa: BLE001
                raise HTTPException(status_code=400, detail=f"保存失败（{subsub_id}）：{exc}")
    store.audit("price_band", "save", operator,
                new_value=f"{payload.fiscalYear}/{payload.buCode}/{payload.brand}/{saved}")
    return {"ok": True, "saved": saved}


@router.delete("/price-band/{row_id}")
def price_band_delete(row_id: int, user: dict = Depends(get_current_user)):
    store.delete_row("price_band", row_id)
    store.audit("price_band", "delete", _user(user), row_id)
    return {"ok": True}


# ---------------------------------------------------------------------------
# 商品企划：按品类自动初始化（从类别价格带设定带出 价格带/均价）
# ---------------------------------------------------------------------------
@router.post("/plan/init-from-band")
def plan_init_from_band(payload: InitFromBandIn, user: dict = Depends(get_current_user)):
    operator = _user(user)
    cid = str(payload.categoryId or "").strip()
    if not cid:
        raise HTTPException(status_code=400, detail="请先选择品类")
    try:
        settings = store.list_rows(
            "price_band",
            "fiscal_year=%s AND bu_code=%s AND brand=%s AND category_id=%s",
            (payload.fiscalYear, payload.buCode, payload.brand, cid), "subsub_id, band_seq", 5000,
        )
        # 若当前品牌下无设定，回退到「全部品牌(brand='')」下维护的价格带
        if not settings and (payload.brand or "").strip():
            settings = store.list_rows(
                "price_band",
                "fiscal_year=%s AND bu_code=%s AND brand=%s AND category_id=%s",
                (payload.fiscalYear, payload.buCode, "", cid), "subsub_id, band_seq", 5000,
            )
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=f"读取类别价格带设定失败：{exc}")
    if not settings:
        return {"ok": True, "created": 0, "total": 0,
                "message": "该品类下暂无类别价格带设定，请先在「类别价格带设定」中维护"}

    created = 0
    skipped = 0
    for s in settings:
        sub_en = str(s.get("subsub_name_en") or "").strip()
        sub_cn = str(s.get("subsub_name") or "").strip()
        band = str(s.get("band") or "").strip()
        avg_price = _fnum(s.get("avg_price"))
        # 仅带出「已设定价格带且已设定均价」的小类；无设定（band 为空或均价<=0）不带过来
        if not band or avg_price <= 0:
            skipped += 1
            continue
        try:
            exist = store.find_one(
                "plan",
                "fiscal_year=%s AND bu_code=%s AND brand=%s AND category_id=%s AND subsub_name_en=%s AND band=%s",
                (payload.fiscalYear, payload.buCode, payload.brand, cid, sub_en, band),
            ) if sub_en else store.find_one(
                "plan",
                "fiscal_year=%s AND bu_code=%s AND brand=%s AND category_id=%s AND subsub_name=%s AND band=%s",
                (payload.fiscalYear, payload.buCode, payload.brand, cid, sub_cn, band),
            )
        except Exception:  # noqa: BLE001
            exist = None
        if exist:
            continue
        try:
            store.insert_row("plan", {
                "fiscal_year": payload.fiscalYear, "bu_code": payload.buCode, "brand": payload.brand,
                "category_id": cid,
                "category_name": s.get("category_name") or "", "category_name_en": s.get("category_name_en") or "",
                "group_name": s.get("group_name") or "", "group_name_en": s.get("group_name_en") or "",
                "subgroup_name": s.get("subgroup_name") or "", "subgroup_name_en": s.get("subgroup_name_en") or "",
                "subsub_name": sub_cn, "subsub_name_en": sub_en,
                "band": band, "avg_price": avg_price,
                "spu_qty": 0, "skc_qty": 0, "sku_qty": 0,
                "source": "auto", "sort_no": s.get("sort_no") or 0, "creator": operator,
            })
            created += 1
        except Exception:  # noqa: BLE001 唯一键冲突等个别行失败不影响整体
            continue
    store.audit("plan", "init-from-band", operator, new_value=f"{payload.fiscalYear}/{payload.buCode}/{payload.brand}/{cid}")
    return {"ok": True, "created": created, "skipped": skipped, "total": len(settings)}


# ---------------------------------------------------------------------------
# 商品企划：Excel 模板 + 导入
# ---------------------------------------------------------------------------
_PLAN_IMPORT_HEADERS = [
    "category_id", "category_name", "category_name_en",
    "group_name", "group_name_en", "subgroup_name", "subgroup_name_en",
    "subsub_name", "subsub_name_en", "band", "avg_price", "spu_qty", "skc_qty", "sku_qty",
]

# 表头别名（中文/常见写法 → 规范键）
_PLAN_HEADER_ALIAS: Dict[str, str] = {
    "品类编码": "category_id", "品类代码": "category_id", "categoryid": "category_id", "品类": "category_id",
    "品类中文": "category_name", "品类名称": "category_name", "categoryname": "category_name",
    "品类英文": "category_name_en", "categoryename": "category_name_en",
    "大类": "group_name", "大类中文": "group_name", "groupname": "group_name",
    "大类英文": "group_name_en",
    "中类": "subgroup_name", "中类中文": "subgroup_name", "subgroupname": "subgroup_name",
    "中类英文": "subgroup_name_en",
    "小类": "subsub_name", "小类中文": "subsub_name", "subsubname": "subsub_name",
    "小类英文": "subsub_name_en",
    "价格带": "band", "价格区间": "band",
    "均价": "avg_price", "平均价": "avg_price",
    "款数量": "spu_qty", "款数": "spu_qty", "spu": "spu_qty", "spu数量": "spu_qty", "spuqty": "spu_qty",
    "款色数量": "skc_qty", "款色数": "skc_qty", "skc": "skc_qty", "skc数量": "skc_qty", "skcqty": "skc_qty",
    "sku数量": "sku_qty", "sku数": "sku_qty", "sku": "sku_qty", "skuqty": "sku_qty",
}


def _clean(v: Any) -> str:
    if v is None:
        return ""
    if hasattr(v, "strftime"):
        return v.strftime("%Y-%m-%d")
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v).strip()


def _canon(h: Any) -> str:
    key = _clean(h).lower().replace(" ", "").replace("_", "").replace("-", "")
    # 先按原文精确别名
    raw = _clean(h)
    if raw in _PLAN_HEADER_ALIAS:
        return _PLAN_HEADER_ALIAS[raw]
    for alias, field in _PLAN_HEADER_ALIAS.items():
        if alias.lower().replace(" ", "").replace("_", "").replace("-", "") == key:
            return field
    return key


@router.get("/plan/import-template")
def plan_import_template(user: dict = Depends(get_current_user)):
    try:
        from openpyxl import Workbook
    except ImportError:
        raise HTTPException(status_code=500, detail="openpyxl 未安装，无法生成模板")
    wb = Workbook()
    ws = wb.active
    ws.title = "商品企划"
    header = ["品类编码", "品类中文", "品类英文", "大类", "大类英文", "中类", "中类英文",
              "小类", "小类英文", "价格带", "均价", "款数量(SPU)", "款色数量(SKC)", "SKU数量"]
    ws.append(header)
    ws.append(["200", "鞋类", "Shoes", "Street", "Street", "Street Frenum", "Street Frenum",
               "BR Trek Runner Sneaker", "BR Trek Runner Sneaker", "300-399", 350, 12, 36, 120])
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="OTB_merchandise_plan_template.xlsx"'},
    )


@router.post("/plan/import")
async def plan_import(
    file: UploadFile = File(...), fiscalYear: str = "FY2027", buCode: str = "", brand: str = "",
    user: dict = Depends(get_current_user),
):
    operator = _user(user)
    content = await file.read()
    try:
        from openpyxl import load_workbook
        wb = load_workbook(io.BytesIO(content), data_only=True)
        ws = wb.active
        headers = [_canon(c.value) for c in ws[1]]
        raw_rows = list(ws.iter_rows(min_row=2, values_only=True))
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=f"文件解析失败：{exc}")

    if "category_id" not in headers:
        raise HTTPException(status_code=400, detail="表头缺少「品类编码 / category_id」列")

    inserted = updated = skipped = 0
    errors: List[str] = []
    for idx, values in enumerate(raw_rows, start=2):
        payload: Dict[str, Any] = {}
        for i, field in enumerate(headers):
            if not field or i >= len(values):
                continue
            val = _clean(values[i])
            if val != "":
                payload[field] = val
        cid = str(payload.get("category_id") or "").strip()
        if not cid:
            skipped += 1
            continue
        sub_en = str(payload.get("subsub_name_en") or "").strip()
        sub_cn = str(payload.get("subsub_name") or "").strip()
        band = str(payload.get("band") or "").strip()
        data: Dict[str, Any] = {
            "fiscal_year": fiscalYear, "bu_code": buCode, "brand": brand,
            "category_id": cid,
            "category_name": payload.get("category_name") or "",
            "category_name_en": payload.get("category_name_en") or "",
            "group_name": payload.get("group_name") or "",
            "group_name_en": payload.get("group_name_en") or "",
            "subgroup_name": payload.get("subgroup_name") or "",
            "subgroup_name_en": payload.get("subgroup_name_en") or "",
            "subsub_name": sub_cn, "subsub_name_en": sub_en,
            "band": band,
            "avg_price": _fnum(payload.get("avg_price")),
            "spu_qty": int(_fnum(payload.get("spu_qty"))),
            "skc_qty": int(_fnum(payload.get("skc_qty"))),
            "sku_qty": int(_fnum(payload.get("sku_qty"))),
            "source": "manual",
            "modifier": operator,
        }
        try:
            # 匹配键：品类 + 价格带 + 小类（优先英文名，回退中文名）
            if sub_en:
                exist = store.find_one(
                    "plan",
                    "fiscal_year=%s AND bu_code=%s AND brand=%s AND category_id=%s AND subsub_name_en=%s AND band=%s",
                    (fiscalYear, buCode, brand, cid, sub_en, band),
                )
            elif sub_cn:
                exist = store.find_one(
                    "plan",
                    "fiscal_year=%s AND bu_code=%s AND brand=%s AND category_id=%s AND subsub_name=%s AND band=%s",
                    (fiscalYear, buCode, brand, cid, sub_cn, band),
                )
            else:
                exist = None
            if exist:
                data["modifytime"] = datetime.now()
                store.update_row("plan", int(exist["id"]), data)
                updated += 1
            else:
                data["creator"] = operator
                store.insert_row("plan", data)
                inserted += 1
        except Exception as exc:  # noqa: BLE001
            errors.append(f"第 {idx} 行（{cid}）：{exc}")

    store.audit("plan", "import", operator, new_value=f"新增{inserted}/更新{updated}/跳过{skipped}")
    return {"ok": True, "inserted": inserted, "updated": updated, "skipped": skipped, "errors": errors[:20]}
