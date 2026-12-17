"""
MMS 2027 OTB 编制系统 · 十菜单 API

统一前缀 /api/otb-planning。所有写操作记录审计；确认后的数据由下游引用。
"""
from __future__ import annotations

import io
import json
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.core.auth import get_current_user
from app.core.config import settings
from app.services.master_data import shop as master_shop
from app.services.otb_planning import engine, store

logger = logging.getLogger(__name__)

router = APIRouter(prefix=f"{settings.API_PREFIX}/otb-planning", tags=["MMS2027 OTB编制"])


# ---------------------------------------------------------------------------
# 请求模型
# ---------------------------------------------------------------------------
class RowIn(BaseModel):
    data: Dict[str, Any] = {}


class CellIn(BaseModel):
    id: int = 0
    field: str
    value: Any
    fiscalYear: str = "FY2027"
    buCode: str = ""
    categoryId: str = ""


class OwnerIn(BaseModel):
    usercode: str
    fiscalYear: str = "FY2027"
    buCode: str = ""
    categories: List[Dict[str, Any]] = []


class ImportIn(BaseModel):
    fiscalYear: str = "FY2027"
    rows: List[Dict[str, Any]] = []


class ActionIn(BaseModel):
    fiscalYear: str = "FY2027"
    buCode: str = ""
    id: Optional[int] = None
    extra: Dict[str, Any] = {}


# 与 OTB_purchase_split_line / OTB_sales_split_line 建表字段保持一致，
# 引擎会产出仅供前端展示的临时键（如 q1m4），入库前需剔除。
_PURCHASE_LINE_FIELDS = (
    {"split_id", "table_code", "category_id", "category_name",
     "ratio_q1", "ratio_q2", "ratio_q3", "ratio_q4", "annual_target", "total_diff", "sort_no"}
    | {f"q{q}_total" for q in range(1, 5)}
    | {f"q{q}_diff" for q in range(1, 5)}
    | {f"q{q}m{j}" for q in range(1, 5) for j in range(1, 4)}
)

_SALES_LINE_FIELDS = (
    {"split_id", "category_id", "category_name", "category_name_en", "annual_target", "sort_no"}
    | {f"q{q}_share" for q in range(1, 5)}
    | {f"q{q}" for q in range(1, 5)}
    | {f"q{q}m{j}" for q in range(1, 5) for j in range(1, 4)}
)


# ---------------------------------------------------------------------------
# 工具
# ---------------------------------------------------------------------------
def _user(user: dict) -> str:
    return str(user.get("usercode") or user.get("accountname") or "sys")


def _fail(exc: Exception, status_code: int = 400):
    raise HTTPException(status_code=status_code, detail=str(exc))


def _relationship_category_index(bu_code: str):
    """按「品牌-品类关系」生成 {category_id: 排序下标} 与 {category_id: {zh, en, brand}}。

    关系表 brand_category_rel 的 sort_no 即「品牌-品类关系」页的展示顺序；
    同一品类若在多个品牌下出现，取首次出现的位置与首个非空名称（品牌同理取首个非空）。
    """
    order: Dict[str, int] = {}
    meta: Dict[str, Dict[str, str]] = {}
    for c in store.brand_categories(bu_code or None):
        cid = str(c.get("categoryid") or "").strip()
        if not cid:
            continue
        if cid not in order:
            order[cid] = len(order)
        m = meta.setdefault(cid, {"zh": "", "en": "", "brand": ""})
        if not m["zh"]:
            m["zh"] = str(c.get("category_note") or "").strip()
        if not m["en"]:
            m["en"] = str(c.get("categoryname") or "").strip()
        if not m["brand"]:
            m["brand"] = str(c.get("brand_name") or "").strip()
    return order, meta


def _apply_relationship_order(rows: List[Dict[str, Any]], bu_code: str) -> List[Dict[str, Any]]:
    """按「品牌-品类关系」顺序重排品类行，并为每行补全英文名与品牌名。

    - 排序：以关系顺序为主键；关系表未收录的品类回退原 sort_no / category_id 排到末尾。
    - 英文名：采购明细表无 category_name_en 列，统一从关系表 categoryname 补全，
      保证英文界面可直接显示（销售明细本身已有该列，此处一并以关系表为准刷新）。
    - 品牌名：分解明细表无 brand_name 列，按品类从关系表 brand_name 补全，
      供前端「品牌查询」按品牌筛选品类行。
    """
    order, meta = _relationship_category_index(bu_code)

    def sort_key(r: Dict[str, Any]):
        cid = str(r.get("category_id") or "").strip()
        return (order.get(cid, 10 ** 6), str(r.get("sort_no") or 0), cid)

    rows.sort(key=sort_key)
    for r in rows:
        cid = str(r.get("category_id") or "").strip()
        m = meta.get(cid)
        if not m:
            continue
        if m.get("en"):
            r["category_name_en"] = m["en"]
        if not str(r.get("category_name") or "").strip() and m.get("zh"):
            r["category_name"] = m["zh"]
        if m.get("brand"):
            r["brand_name"] = m["brand"]
    return rows


def _export_xlsx(rows: List[Dict[str, Any]], filename: str, number_format: str | None = None) -> StreamingResponse:
    try:
        from openpyxl import Workbook
    except ImportError:
        raise HTTPException(status_code=500, detail="openpyxl 未安装，无法导出")
    wb = Workbook()
    ws = wb.active
    ws.title = "data"
    keys: List[str] = []
    for row in rows:
        for k in row:
            if k not in keys:
                keys.append(k)
    ws.append(keys)
    for row in rows:
        ws.append([row.get(k) for k in keys])
    # 目标金额导出统一 3 位小数显示（只对浮点/Decimal 数值列生效，不动 id 等整数列）
    if number_format:
        from decimal import Decimal
        for cells in ws.iter_rows(min_row=2):
            for cell in cells:
                if isinstance(cell.value, (float, Decimal)):
                    cell.number_format = number_format
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}.xlsx"'},
    )


#: 季度确认列（q1_status..q4_status）是否已随升级脚本落地，缓存一次
_QSTATUS_READY: Optional[bool] = None


def _qstatus_ready() -> bool:
    """判断 OTB_sales_split 是否已具备 q*_status 列；未升级时相关功能优雅降级。"""
    global _QSTATUS_READY
    if _QSTATUS_READY is None:
        try:
            _QSTATUS_READY = store.column_exists("sales_split", "q1_status")
        except Exception:
            _QSTATUS_READY = False
    return bool(_QSTATUS_READY)


_PQSTATUS_READY: Optional[bool] = None


def _purchase_qstatus_ready() -> bool:
    """判断 OTB_purchase_split 是否已具备 q*_status 列；未升级时采购按季确认功能优雅降级。"""
    global _PQSTATUS_READY
    if _PQSTATUS_READY is None:
        try:
            _PQSTATUS_READY = store.column_exists("purchase_split", "q1_status")
        except Exception:
            _PQSTATUS_READY = False
    return bool(_PQSTATUS_READY)


_PPARTSTATUS_READY: Optional[bool] = None


def _purchase_part_ready() -> bool:
    """判断 OTB_purchase_split 是否已具备 q*_new_status / q*_old_status 列（新老品分开确认）。"""
    global _PPARTSTATUS_READY
    if _PPARTSTATUS_READY is None:
        try:
            _PPARTSTATUS_READY = store.column_exists("purchase_split", "q1_new_status")
        except Exception:
            _PPARTSTATUS_READY = False
    return bool(_PPARTSTATUS_READY)


def _sync_purchase_quarter_aggregate(master_id: int) -> None:
    """根据新品/老品两个分项状态聚合该季 q{q}_status：
    同季新品与老品均确认 → confirmed，否则 draft；四季全部 confirmed 时主表 status 置 confirmed。"""
    m = store.get_row("purchase_split", int(master_id))
    if not m:
        return
    upd: Dict[str, Any] = {}
    all_q = True
    for q in range(1, 5):
        both = ((m.get(f"q{q}_new_status") or "draft") == "confirmed"
                and (m.get(f"q{q}_old_status") or "draft") == "confirmed")
        upd[f"q{q}_status"] = "confirmed" if both else "draft"
        if not both:
            all_q = False
    upd["status"] = "confirmed" if all_q else "draft"
    store.update_row("purchase_split", int(master_id), upd)


def _quarter_of_purchase_field(field: str) -> int:
    """从采购行可编辑字段解析所属季度：ratio_q2 / q2_total / q2m1 -> 2。"""
    if field.startswith("ratio_q"):
        s = field[len("ratio_q"):]
    elif field.startswith("q"):
        s = field[1:]
    else:
        return 0
    d = 0
    for ch in s:
        if ch.isdigit():
            d = d * 10 + int(ch)
        else:
            break
    return d if d in (1, 2, 3, 4) else 0


def _require_sales_quarter_confirmed(purchase_split_id: int, q: int) -> None:
    """采购分解某季度的编辑，要求对应销售分解该季度已确认。"""
    split = store.get_row("purchase_split", purchase_split_id)
    if not split:
        return
    sm = store.find_one("sales_split", "fiscal_year=%s AND bu_code=%s",
                        (split["fiscal_year"], split["bu_code"]))
    if not sm:
        raise ValueError("请先生成并确认销售分解")
    if (sm.get(f"q{q}_status") or "draft") != "confirmed":
        raise ValueError(f"销售分解 Q{q} 尚未确认，不能编辑该季度采购")


def _require_purchase_quarter_editable(purchase_split_id: int, q: int, table_code: str = "") -> None:
    """采购分解某季度的编辑门禁。

    新老品分开确认启用后：表 A（新品）以 q{q}_new_status 锁定，表 B（老品）以 q{q}_old_status 锁定；
    未启用时退回整季 q{q}_status。
    """
    if not _purchase_qstatus_ready():
        return
    pm = store.get_row("purchase_split", int(purchase_split_id or 0))
    if not pm:
        return
    if _purchase_part_ready() and table_code in ("A", "B"):
        col = f"q{q}_new_status" if table_code == "A" else f"q{q}_old_status"
        part_name = "新品" if table_code == "A" else "老品"
        if (pm.get(col) or "draft") == "confirmed":
            raise ValueError(f"采购分解 Q{q} {part_name}已确认，如需修改请先取消确认")
        return
    if (pm.get(f"q{q}_status") or "draft") == "confirmed":
        raise ValueError(f"采购分解 Q{q} 已确认，如需修改请先取消确认")


def _set_cell(key: str, row_id: int, field: str, value: Any, operator: str) -> Dict[str, Any]:
    allowed = {
        "shop": {"shopname", "shoplname", "brand", "openingtime", "shoplevel", "shopclass", "shoptype", "shopstatus", "closetime", "country", "city"},
        "currency": {"srccurrency", "tarcurrency", "exrate"},
        "tax": {"country", "currency", "tax_rate", "status"},
        "fiscal": {"fiscal_year", "bu_code", "status"},
        "owner": {"usercode", "accountname", "postcode", "postname", "categoryid", "category_name", "category_name_en", "is_primary", "status"},
        "plan": {"category_id", "category_name", "category_name_en", "group_name", "group_name_en",
                 "subgroup_name", "subgroup_name_en", "subsub_name", "subsub_name_en", "band", "avg_price",
                 "spu_qty", "skc_qty", "sku_qty", "brand", "season", "sort_no", "status"},
        "country_target": {f"m{i}" for i in range(1, 13)} | {"exrate", "tax_rate", "src_currency"},
        "shop_target": {f"m{i}" for i in range(1, 13)} | {"exrate", "tax_rate", "src_currency"},
        "sales_split_line": {f"q{q}_share" for q in range(1, 5)},
        # 采购分解：采购总值为派生只读（按比例÷售罄率÷折扣率计算），仅比例与月度值可录入
        "purchase_split_line": {f"ratio_q{q}" for q in range(1, 5)}
        | {f"q{q}m{j}" for q in range(1, 5) for j in range(1, 4)},
    }
    if field not in allowed.get(key, set()):
        raise ValueError(f"{key}.{field} 不允许编辑")
    row = store.get_row(key, row_id)
    if not row:
        raise ValueError("记录不存在")
    # 国家销售目标：仅「手工导入且未确认」允许改月值。
    # 由门店销售目标生成（source=auto）或已确认（status=confirmed）的月份值必须锁定。
    if key == "country_target" and field in {f"m{i}" for i in range(1, 13)}:
        if row.get("status") == "confirmed":
            raise ValueError("该国家销售目标已确认，月份值不可调整")
        if row.get("source") != "manual":
            raise ValueError("该国家销售目标由门店销售目标生成，月份值不可调整；如需修改请手工导入未税目标")
    # 门店销售目标：全部由导入生成，各月门店金额一律不可修改（需调整请重新导入）。
    if key == "shop_target" and field in {f"m{i}" for i in range(1, 13)}:
        raise ValueError("门店销售目标由导入生成，各月门店金额不可修改；如需调整请重新导入")
    # 目标金额统一 3 位小数，避免绕过前端 precision 直接写库造成精度不一致
    if key in ("country_target", "shop_target") and field in {f"m{i}" for i in range(1, 13)}:
        value = engine.r3(value)
    # 采购分解行：对应季度销售分解未确认前不可编辑
    if key == "purchase_split_line":
        pq = _quarter_of_purchase_field(field)
        if pq:
            _require_sales_quarter_confirmed(int(row.get("split_id") or 0), pq)
            _require_purchase_quarter_editable(int(row.get("split_id") or 0), pq, str(row.get("table_code") or ""))
    # 销售分解：已确认季度的占比锁定，需先「取消确认」再改
    if key == "sales_split_line" and field.startswith("q") and field.endswith("_share"):
        try:
            q = int(field[1])
        except (IndexError, ValueError):
            q = 0
        if q in (1, 2, 3, 4):
            sm = store.get_row("sales_split", int(row.get("split_id") or 0))
            if sm and (sm.get(f"q{q}_status") or "draft") == "confirmed":
                raise ValueError(f"Q{q} 已确认，如需修改请先取消确认")
    old = row.get(field)
    # 明细表 OTB_sales_split_line / OTB_purchase_split_line 无 modifier 列，不能写该字段（否则 1054）
    data: Dict[str, Any] = {field: value}
    if key not in ("sales_split_line", "purchase_split_line"):
        data["modifier"] = operator
    store.update_row(key, row_id, data)
    store.audit(key, "cell", operator, row_id, field, old, value)

    # 换算与派生同步（门店/国家目标页只维护未税，不做含税换算；含税口径由销售目标查询计算）
    if key == "country_target":
        _recalc_country_target(row_id)
    elif key == "sales_split_line":
        _recalc_sales_line(row_id)
    elif key == "purchase_split_line":
        _recalc_purchase_line(row_id)
    return store.get_row(key, row_id) or {}


def _recalc_country_target(row_id: int) -> None:
    row = store.get_row("country_target", row_id)
    if not row:
        return
    months = [engine.num(row.get(f"m{i}")) for i in range(1, 13)]
    aed = [engine.aed_wan(v, row.get("exrate"), row.get("tax_rate")) for v in months]
    payload = {f"m{i}_aed": aed[i - 1] for i in range(1, 13)}
    for q in range(4):
        payload[f"q{q + 1}_aed"] = engine.r3(sum(aed[3 * q:3 * q + 3]))
    payload["annual_aed"] = engine.r3(sum(aed))
    store.update_row("country_target", row_id, payload)


def _recalc_shop_target(row_id: int) -> None:
    row = store.get_row("shop_target", row_id)
    if not row:
        return
    months = [engine.num(row.get(f"m{i}")) for i in range(1, 13)]
    aed = [engine.aed_wan(v, row.get("exrate"), row.get("tax_rate")) for v in months]
    payload = {f"m{i}_aed": aed[i - 1] for i in range(1, 13)}
    payload["annual_aed"] = engine.r3(sum(aed))
    store.update_row("shop_target", row_id, payload)


def _recalc_sales_line(row_id: int) -> None:
    line = store.get_row("sales_split_line", row_id)
    if not line:
        return
    master = store.get_row("sales_split", int(line["split_id"]))
    targets = store.list_rows("total_target", "fiscal_year=%s", (master["fiscal_year"],))
    total_by_country = {
        str(r["country"]): [engine.num(r.get(f"q{q}")) for q in range(1, 5)]
        for r in targets
    }
    weights = engine.monthly_weights_from_targets(targets)
    totals = [sum(v[q] for v in total_by_country.values()) for q in range(4)]
    payload: Dict[str, Any] = {}
    for q in range(4):
        share = engine.num(line.get(f"q{q + 1}_share"))
        qv = engine.r1(totals[q] * share / 100.0)
        payload[f"q{q + 1}"] = qv
        vals = engine.spread(qv, weights[q])
        for j in range(3):
            payload[f"q{q + 1}m{j + 1}"] = vals[j]
    payload["annual_target"] = engine.r1(sum(payload[f"q{q + 1}"] for q in range(4)))
    store.update_row("sales_split_line", row_id, payload)


def _recalc_purchase_line(row_id: int) -> None:
    """采购分解派生重算（表A/B/C）。

    采购总值为派生只读：季度采购总值 = 季度销售 × 比例 ÷ 售罄率(0.75) ÷ 折扣率(0.95)；
    JAN/FEB/MAR 月度值为可编辑输入，差异值 = 采购总值 − 月度汇总值（JAN+FEB+MAR）；表C = 表A + 表B。
    编辑比例或月度值后统一在此重算：**月度值保持用户已录入值，不被覆盖**。
    """
    line = store.get_row("purchase_split_line", row_id)
    if not line:
        return
    split_id = int(line["split_id"])
    if line["table_code"] == "C":
        return
    cat = line["category_id"]
    siblings = store.list_rows("purchase_split_line", "split_id=%s AND category_id=%s", (split_id, cat))
    a = next((r for r in siblings if r["table_code"] == "A"), None)
    b = next((r for r in siblings if r["table_code"] == "B"), None)
    purchase_master = store.get_row("purchase_split", split_id)
    sales_split = store.find_one("sales_split", "fiscal_year=%s AND bu_code=%s",
                                 (purchase_master["fiscal_year"], purchase_master["bu_code"]))
    sales_line = (store.find_one("sales_split_line", "split_id=%s AND category_id=%s",
                                 (sales_split["id"], cat)) if sales_split else None) or {}
    sales_q = [engine.num(sales_line.get(f"q{q}")) for q in range(1, 5)]
    # OTB 参数（售罄率/折扣率）取该财年×BU 的有效值；缺省 75/95
    st_pct, dc_pct = _effective_purchase_param(purchase_master["fiscal_year"], purchase_master["bu_code"])

    if a:
        a_totals: List[float] = []
        upd: Dict[str, Any] = {}
        month_sum_all = 0.0
        for q in range(4):
            ratio = engine.num(a.get(f"ratio_q{q + 1}"))
            aq = engine.purchase_value(sales_q[q], ratio, st_pct, dc_pct)
            a_totals.append(aq)
            msum = sum(engine.num(a.get(f"q{q + 1}m{j}")) for j in range(1, 4))
            month_sum_all += msum
            upd[f"q{q + 1}_total"] = aq
            upd[f"q{q + 1}_diff"] = engine.r1(aq - msum)
        annual = engine.r1(sum(a_totals))
        upd["annual_target"] = annual
        # 年度差异值 = 年度采购目标 − 全年 12 个月手工值汇总
        upd["total_diff"] = engine.r1(annual - month_sum_all)
        store.update_row("purchase_split_line", int(a["id"]), upd)

    if b:
        a_ratio = {q: engine.num((a or b).get(f"ratio_q{q}")) for q in range(1, 5)}
        b_totals: List[float] = []
        upd = {}
        month_sum_all = 0.0
        for q in range(4):
            ratio_b = 100.0 - a_ratio[q + 1]
            # 老品采购 = 季度销售 × 老品比例（= 季度销售 − 新品销售，不除售罄率/折扣率）
            bq = engine.old_purchase_value(sales_q[q], ratio_b)
            b_totals.append(bq)
            msum = sum(engine.num(b.get(f"q{q + 1}m{j}")) for j in range(1, 4))
            month_sum_all += msum
            upd[f"ratio_q{q + 1}"] = engine.r2(ratio_b)
            upd[f"q{q + 1}_total"] = bq
            upd[f"q{q + 1}_diff"] = engine.r1(bq - msum)
        annual = engine.r1(sum(b_totals))
        upd["annual_target"] = annual
        upd["total_diff"] = engine.r1(annual - month_sum_all)
        store.update_row("purchase_split_line", int(b["id"]), upd)

    _sync_table_c(split_id)


def _sync_table_c(split_id: int) -> None:
    rows = store.list_rows("purchase_split_line", "split_id=%s", (split_id,))
    a_map = {r["category_id"]: r for r in rows if r["table_code"] == "A"}
    b_map = {r["category_id"]: r for r in rows if r["table_code"] == "B"}
    c_rows = [r for r in rows if r["table_code"] == "C"]
    for c in c_rows:
        a, b = a_map.get(c["category_id"], {}), b_map.get(c["category_id"], {})
        payload = {"annual_target": engine.r1(engine.num(a.get("annual_target")) + engine.num(b.get("annual_target")))}
        c_month_all = 0.0
        for q in range(4):
            c_total = engine.r1(engine.num(a.get(f"q{q + 1}_total")) + engine.num(b.get(f"q{q + 1}_total")))
            payload[f"q{q + 1}_total"] = c_total
            qm_sum = 0.0
            for j in range(1, 4):
                mval = engine.r1(engine.num(a.get(f"q{q + 1}m{j}")) + engine.num(b.get(f"q{q + 1}m{j}")))
                payload[f"q{q + 1}m{j}"] = mval
                qm_sum += mval
            c_month_all += qm_sum
            # 表C 季度差值 = 季度采购总值 − 月度汇总（随 A/B 编辑同步刷新）
            payload[f"q{q + 1}_diff"] = engine.r1(c_total - qm_sum)
        payload["total_diff"] = engine.r1(payload["annual_target"] - c_month_all)
        store.update_row("purchase_split_line", int(c["id"]), payload)


def _effective_purchase_param(fiscal_year: str, bu_code: str) -> tuple:
    """取 OTB 采购折算参数（售罄率% / 折扣率%）。

    优先级：BU 专属 → 该财年全局(bu_code='') → 默认 75 / 95。
    参数表不存在（未建 OTB_param_setting）时静默回退默认值，不影响采购分解。
    """
    try:
        row = store.find_one("param", "fiscal_year=%s AND bu_code=%s", (fiscal_year, bu_code or ""))
        if not row and bu_code:
            row = store.find_one("param", "fiscal_year=%s AND bu_code=''", (fiscal_year,))
        if row:
            st = engine.num(row.get("sellthrough_rate")) or 75.0
            dc = engine.num(row.get("discount_rate")) or 95.0
            return st, dc
    except Exception:
        pass
    return 75.0, 95.0


# ---------------------------------------------------------------------------
# 菜单 1/2 · 门店与汇率
# ---------------------------------------------------------------------------
@router.get("/shop/list")
def shop_list(keyword: str = "", country: str = "", user: dict = Depends(get_current_user)):
    where, params = ["1=1"], []
    if keyword:
        where.append("(shopid LIKE %s OR shopname LIKE %s)")
        params += [f"%{keyword}%", f"%{keyword}%"]
    if country:
        where.append("country=%s")
        params.append(country)
    return {"items": store.list_rows("shop", " AND ".join(where), tuple(params), "shopid")}


@router.post("/shop/sync")
def shop_sync(user: dict = Depends(get_current_user)):
    """仅当 OTB_shop 无任何明细时允许从源表同步，已有数据一律拒绝。"""
    existing = store.count_rows("shop")
    if existing:
        raise HTTPException(status_code=400, detail=f"门店明细已有 {existing} 条数据，不允许从源表同步")
    return {"ok": True, "synced": store.sync_shops(_user(user))}


@router.post("/shop")
def shop_create(payload: RowIn, user: dict = Depends(get_current_user)):
    data = store.normalize_shop_codes(dict(payload.data))
    data.setdefault("dbsplitcode", "1")
    data.setdefault("creator", _user(user))
    data.setdefault("modifier", _user(user))
    row_id = store.insert_row("shop", data)
    store.audit("shop", "create", _user(user), row_id, new_value=json.dumps(data, ensure_ascii=False))
    return {"ok": True, "id": row_id}


@router.put("/shop/{row_id}")
def shop_update(row_id: int, payload: RowIn, user: dict = Depends(get_current_user)):
    data = store.normalize_shop_codes(dict(payload.data))
    store.update_row("shop", row_id, data)
    store.audit("shop", "update", _user(user), row_id, new_value=json.dumps(data, ensure_ascii=False))
    return {"ok": True}


@router.get("/shop/export")
def shop_export(user: dict = Depends(get_current_user)):
    return _export_xlsx(store.list_rows("shop"), "OTB_shop")


@router.delete("/shop/{row_id}")
def shop_delete(row_id: int, user: dict = Depends(get_current_user)):
    store.delete_row("shop", row_id)
    store.audit("shop", "delete", _user(user), row_id)
    return {"ok": True}


#: 门店导入表头映射：中英文/别名 → OTB_shop 字段
_SHOP_IMPORT_HEADERS = {
    "shopid": "shopid", "门店编码": "shopid", "机构编码": "shopid", "门店编号": "shopid",
    "shopname": "shopname", "门店简称": "shopname",
    "shoplname": "shoplname", "门店全称": "shoplname", "门店名称": "shoplname", "机构名称": "shoplname",
    "brand": "brand", "品牌": "brand", "机构品牌": "brand", "门店品牌": "brand",
    "country": "country", "国家": "country",
    "city": "city", "城市": "city", "fax": "city",
    "shoplevel": "shoplevel", "级别": "shoplevel", "门店级别": "shoplevel", "店型": "shoplevel",
    "shopclass": "shopclass", "分类": "shopclass", "门店分类": "shopclass", "门店类别": "shopclass", "门店等级": "shopclass",
    "shoptype": "shoptype", "类型": "shoptype", "业态": "shoptype", "机构业态": "shoptype", "门店类型": "shoptype",
    "shopstatus": "shopstatus", "状态": "shopstatus", "机构状态": "shopstatus", "门店状态": "shopstatus",
    "openingtime": "openingtime", "开业时间": "openingtime",
    "closetime": "closetime", "闭店时间": "closetime",
}

_SHOP_IMPORT_TEMPLATE = [
    "门店编码", "门店简称", "门店全称", "品牌", "国家", "城市",
    "门店级别", "门店分类", "门店类型", "门店状态", "开业时间", "闭店时间",
]


def _cell_text(value: Any) -> str:
    """单元格值转文本：日期只保留 yyyy-mm-dd，数字去掉多余小数。"""
    if value is None:
        return ""
    if hasattr(value, "strftime"):
        return value.strftime("%Y-%m-%d")
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def _clean_header(value: Any) -> str:
    """表头归一化：去空格/下划线/连字符、统一小写。

    实际业务文件常出现 shopID、M1、Shop Name、门店 编号 等写法，
    直接按字面匹配会整表落空（导入 0 条），这里统一收敛成规范键。
    """
    s = _cell_text(value).lower()
    for ch in (" ", "\u3000", "_", "-", "\t"):
        s = s.replace(ch, "")
    return s


#: 月份表头别名 → m1..m12（大写 M1 / JAN / 1月 / January 均认）
_MONTH_HEADER_KEYS: Dict[str, str] = {}
for _i in range(1, 13):
    _month = engine.MONTHS[_i - 1]           # JAN / FEB ...
    for _alias in (f"m{_i}", _month.lower(), f"{_i}月", f"{_i}月份",
                   f"month{_i}", f"month_{_i}", f"第{_i}月"):
        _MONTH_HEADER_KEYS[_clean_header(_alias)] = f"m{_i}"

#: 其它字段别名 → 规范键
_FIELD_HEADER_KEYS: Dict[str, str] = {
    "shopid": "shopid", "shopcode": "shopid", "shopno": "shopid",
    "门店编号": "shopid", "门店编码": "shopid", "机构编码": "shopid", "机构编号": "shopid",
    "店号": "shopid", "店铺编码": "shopid", "店铺编号": "shopid",
    "shopname": "shopname", "门店简称": "shopname", "门店名称": "shopname",
    "shoplname": "shoplname", "门店全称": "shoplname", "机构名称": "shoplname",
    "country": "country", "国家": "country",
    "brand": "brand", "brandid": "brand", "brandcode": "brand",
    "品牌": "brand", "品牌编码": "brand", "品牌id": "brand",
    "currency": "currency", "币种": "currency", "srccurrency": "srccurrency",
    "exrate": "exrate", "汇率": "exrate",
    "taxrate": "taxrate", "税率": "taxrate", "税率%": "taxrate",
}


def _canonical_header(value: Any) -> str:
    """把任意写法的表头转成规范键；月份统一成 m1..m12。"""
    key = _clean_header(value)
    if key in _MONTH_HEADER_KEYS:
        return _MONTH_HEADER_KEYS[key]
    return _FIELD_HEADER_KEYS.get(key, key)


def _read_import_rows(content: bytes) -> List[Dict[str, Any]]:
    """读取 Excel 首个 sheet，表头归一化后返回 [{规范键: 值}]。"""
    from openpyxl import load_workbook
    wb = load_workbook(io.BytesIO(content), data_only=True)
    ws = wb.active
    headers = [_canonical_header(c.value) for c in ws[1]]
    out: List[Dict[str, Any]] = []
    for values in ws.iter_rows(min_row=2, values_only=True):
        out.append({headers[i]: values[i] for i in range(min(len(headers), len(values))) if headers[i]})
    return out


@router.get("/shop/lookups")
def shop_lookups(user: dict = Depends(get_current_user)):
    """与主数据「机构资料」完全一致的编码字典（直接复用其服务）。"""
    try:
        data = master_shop.shop_lookups()
    except Exception as exc:  # noqa: BLE001
        logger.warning("读取门店字典失败：%s", exc)
        data = {}
    # 源表城市字段是 fax，前端按 city 取值，补一个别名
    if data.get("fax") and "city" not in data:
        data["city"] = data["fax"]
    return {"lookups": data}


@router.get("/shop/import-template")
def shop_import_template(user: dict = Depends(get_current_user)):
    """下载导入模板（仅表头 + 一行示例）。"""
    try:
        from openpyxl import Workbook
    except ImportError:
        raise HTTPException(status_code=500, detail="openpyxl 未安装，无法生成模板")
    wb = Workbook()
    ws = wb.active
    ws.title = "OTB门店"
    ws.append(_SHOP_IMPORT_TEMPLATE)
    ws.append(["SH0001", "示例门店", "示例门店全称", "1", "1", "1", "1", "1", "11", "1", "2026-01-01", ""])
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="OTB_shop_import_template.xlsx"'},
    )


@router.post("/shop/import")
async def shop_import(file: UploadFile = File(...), user: dict = Depends(get_current_user)):
    """
    门店导入：按「门店编码」upsert。
    表头支持中文（门店编码/门店全称/品牌/国家/城市/级别/分类/类型/状态/开业时间/闭店时间）
    或字段名（shopid/shoplname/brand/country/city/shoplevel/shopclass/shoptype/shopstatus/openingtime/closetime）。
    字典列可直接填编码，页面会按主数据字典翻译成名称。
    """
    content = await file.read()
    try:
        from openpyxl import load_workbook
        wb = load_workbook(io.BytesIO(content), data_only=True)
        ws = wb.active
        headers = [_canonical_header(c.value) for c in ws[1]]
        raw_rows = list(ws.iter_rows(min_row=2, values_only=True))
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=f"文件解析失败：{exc}")

    fields: List[str] = []
    for h in headers:
        fields.append(_SHOP_IMPORT_HEADERS.get(h, ""))
    if "shopid" not in fields:
        raise HTTPException(status_code=400, detail="表头缺少「门店编码 / shopid」列")

    inserted = updated = skipped = 0
    errors: List[str] = []
    for idx, values in enumerate(raw_rows, start=2):
        payload: Dict[str, Any] = {}
        for i, field in enumerate(fields):
            if not field or i >= len(values):
                continue
            text = _cell_text(values[i])
            if text == "":
                continue
            payload[field] = text
        shopid = str(payload.get("shopid") or "").strip()
        if not shopid:
            skipped += 1
            continue
        payload["shopid"] = shopid
        payload.setdefault("dbsplitcode", "1")
        payload["modifier"] = _user(user)
        # 字典列允许填名称，落库前统一转成编码
        store.normalize_shop_codes(payload)
        try:
            exists = store.find_one("shop", "shopid=%s", (shopid,))
            if exists:
                store.update_row("shop", int(exists["id"]), payload)
                updated += 1
            else:
                payload["creator"] = _user(user)
                store.insert_row("shop", payload)
                inserted += 1
        except Exception as exc:  # noqa: BLE001
            errors.append(f"第 {idx} 行（{shopid}）：{exc}")

    store.audit("shop", "import", _user(user), new_value=f"新增{inserted}/更新{updated}/跳过{skipped}")
    return {"ok": True, "inserted": inserted, "updated": updated, "skipped": skipped, "errors": errors[:20]}


@router.get("/currency/list")
def currency_list(user: dict = Depends(get_current_user)):
    return {"items": store.list_rows("currency", order="srccurrency")}


@router.post("/currency/sync")
def currency_sync(user: dict = Depends(get_current_user)):
    """仅当 OTB_currencyExchangeRate 无任何明细时允许从源表同步。"""
    existing = store.count_rows("currency")
    if existing:
        raise HTTPException(status_code=400, detail=f"币种汇率明细已有 {existing} 条数据，不允许从源表同步")
    return {"ok": True, "synced": store.sync_currency(_user(user))}


@router.post("/currency")
def currency_create(payload: RowIn, user: dict = Depends(get_current_user)):
    data = dict(payload.data)
    # 新增记录统一归属主库分片，引入人/引入时间由系统写入
    data.setdefault("dbsplitcode", "1")
    data.setdefault("creator", _user(user))
    data.setdefault("modifier", _user(user))
    row_id = store.insert_row("currency", data)
    store.audit("currency", "create", _user(user), row_id, new_value=json.dumps(data, ensure_ascii=False, default=str))
    return {"ok": True, "id": row_id}


@router.put("/currency/{row_id}")
def currency_update(row_id: int, payload: RowIn, user: dict = Depends(get_current_user)):
    data = dict(payload.data)
    data["modifier"] = _user(user)
    data["modifytime"] = datetime.now()
    store.update_row("currency", row_id, data)
    store.audit("currency", "update", _user(user), row_id)
    return {"ok": True}


@router.get("/currency/export")
def currency_export(user: dict = Depends(get_current_user)):
    return _export_xlsx(store.list_rows("currency"), "OTB_currencyExchangeRate")


@router.delete("/currency/{row_id}")
def currency_delete(row_id: int, user: dict = Depends(get_current_user)):
    store.delete_row("currency", row_id)
    store.audit("currency", "delete", _user(user), row_id)
    return {"ok": True}


@router.get("/tax/list")
def tax_list(user: dict = Depends(get_current_user)):
    return {"items": store.list_rows("tax", order="country")}


def _normalize_tax_country(data: Dict[str, Any]) -> Dict[str, Any]:
    """国家名称 → 编码，与 OTB_shop / 销售目标口径一致（实现见 store）。"""
    return store.normalize_tax_country(data)


@router.get("/tax/export")
def tax_export(user: dict = Depends(get_current_user)):
    return _export_xlsx(store.list_rows("tax", order="country"), "OTB_country_tax")


@router.post("/tax")
def tax_create(payload: RowIn, user: dict = Depends(get_current_user)):
    data = _normalize_tax_country(dict(payload.data))
    if not data.get("country"):
        raise HTTPException(status_code=400, detail="请选择国家")
    dup = store.find_one("tax", "country=%s", (data["country"],))
    if dup:
        raise HTTPException(status_code=400, detail=f"该国家（{data['country']}）已维护税率，请直接修改")
    data.setdefault("creator", _user(user))
    data.setdefault("modifier", _user(user))
    row_id = store.insert_row("tax", data)
    store.audit("tax", "create", _user(user), row_id, new_value=json.dumps(data, ensure_ascii=False, default=str))
    return {"ok": True, "id": row_id}


@router.put("/tax/{row_id}")
def tax_update(row_id: int, payload: RowIn, user: dict = Depends(get_current_user)):
    data = _normalize_tax_country(dict(payload.data))
    data.setdefault("modifier", _user(user))
    data.setdefault("modifytime", datetime.now())
    store.update_row("tax", row_id, data)
    store.audit("tax", "update", _user(user), row_id)
    return {"ok": True}


@router.delete("/tax/{row_id}")
def tax_delete(row_id: int, user: dict = Depends(get_current_user)):
    store.delete_row("tax", row_id)
    store.audit("tax", "delete", _user(user), row_id)
    return {"ok": True}


# ---------------------------------------------------------------------------
# OTB参数维护 · 售罄率 / 折扣率（按财年；本期仅维护 + 只读引用）
# ---------------------------------------------------------------------------
def _normalize_param(data: Dict[str, Any]) -> Dict[str, Any]:
    out = dict(data)
    out["bu_code"] = (out.get("bu_code") or "").strip()
    for k, label in (("sellthrough_rate", "售罄率"), ("discount_rate", "折扣率")):
        raw = out.get(k)
        if raw is not None and raw != "":
            v = engine.num(raw)
            if v < 0 or v > 100:
                raise HTTPException(status_code=400, detail=f"{label} 须在 0–100% 之间")
            out[k] = v
        else:
            out.pop(k, None)
    return out


@router.get("/param/list")
def param_list(fiscalYear: str = "", user: dict = Depends(get_current_user)):
    where, params = "1=1", []
    if fiscalYear:
        where += " AND fiscal_year=%s"
        params.append(fiscalYear)
    return {"items": store.list_rows("param", where, tuple(params), "fiscal_year DESC, bu_code")}


@router.get("/param/effective")
def param_effective(fiscalYear: str = "FY2027", buCode: str = "", user: dict = Depends(get_current_user)):
    """只读引用：BU 专属优先，否则回退该财年全局(bu_code='')；再否则返回默认 75/95。"""
    row = store.find_one("param", "fiscal_year=%s AND bu_code=%s", (fiscalYear, buCode or ""))
    if not row and buCode:
        row = store.find_one("param", "fiscal_year=%s AND bu_code=''", (fiscalYear,))
    if row:
        return {"ok": True, "source": "db", "fiscal_year": fiscalYear,
                "sellthroughRate": engine.num(row.get("sellthrough_rate")),
                "discountRate": engine.num(row.get("discount_rate"))}
    return {"ok": True, "source": "default", "fiscal_year": fiscalYear,
            "sellthroughRate": 75.0, "discountRate": 95.0}


@router.get("/param/export")
def param_export(fiscalYear: str = "", user: dict = Depends(get_current_user)):
    where, params = "1=1", []
    if fiscalYear:
        where += " AND fiscal_year=%s"
        params.append(fiscalYear)
    return _export_xlsx(store.list_rows("param", where, tuple(params), "fiscal_year DESC, bu_code"), "OTB参数维护")


@router.post("/param")
def param_create(payload: RowIn, user: dict = Depends(get_current_user)):
    data = _normalize_param(dict(payload.data))
    if not data.get("fiscal_year"):
        raise HTTPException(status_code=400, detail="请选择业务财年")
    data.setdefault("status", 1)
    dup = store.find_one("param", "fiscal_year=%s AND bu_code=%s", (data["fiscal_year"], data.get("bu_code", "")))
    if dup:
        raise HTTPException(status_code=400, detail="该财年+BU 已维护参数，请直接修改")
    data.setdefault("creator", _user(user))
    data.setdefault("modifier", _user(user))
    row_id = store.insert_row("param", data)
    store.audit("param", "create", _user(user), row_id, new_value=json.dumps(data, ensure_ascii=False, default=str))
    return {"ok": True, "id": row_id}


@router.put("/param/{row_id}")
def param_update(row_id: int, payload: RowIn, user: dict = Depends(get_current_user)):
    data = _normalize_param(dict(payload.data))
    data.setdefault("modifier", _user(user))
    data.setdefault("modifytime", datetime.now())
    store.update_row("param", row_id, data)
    store.audit("param", "update", _user(user), row_id)
    return {"ok": True}


@router.delete("/param/{row_id}")
def param_delete(row_id: int, user: dict = Depends(get_current_user)):
    store.delete_row("param", row_id)
    store.audit("param", "delete", _user(user), row_id)
    return {"ok": True}


# ---------------------------------------------------------------------------
# 菜单 3/4 · 业务财年与品类人员
# ---------------------------------------------------------------------------
@router.get("/fiscal/bu-options")
def fiscal_bu_options(user: dict = Depends(get_current_user)):
    return {"items": store.bu_options()}


@router.get("/fiscal/list")
def fiscal_list(user: dict = Depends(get_current_user)):
    return {"items": store.list_rows("fiscal", order="fiscal_year DESC, bu_code")}


@router.post("/fiscal")
def fiscal_create(payload: RowIn, user: dict = Depends(get_current_user)):
    data = dict(payload.data)
    data.setdefault("creator", _user(user))
    data.setdefault("modifier", _user(user))
    row_id = store.insert_row("fiscal", data)
    store.audit("fiscal", "create", _user(user), row_id)
    return {"ok": True, "id": row_id}


@router.put("/fiscal/{row_id}")
def fiscal_update(row_id: int, payload: RowIn, user: dict = Depends(get_current_user)):
    data = dict(payload.data)
    data["modifier"] = _user(user)
    data["modifytime"] = datetime.now()
    store.update_row("fiscal", row_id, data)
    store.audit("fiscal", "update", _user(user), row_id)
    return {"ok": True}


# ---------------------------------------------------------------------------
# 品牌季节设定（品牌 × 财年 × 季节标注 + 起止日期）
# 季节标注值业务自定义（Q1/S1/S2…），取数按 start_date/end_date 区间。
# ---------------------------------------------------------------------------
@router.get("/brand-season/brands")
def brand_season_brands(user: dict = Depends(get_current_user)):
    """品牌主数据（编码 + 名称），供季节设定下拉选择。"""
    items = []
    for r in store.brand_master():
        code = str(r.get("brandid") or "").strip()
        if not code:
            continue
        items.append({"brand_code": code, "brand_name": str(r.get("brandname") or "").strip()})
    return {"items": items}


@router.get("/brand-season/list")
def brand_season_list(fiscalYear: str = "", brandCode: str = "", user: dict = Depends(get_current_user)):
    # 建表脚本未执行时优雅降级（返回空并标记 ready=False，不抛 1146/1054）
    try:
        ready = store.column_exists("brand_season", "id")
    except Exception:  # noqa: BLE001
        ready = False
    if not ready:
        return {"items": [], "ready": False}
    where, params = "1=1", []
    if fiscalYear:
        where += " AND fiscal_year=%s"
        params.append(fiscalYear)
    if brandCode:
        where += " AND brand_code=%s"
        params.append(brandCode)
    return {"items": store.list_rows("brand_season", where, tuple(params), "fiscal_year DESC, brand_code, sort_no, season_code")}


@router.post("/brand-season")
def brand_season_create(payload: RowIn, user: dict = Depends(get_current_user)):
    data = dict(payload.data)
    data.setdefault("creator", _user(user))
    data.setdefault("modifier", _user(user))
    data = {k: v for k, v in data.items() if v is not None}
    row_id = store.insert_row("brand_season", data)
    store.audit("brand_season", "create", _user(user), row_id, new_value=data.get("season_year", ""))
    return {"ok": True, "id": row_id}


@router.put("/brand-season/{row_id}")
def brand_season_update(row_id: int, payload: RowIn, user: dict = Depends(get_current_user)):
    data = dict(payload.data)
    data["modifier"] = _user(user)
    data["modifytime"] = datetime.now()
    store.update_row("brand_season", row_id, data)
    store.audit("brand_season", "update", _user(user), row_id)
    return {"ok": True}


@router.delete("/brand-season/{row_id}")
def brand_season_delete(row_id: int, user: dict = Depends(get_current_user)):
    store.delete_row("brand_season", row_id)
    store.audit("brand_season", "delete", _user(user), row_id)
    return {"ok": True}


@router.get("/owner/users")
def owner_users(keyword: str = "", user: dict = Depends(get_current_user)):
    return {"items": store.account_options(keyword)}


@router.get("/owner/positions")
def owner_positions(usercode: str, user: dict = Depends(get_current_user)):
    rows = store.resolve_positions(usercode)
    return {"items": rows, "postname": engine.parse_position_name(rows)}


@router.get("/owner/list")
def owner_list(fiscalYear: str = "FY2027", buCode: str = "", user: dict = Depends(get_current_user)):
    where, params = "fiscal_year=%s", [fiscalYear]
    if buCode:
        where += " AND bu_code=%s"
        params.append(buCode)
    return {"items": store.list_rows("owner", where, tuple(params), "usercode, categoryid")}


@router.post("/owner/save")
def owner_save(payload: OwnerIn, user: dict = Depends(get_current_user)):
    rows = store.resolve_positions(payload.usercode)
    post = engine.parse_position_name(rows)
    account = rows[0].get("accountname", "") if rows else ""
    saved = 0
    for cat in payload.categories:
        cid = str(cat.get("categoryid") or cat.get("category_id") or "")
        if not cid:
            continue
        store.upsert_row("owner", {
            "fiscal_year": payload.fiscalYear, "bu_code": payload.buCode,
            "usercode": payload.usercode, "accountname": account,
            "postcode": cat.get("postcode", ""), "postname": post,
            "categoryid": cid,
            "category_name": cat.get("note") or cat.get("category_name", ""),
            "category_name_en": cat.get("categoryname") or cat.get("category_name_en", ""),
            "is_primary": cat.get("is_primary", 0), "status": 1,
            "modifier": _user(user),
        }, ["fiscal_year", "bu_code", "usercode", "categoryid"])
        saved += 1
    store.audit("owner", "save", _user(user), new_value=payload.usercode)
    return {"ok": True, "saved": saved}


# ---------------------------------------------------------------------------
# 菜单 5 · 商品企划
# ---------------------------------------------------------------------------
@router.get("/plan/auto-preview")
def plan_auto_preview(fiscalYear: str = "FY2027", buCode: str = "", user: dict = Depends(get_current_user)):
    cats = store.brand_categories(buCode or None)
    return {"items": cats, "count": len(cats)}


@router.post("/plan/auto-generate")
def plan_auto_generate(payload: ActionIn, user: dict = Depends(get_current_user)):
    """
    按既有品牌-品类关系自动初始化商品企划：
    每个品类展开「品类→大类→中类→小类→价格带」五级，价格带用 DEFAULT 占位；
    已存在的行不覆盖（只补空值，不覆盖手工值）。
    """
    cats = store.brand_categories(payload.buCode or None)
    created = 0
    for cat in cats:
        cid = str(cat.get("categoryid") or "").strip()
        if not cid:
            continue
        exists = store.find_one(
            "plan", "fiscal_year=%s AND bu_code=%s AND category_id=%s AND band=%s",
            (payload.fiscalYear, payload.buCode, cid, "DEFAULT"),
        )
        if not exists:
            store.insert_row("plan", {
                "fiscal_year": payload.fiscalYear, "bu_code": payload.buCode,
                "category_id": cid,
                "category_name": cat.get("category_note") or "",
                "category_name_en": cat.get("categoryname") or "",
                "group_name": "默认大类", "group_name_en": "Default Group",
                "subgroup_name": "默认中类", "subgroup_name_en": "Default Subgroup",
                "subsub_name": "默认小类", "subsub_name_en": "Default Subsub",
                "band": "DEFAULT", "avg_price": 0, "sku_qty": 0,
                "source": "auto", "sort_no": cat.get("sort_no") or 0,
                "creator": _user(user),
            })
            created += 1
    store.audit("plan", "auto-generate", _user(user), new_value=f"{payload.fiscalYear}/{payload.buCode}")
    return {"ok": True, "created": created, "total": len(cats)}


@router.get("/plan/list")
def plan_list(fiscalYear: str = "FY2027", buCode: str = "", brand: str = "", season: str = "", user: dict = Depends(get_current_user)):
    where, params = "fiscal_year=%s", [fiscalYear]
    if buCode:
        where += " AND bu_code=%s"
        params.append(buCode)
    # 未执行加列脚本前 brand 列可能不存在，缺列时跳过品牌过滤以免 1054
    if brand and store.column_exists("plan", "brand"):
        where += " AND brand=%s"
        params.append(brand)
    # 按引入季节过滤（列未升级时跳过，避免 1054）
    if season and store.column_exists("plan", "season"):
        where += " AND season=%s"
        params.append(season)
    return {"items": store.list_rows("plan", where, tuple(params), "sort_no, category_id, band")}


@router.post("/plan")
def plan_create(payload: RowIn, user: dict = Depends(get_current_user)):
    data = dict(payload.data)
    data.setdefault("source", "manual")
    data.setdefault("creator", _user(user))
    data.setdefault("modifier", _user(user))
    # 未执行加列脚本前 season 列不存在，剔除以免 1054
    if not store.column_exists("plan", "season"):
        data.pop("season", None)
    if not store.column_exists("plan", "subsub_id"):
        data.pop("subsub_id", None)
    row_id = store.insert_row("plan", data)
    store.audit("plan", "create", _user(user), row_id)
    return {"ok": True, "id": row_id}


@router.put("/plan/{row_id}")
def plan_update(row_id: int, payload: RowIn, user: dict = Depends(get_current_user)):
    data = dict(payload.data)
    data["source"] = "manual"
    data["modifier"] = _user(user)
    data["modifytime"] = datetime.now()
    if not store.column_exists("plan", "season"):
        data.pop("season", None)
    if not store.column_exists("plan", "subsub_id"):
        data.pop("subsub_id", None)
    store.update_row("plan", row_id, data)
    store.audit("plan", "update", _user(user), row_id)
    return {"ok": True}


@router.delete("/plan/{row_id}")
def plan_delete(row_id: int, user: dict = Depends(get_current_user)):
    store.delete_row("plan", row_id)
    store.audit("plan", "delete", _user(user), row_id)
    return {"ok": True}


# ---------------------------------------------------------------------------
# 通用单元格编辑
# ---------------------------------------------------------------------------
@router.post("/cell")
def edit_cell(payload: CellIn, user: dict = Depends(get_current_user)):
    module = payload.field.split(".")[0] if "." in payload.field else ""
    key_map = {
        "shop": "shop", "currency": "currency", "tax": "tax", "fiscal": "fiscal", "owner": "owner",
        "plan": "plan", "country": "country_target", "shopTarget": "shop_target",
        "sales": "sales_split_line", "purchase": "purchase_split_line",
    }
    module_key = key_map.get(module)
    if not module_key:
        raise HTTPException(status_code=400, detail="无效的编辑模块")
    field = payload.field.split(".", 1)[1]
    try:
        row = _set_cell(module_key, payload.id, field, payload.value, _user(user))
    except (ValueError, Exception) as exc:
        _fail(exc)
    return {"ok": True, "row": row}


# ---------------------------------------------------------------------------
# 菜单 6/7 · 销售目标
# ---------------------------------------------------------------------------
def _fill_target_meta(key: str, row: Dict[str, Any]) -> Dict[str, Any]:
    payload = dict(row)
    # 国家税率表同时提供税率与本位币，先取本位币才能查到正确的 AED 汇率
    tax = store.find_one("tax", "country=%s", (payload.get("country"),))
    if tax:
        if not payload.get("tax_rate"):
            payload["tax_rate"] = tax["tax_rate"]
        if not payload.get("src_currency"):
            payload["src_currency"] = tax["currency"]
    if not payload.get("exrate"):
        fx = store.find_one("currency", "srccurrency=%s AND tarcurrency='AED'", (payload.get("src_currency") or "AED",))
        if fx:
            payload["exrate"] = fx["exrate"]
    return payload


def _sales_query_items(fiscalYear: str, brand: str = "") -> List[Dict[str, Any]]:
    """销售目标查询：按 (国家, 品牌) 给出 12 个月未税（原币）与含税（AED 万元）两种口径。

    含税换算只在这里按国家税率表 / 汇率表实时计算，录入页（门店销售目标、销售目标制定）
    一律只维护未税原币，不做币种换算。
    """
    where = "fiscal_year=%s"
    params: List[Any] = [fiscalYear]
    if brand:
        where += " AND brand=%s"
        params.append(brand)
    rows = store.list_rows("country_target", where, tuple(params), "brand, country")
    lookups = master_shop.shop_lookups()
    country_label = lookups.get("country") or {}
    brand_label = lookups.get("brand") or {}
    out: List[Dict[str, Any]] = []
    for row in rows:
        country = row.get("country") or ""
        b = str(row.get("brand") or "")
        tax = store.find_one("tax", "country=%s", (country,))
        cur = (tax or {}).get("currency") or row.get("src_currency") or "AED"
        tax_rate = (tax or {}).get("tax_rate") if tax else None
        if tax_rate is None:
            tax_rate = row.get("tax_rate") or 0
        fx = store.find_one("currency", "srccurrency=%s AND tarcurrency='AED'", (cur,))
        exrate = fx["exrate"] if fx else 1
        untaxed = [engine.num(row.get(f"m{i}")) for i in range(1, 13)]
        taxed = [engine.aed_wan(v, exrate, tax_rate) for v in untaxed]
        out.append({
            "country": country,
            "country_name": country_label.get(country) or country,
            "brand": b,
            "brand_name": brand_label.get(b) or b or "未分类",
            "src_currency": cur,
            "exrate": float(exrate),
            "tax_rate": float(tax_rate),
            "source": row.get("source"),
            "status": row.get("status"),
            "untaxed": untaxed,
            "taxed": taxed,
            "annual_untaxed": engine.r3(sum(untaxed)),
            "annual_taxed": engine.r3(sum(taxed)),
        })
    return out


@router.get("/sales-query/list")
def sales_query_list(fiscalYear: str = "FY2027", brand: str = "", user: dict = Depends(get_current_user)):
    return {"items": _sales_query_items(fiscalYear, brand)}


@router.get("/sales-query/export")
def sales_query_export(fiscalYear: str = "FY2027", brand: str = "", user: dict = Depends(get_current_user)):
    """导出成「国家 × 口径」两行一组、12 个月 + 年度合计的平表。"""
    flat: List[Dict[str, Any]] = []
    for it in _sales_query_items(fiscalYear, brand):
        for kind, key in (("未税（原币）", "untaxed"), ("含税（AED 万元）", "taxed")):
            row: Dict[str, Any] = {"国家编码": it["country"], "国家": it["country_name"],
                                   "品牌": it["brand_name"],
                                   "口径": kind, "币种": it["src_currency"],
                                   "汇率": it["exrate"], "税率%": it["tax_rate"]}
            for i in range(1, 13):
                row[f"{i}月"] = it[key][i - 1]
            row["年度合计"] = it["annual_untaxed"] if key == "untaxed" else it["annual_taxed"]
            flat.append(row)
    return _export_xlsx(flat, "OTB_sales_target_query", "0.000")


@router.get("/sales/step1")
def sales_step1(fiscalYear: str = "FY2027", brand: str = "", user: dict = Depends(get_current_user)):
    where = "fiscal_year=%s"
    params: List[Any] = [fiscalYear]
    if brand:
        where += " AND brand=%s"
        params.append(brand)
    rows = store.list_rows("country_target", where, tuple(params), "brand, country")
    lookups = master_shop.shop_lookups()
    country_label = lookups.get("country") or {}
    brand_label = lookups.get("brand") or {}
    out = []
    for row in rows:
        item = dict(row)
        country = str(row.get("country") or "")
        item["country_name"] = country_label.get(country) or country
        b = str(row.get("brand") or "")
        item["brand"] = b
        item["brand_name"] = brand_label.get(b) or b or "未分类"
        for i in range(1, 13):
            item[f"m{i}_aed"] = engine.aed_wan(row.get(f"m{i}"), row.get("exrate"), row.get("tax_rate"))
        aed = [item[f"m{i}_aed"] for i in range(1, 13)]
        for q in range(4):
            item[f"q{q + 1}_aed"] = engine.r3(sum(aed[3 * q:3 * q + 3]))
        item["annual_aed"] = engine.r3(sum(aed))
        out.append(item)
    return {"items": out, "totalAed": engine.r3(sum(r["annual_aed"] for r in out))}


@router.post("/sales/generate-from-shops")
def sales_from_shops(payload: ActionIn, user: dict = Depends(get_current_user)):
    shops = store.list_rows("shop_target", "fiscal_year=%s AND status='confirmed'", (payload.fiscalYear,))
    # 门店 → 品牌（brandid），国家销售目标按 (国家, 品牌) 汇总
    shop_meta = {str(s.get("shopid")): s for s in store.list_rows("shop")}
    by_key: Dict[tuple, List[float]] = {}
    for row in shops:
        country = row.get("country") or ""
        brand = str((shop_meta.get(str(row.get("shopid")), {}) or {}).get("brand") or "")
        arr = by_key.setdefault((country, brand), [0.0] * 12)
        for i in range(12):
            arr[i] += engine.num(row.get(f"m{i + 1}"))
    created = 0
    for (country, brand), months in by_key.items():
        data: Dict[str, Any] = {"fiscal_year": payload.fiscalYear, "country": country,
                                "brand": brand, "source": "auto", "status": "draft"}
        # 门店金额是各自本币的未税额，国家维度必须带出对应本币/汇率/税率，
        # 否则会把 BHD 当成 AED，含税 AED 少算约 10 倍（与门店目标页对不上）。
        data = _fill_target_meta("country_target", data)
        for i, v in enumerate(months):
            data[f"m{i + 1}"] = engine.r3(v)
        existing = store.find_one("country_target", "fiscal_year=%s AND country=%s AND brand=%s",
                                  (payload.fiscalYear, country, brand))
        if existing:
            store.update_row("country_target", int(existing["id"]), data)
        else:
            store.insert_row("country_target", data)
            created += 1
        # 含税 AED 列与年度合计随生成重算
        row = store.find_one("country_target", "fiscal_year=%s AND country=%s AND brand=%s",
                             (payload.fiscalYear, country, brand))
        if row:
            _recalc_country_target(int(row["id"]))
    store.audit("country_target", "generate-from-shops", _user(user), new_value=len(by_key))
    return {"ok": True, "countries": len({c for c, _ in by_key}), "rows": len(by_key), "created": created}


@router.post("/sales/import")
async def sales_import(file: UploadFile = File(...), fiscalYear: str = "FY2027", user: dict = Depends(get_current_user)):
    content = await file.read()
    try:
        rows = _read_import_rows(content)
    except Exception as exc:
        _fail(exc)
    saved = 0
    for row in rows:
        country = str(row.get("country") or "").strip()
        if not country:
            continue
        brand = str(row.get("brand") or "").strip()
        if not brand:
            # 导入文件未带品牌时，按该国家门店所属品牌回退（当前数据均为 MUMUSO）
            bs = store.list_rows("shop", "country=%s AND brand<>''", (country,), "brand", 1)
            brand = str(bs[0]["brand"]) if bs else ""
        data: Dict[str, Any] = {"fiscal_year": fiscalYear, "country": country, "brand": brand,
                                "source": "manual", "status": "draft", "modifier": _user(user)}
        data = _fill_target_meta("country_target", data)
        for i in range(1, 13):
            data[f"m{i}"] = engine.r3(row.get(f"m{i}") or 0)
        existing = store.find_one("country_target", "fiscal_year=%s AND country=%s AND brand=%s",
                                  (fiscalYear, country, brand))
        if existing:
            row_id = int(existing["id"])
            store.update_row("country_target", row_id, data)
        else:
            store.insert_row("country_target", data)
            fresh = store.find_one("country_target", "fiscal_year=%s AND country=%s AND brand=%s",
                                   (fiscalYear, country, brand))
            row_id = int(fresh["id"]) if fresh else 0
        if row_id:
            _recalc_country_target(row_id)   # 含税 AED 列随导入重算
        saved += 1
    store.audit("country_target", "import", _user(user), new_value=saved)
    return {"ok": True, "imported": saved}


@router.post("/sales/confirm")
def sales_confirm(payload: ActionIn, user: dict = Depends(get_current_user)):
    rows = store.list_rows("country_target", "fiscal_year=%s", (payload.fiscalYear,))
    if not rows:
        raise HTTPException(status_code=400, detail="没有可确认的国家销售目标")
    for row in rows:
        store.update_row("country_target", int(row["id"]), {"status": "confirmed", "modifier": _user(user)})
    store.audit("country_target", "confirm", _user(user), new_value=len(rows))
    return {"ok": True, "confirmed": len(rows)}


@router.post("/sales/generate-total")
def sales_generate_total(payload: ActionIn, user: dict = Depends(get_current_user)):
    rows = store.list_rows("country_target", "fiscal_year=%s AND status='confirmed'", (payload.fiscalYear,))
    # 同一国家可能有多个品牌，汇总生成「国家维度」总额时需先按国家聚合各品牌的 AED 金额，
    # 否则会对同一国家重复生成/互相覆盖（uk_otb_total_target 仅 (fiscal_year, country)）。
    by_country: Dict[str, List[float]] = {}
    first_id: Dict[str, int] = {}
    for row in rows:
        country = row.get("country") or ""
        aed = [engine.aed_wan(row.get(f"m{i}"), row.get("exrate"), row.get("tax_rate")) for i in range(1, 13)]
        arr = by_country.setdefault(country, [0.0] * 12)
        for i, v in enumerate(aed):
            arr[i] += v
        first_id.setdefault(country, int(row["id"]))
    created = 0
    for country, aed in by_country.items():
        data: Dict[str, Any] = {"fiscal_year": payload.fiscalYear, "country": country,
                                "source_country_confirm_id": first_id.get(country), "status": "draft",
                                "creator": _user(user)}
        for i, v in enumerate(aed):
            data[f"m{i + 1}"] = engine.r3(v)
        for q in range(4):
            data[f"q{q + 1}"] = engine.r3(sum(aed[3 * q:3 * q + 3]))
        data["annual"] = engine.r3(sum(aed))
        existing = store.find_one("total_target", "fiscal_year=%s AND country=%s", (payload.fiscalYear, country))
        if existing:
            store.update_row("total_target", int(existing["id"]), data)
        else:
            store.insert_row("total_target", data)
            created += 1
    store.audit("total_target", "generate", _user(user), new_value=len(by_country))
    return {"ok": True, "generated": len(by_country), "created": created}


@router.get("/sales/export")
def sales_export(fiscalYear: str = "FY2027", brand: str = "", user: dict = Depends(get_current_user)):
    where = "fiscal_year=%s"
    params: List[Any] = [fiscalYear]
    if brand:
        where += " AND brand=%s"
        params.append(brand)
    rows = store.list_rows("country_target", where, tuple(params))
    brand_label = master_shop.shop_lookups().get("brand") or {}
    out: List[Dict[str, Any]] = []
    for r in rows:
        d = _untaxed_only(r)
        d["brand_name"] = brand_label.get(str(r.get("brand") or "")) or (r.get("brand") or "")
        out.append(d)
    return _export_xlsx(out, "OTB_country_sales_target", "0.000")


def _untaxed_only(row: Dict[str, Any]) -> Dict[str, Any]:
    """国家/门店目标导出只保留未税口径，剔除含税 AED 与汇率/税率列。"""
    out = {k: v for k, v in row.items()
           if not k.endswith("_aed") and k not in ("exrate", "tax_rate", "annual_aed")}
    out["annual_untaxed"] = engine.r3(sum(engine.num(row.get(f"m{i}")) for i in range(1, 13)))
    return out


def _shop_target_enrich(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """只读补齐门店销售目标的展示字段，不写数据库。

    历史导入数据大量缺国家或币种，页面需要按机构资料口径展示：
      - 门店名称    ← OTB_shop.shopname / shoplname
      - 国家/区域   ← OTB_shop.country / city + 主数据字典（国家名、城市名）
      - 币种        ← 目标行原值优先，缺失时取 OTB_country_tax.currency
    """
    if not rows:
        return rows
    shops = {str(r["shopid"]): r for r in store.list_rows("shop", "1=1", (), "shopid")}
    taxes = {str(r.get("country") or ""): r for r in store.list_rows("tax")}
    lookups = master_shop.shop_lookups()
    country_label = lookups.get("country") or {}
    city_label = lookups.get("fax") or {}
    brand_label = lookups.get("brand") or {}
    out: List[Dict[str, Any]] = []
    for row in rows:
        item = dict(row)
        shop = shops.get(str(row.get("shopid") or ""), {}) or {}
        country = str(row.get("country") or shop.get("country") or "").strip()
        city = str(shop.get("city") or "").strip()
        cur = str(row.get("src_currency") or "").strip()
        if not cur:
            cur = str((taxes.get(country) or {}).get("currency") or "").strip()
        item["country"] = country
        item["country_name"] = country_label.get(country) or country or "未分类"
        item["region_code"] = city
        item["region_name"] = city_label.get(city) or city or "未分类"
        item["shopname"] = shop.get("shopname") or ""
        item["shoplname"] = shop.get("shoplname") or ""
        brand = str(shop.get("brand") or "").strip()
        item["brand"] = brand
        item["brand_name"] = brand_label.get(brand) or brand
        item["src_currency"] = cur
        out.append(item)
    return out


@router.get("/shop-target/list")
def shop_target_list(fiscalYear: str = "FY2027", user: dict = Depends(get_current_user)):
    rows = store.list_rows("shop_target", "fiscal_year=%s", (fiscalYear,), "shopid")
    return {"items": _shop_target_enrich(rows)}


@router.post("/shop-target/import")
async def shop_target_import(file: UploadFile = File(...), fiscalYear: str = "FY2027", user: dict = Depends(get_current_user)):
    content = await file.read()
    try:
        rows = _read_import_rows(content)
    except Exception as exc:
        _fail(exc)
    saved = 0
    for row in rows:
        shopid = str(row.get("shopid") or "").strip()
        if not shopid:
            continue
        shop = store.find_one("shop", "shopid=%s", (shopid,))
        # 门店销售目标只维护未税原币：国家/币种取自门店档案，不做汇率/税率换算
        data: Dict[str, Any] = {"fiscal_year": fiscalYear, "shopid": shopid,
                                "country": shop["country"] if shop else (row.get("country") or ""),
                                "status": "draft", "modifier": _user(user)}
        # 导入文件若自带币种则沿用；否则按国家从国家税率表带出对应币种（UAE→AED / BAHRAIN→BHD …）
        cur = str(row.get("src_currency") or "").strip()
        if not cur:
            tax = store.find_one("tax", "country=%s", (data.get("country") or "",))
            cur = str((tax or {}).get("currency") or "").strip()
        if cur:
            data["src_currency"] = cur
        for i in range(1, 13):
            data[f"m{i}"] = engine.r3(row.get(f"m{i}") or 0)
        existing = store.find_one("shop_target", "fiscal_year=%s AND shopid=%s", (fiscalYear, shopid))
        if existing:
            store.update_row("shop_target", int(existing["id"]), data)
        else:
            store.insert_row("shop_target", data)
        saved += 1
    store.audit("shop_target", "import", _user(user), new_value=saved)
    return {"ok": True, "imported": saved}


@router.post("/shop-target/confirm")
def shop_target_confirm(payload: ActionIn, user: dict = Depends(get_current_user)):
    where = "fiscal_year=%s" + (" AND id=%s" if payload.id else "")
    params = (payload.fiscalYear, payload.id) if payload.id else (payload.fiscalYear,)
    rows = store.list_rows("shop_target", where, params)
    for row in rows:
        store.update_row("shop_target", int(row["id"]),
                         {"status": "confirmed", "confirm_user": _user(user), "confirm_time": __import__("datetime").datetime.now()})
    store.audit("shop_target", "confirm", _user(user), new_value=len(rows))
    return {"ok": True, "confirmed": len(rows)}


@router.get("/shop-target/export")
def shop_target_export(fiscalYear: str = "FY2027", user: dict = Depends(get_current_user)):
    rows = _shop_target_enrich(store.list_rows("shop_target", "fiscal_year=%s", (fiscalYear,)))
    return _export_xlsx([_untaxed_only(r) for r in rows], "OTB_shop_sales_target", "0.000")


def _shop_sales_query_items(fiscalYear: str) -> List[Dict[str, Any]]:
    """门店销售查询：逐门店给出 12 个月 未税（原币）与 含税（AED 万元）两种口径。

    含税 = 原币未税 × 汇率(原币→AED) × (1 + 国家税率%) ÷ 10000（AED 万元），
    与「销售目标查询」同口径（engine.aed_wan）；门店销售目标录入页只维护未税原币。
    """
    rows = _shop_target_enrich(store.list_rows("shop_target", "fiscal_year=%s", (fiscalYear,), "shopid"))
    taxes = {str(r.get("country") or ""): r for r in store.list_rows("tax")}
    fx_cache: Dict[str, Any] = {}
    out: List[Dict[str, Any]] = []
    for row in rows:
        country = str(row.get("country") or "")
        cur = str(row.get("src_currency") or "").strip() or "AED"
        tax = taxes.get(country) or {}
        tax_rate = tax.get("tax_rate")
        if tax_rate is None:
            tax_rate = row.get("tax_rate") or 0
        if cur not in fx_cache:
            fx_cache[cur] = store.find_one("currency", "srccurrency=%s AND tarcurrency='AED'", (cur,))
        fx = fx_cache.get(cur)
        exrate = (fx or {}).get("exrate") or 1
        untaxed = [engine.num(row.get(f"m{i}")) for i in range(1, 13)]
        taxed = [engine.aed_wan(row.get(f"m{i}"), exrate, tax_rate) for i in range(1, 13)]
        item = dict(row)
        item["exrate"] = float(exrate)
        item["tax_rate"] = float(tax_rate)
        item["untaxed"] = untaxed
        item["taxed"] = taxed
        item["annual_untaxed"] = engine.r3(sum(untaxed))
        item["annual_taxed"] = engine.r3(sum(taxed))
        out.append(item)
    return out


@router.get("/shop-target/query/list")
def shop_target_query_list(fiscalYear: str = "FY2027", user: dict = Depends(get_current_user)):
    return {"items": _shop_sales_query_items(fiscalYear)}


@router.get("/shop-target/query/export")
def shop_target_query_export(fiscalYear: str = "FY2027", user: dict = Depends(get_current_user)):
    """门店 × 口径 两行一组（未税原币 / 含税 AED 万元）导出。"""
    flat: List[Dict[str, Any]] = []
    for it in _shop_sales_query_items(fiscalYear):
        for kind, key in (("未税（原币）", "untaxed"), ("含税（AED 万元）", "taxed")):
            row: Dict[str, Any] = {
                "门店编码": it.get("shopid"), "门店名称": it.get("shopname") or it.get("shoplname"),
                "国家": it.get("country_name"), "区域": it.get("region_name"),
                "品牌": it.get("brand_name"), "口径": kind,
                "币种": ("AED" if key == "taxed" else it.get("src_currency")),
                "汇率": it.get("exrate"), "税率%": it.get("tax_rate"),
            }
            for i in range(1, 13):
                row[f"{i}月"] = it[key][i - 1]
            row["年度合计"] = it["annual_untaxed"] if key == "untaxed" else it["annual_taxed"]
            flat.append(row)
    return _export_xlsx(flat, "OTB_shop_sales_query", "0.000")


# ---------------------------------------------------------------------------
# 菜单 8 · 销售分解
# ---------------------------------------------------------------------------
@router.get("/sales-split/lines")
def sales_split_lines(fiscalYear: str = "FY2027", buCode: str = "", user: dict = Depends(get_current_user)):
    ready = _qstatus_ready()
    master = store.find_one("sales_split", "fiscal_year=%s AND bu_code=%s", (fiscalYear, buCode))
    if not master:
        return {"items": [], "status": "none", "shareSum": [0, 0, 0, 0],
                "qStatus": ["draft", "draft", "draft", "draft"], "quarterTotals": [0, 0, 0, 0],
                "quarterConfirm": ready}
    lines = store.list_rows("sales_split_line", "split_id=%s", (master["id"],), "sort_no, category_id")
    # 品类顺序对齐「品牌-品类关系」，并补全英文名
    lines = _apply_relationship_order(lines, buCode)
    share_sum = [engine.r2(sum(engine.num(r.get(f"q{q}_share")) for r in lines)) for q in range(1, 5)]
    q_status = [str(master.get(f"q{q}_status") or "draft") for q in range(1, 5)]
    # KPI 胶囊：各季销售总值 = 该季各品类销售总值之和（派生自占比）
    quarter_totals = [engine.r3(sum(engine.num(r.get(f"q{q}")) for r in lines)) for q in range(1, 5)]
    return {"items": lines, "status": master["status"], "shareSum": share_sum,
            "qStatus": q_status, "quarterTotals": quarter_totals, "quarterConfirm": ready}


@router.post("/sales-split/init")
def sales_split_init(payload: ActionIn, user: dict = Depends(get_current_user)):
    cats = store.brand_categories(payload.buCode or None)
    targets = store.list_rows("total_target", "fiscal_year=%s", (payload.fiscalYear,))
    total_by_country = {str(r["country"]): [engine.num(r.get(f"q{q}")) for q in range(1, 5)] for r in targets}
    weights = engine.monthly_weights_from_targets(targets)
    default_shares = [1.0] * len(cats)  # 默认各品类均分，归一化后每季合计 100%
    lines = engine.init_sales_split_lines(cats, total_by_country, weights, default_shares)
    master = store.find_one("sales_split", "fiscal_year=%s AND bu_code=%s", (payload.fiscalYear, payload.buCode))
    if master:
        split_id = int(master["id"])
        reset: Dict[str, Any] = {"status": "draft", "modifier": _user(user)}
        if _qstatus_ready():
            reset.update({"q1_status": "draft", "q2_status": "draft",
                          "q3_status": "draft", "q4_status": "draft"})
        store.update_row("sales_split", split_id, reset)
        store.clear_split_lines("sales_split_line", split_id)
    else:
        split_id = store.insert_row("sales_split", {
            "fiscal_year": payload.fiscalYear, "bu_code": payload.buCode,
            "status": "draft", "creator": _user(user),
        })
    for line in lines:
        line = {k: v for k, v in line.items() if k in _SALES_LINE_FIELDS}
        line["split_id"] = split_id
        store.insert_row("sales_split_line", line)
    store.audit("sales_split", "init", _user(user), split_id, new_value=len(lines))
    return {"ok": True, "splitId": split_id, "lines": len(lines)}


@router.post("/sales-split/confirm")
def sales_split_confirm(payload: ActionIn, user: dict = Depends(get_current_user)):
    master = store.find_one("sales_split", "fiscal_year=%s AND bu_code=%s", (payload.fiscalYear, payload.buCode))
    if not master:
        raise HTTPException(status_code=400, detail="请先生成销售分解")
    lines = store.list_rows("sales_split_line", "split_id=%s", (master["id"],))
    for q in range(1, 5):
        total = engine.r2(sum(engine.num(r.get(f"q{q}_share")) for r in lines))
        if abs(total - 100) > 0.1:
            raise HTTPException(status_code=400, detail=f"Q{q} 品类销售占比合计 {total}%，应为 100%")
    confirm_data: Dict[str, Any] = {"status": "confirmed", "modifier": _user(user)}
    if _qstatus_ready():
        confirm_data.update({"q1_status": "confirmed", "q2_status": "confirmed",
                             "q3_status": "confirmed", "q4_status": "confirmed"})
    store.update_row("sales_split", int(master["id"]), confirm_data)
    store.audit("sales_split", "confirm", _user(user), int(master["id"]))
    return {"ok": True}


@router.post("/sales-split/confirm-quarter")
def sales_split_confirm_quarter(payload: ActionIn, user: dict = Depends(get_current_user)):
    """按季确认：校验该季品类占比合计 100% 后置 confirmed，采购分解该季度随即可编辑。"""
    q = int(payload.extra.get("q") or 0)
    if q not in (1, 2, 3, 4):
        raise HTTPException(status_code=400, detail="季度参数错误")
    if not _qstatus_ready():
        raise HTTPException(status_code=400, detail="季度确认功能未启用：请先执行 backend/sql/otb_planning_quarter_confirm.sql 升级列")
    master = store.find_one("sales_split", "fiscal_year=%s AND bu_code=%s", (payload.fiscalYear, payload.buCode))
    if not master:
        raise HTTPException(status_code=400, detail="请先生成销售分解")
    lines = store.list_rows("sales_split_line", "split_id=%s", (master["id"],))
    total = engine.r2(sum(engine.num(r.get(f"q{q}_share")) for r in lines))
    if abs(total - 100) > 0.1:
        raise HTTPException(status_code=400, detail=f"Q{q} 品类销售占比合计 {total}%，应为 100% 才能确认")
    store.update_row("sales_split", int(master["id"]), {f"q{q}_status": "confirmed", "modifier": _user(user)})
    # 四季均已确认则同步整年状态为 confirmed（便于整年口径的下游兼容）
    refreshed = store.find_one("sales_split", "id=%s", (int(master["id"]),)) or {}
    if all((refreshed.get(f"q{i}_status") or "draft") == "confirmed" for i in range(1, 5)):
        store.update_row("sales_split", int(master["id"]), {"status": "confirmed"})
    store.audit("sales_split", "confirm-quarter", _user(user), int(master["id"]), new_value=f"Q{q}")
    return {"ok": True, "q": q}


@router.post("/sales-split/unconfirm-quarter")
def sales_split_unconfirm_quarter(payload: ActionIn, user: dict = Depends(get_current_user)):
    """取消某季确认：置回 draft，同时整年状态回退为草稿，允许再次修改该季占比。"""
    q = int(payload.extra.get("q") or 0)
    if q not in (1, 2, 3, 4):
        raise HTTPException(status_code=400, detail="季度参数错误")
    if not _qstatus_ready():
        raise HTTPException(status_code=400, detail="季度确认功能未启用：请先执行 backend/sql/otb_planning_quarter_confirm.sql 升级列")
    master = store.find_one("sales_split", "fiscal_year=%s AND bu_code=%s", (payload.fiscalYear, payload.buCode))
    if not master:
        raise HTTPException(status_code=400, detail="销售分解不存在")
    store.update_row("sales_split", int(master["id"]),
                     {f"q{q}_status": "draft", "status": "draft", "modifier": _user(user)})
    store.audit("sales_split", "unconfirm-quarter", _user(user), int(master["id"]), new_value=f"Q{q}")
    return {"ok": True, "q": q}


@router.get("/sales-split/export")
def sales_split_export(fiscalYear: str = "FY2027", buCode: str = "", user: dict = Depends(get_current_user)):
    master = store.find_one("sales_split", "fiscal_year=%s AND bu_code=%s", (fiscalYear, buCode))
    rows = store.list_rows("sales_split_line", "split_id=%s", (master["id"],)) if master else []
    return _export_xlsx(rows, "OTB_sales_split")


# ---------------------------------------------------------------------------
# 菜单 8 · 销售分解（季节模型：任意 N 季，按日期区间实际月拆；旧 q1~q4 列双写保留兼容）
# ---------------------------------------------------------------------------
_SEASON_DEFAULT = [("Q1", [1, 2, 3]), ("Q2", [4, 5, 6]), ("Q3", [7, 8, 9]), ("Q4", [10, 11, 12])]


def _season_split_ready() -> bool:
    try:
        return store.column_exists("sales_split_season", "id") and store.column_exists("sales_split_line_season", "id")
    except Exception:  # noqa: BLE001
        return False


def _bu_seasons(fiscal_year: str, bu_code: str) -> List[Dict[str, Any]]:
    """某 BU 的季节列表：取该 BU 关联品牌的「品牌季节设定」，按覆盖首月/起始日排序，去重。
    无任何设定时回退默认 Q1–Q4。"""
    names = set(store.bu_brand_names(bu_code)) if bu_code else set()
    seasons: List[Dict[str, Any]] = []
    seen: set = set()
    rows: List[Dict[str, Any]] = []
    try:
        if store.column_exists("brand_season", "id"):
            rows = store.list_rows("brand_season", "fiscal_year=%s", (fiscal_year,), "sort_no, season_code")
    except Exception:  # noqa: BLE001
        rows = []
    for r in rows:
        nm = str(r.get("brand_name") or "").strip()
        if names and nm not in names:
            continue
        code = str(r.get("season_code") or "").strip()
        if not code or code in seen:
            continue
        seen.add(code)
        seasons.append({
            "season_code": code,
            "season_year": str(r.get("season_year") or "").strip(),
            "start_date": (str(r.get("start_date"))[:10] if r.get("start_date") else None),
            "end_date": (str(r.get("end_date"))[:10] if r.get("end_date") else None),
            "months": engine.season_months(r.get("start_date"), r.get("end_date")),
        })
    seasons.sort(key=lambda x: (x["months"][0] if x["months"] else 99, x["start_date"] or ""))
    for i, s in enumerate(seasons):
        s["seq"] = i
    if not seasons:
        for i, (code, ms) in enumerate(_SEASON_DEFAULT):
            seasons.append({"season_code": code, "season_year": "", "start_date": None,
                            "end_date": None, "months": ms, "seq": i})
    return seasons


def _monthly_totals(fiscal_year: str) -> List[float]:
    targets = store.list_rows("total_target", "fiscal_year=%s", (fiscal_year,))
    monthly = [0.0] * 12
    for r in targets:
        for i in range(1, 13):
            monthly[i - 1] += engine.num(r.get(f"m{i}_aed") or r.get(f"m{i}") or 0)
    return monthly


def _season_month_totals(monthly: List[float], months: List[int]) -> float:
    return sum(engine.num(monthly[m - 1]) for m in months if 1 <= m <= 12)


@router.get("/sales-split/season/lines")
def sales_split_season_lines(fiscalYear: str = "FY2027", buCode: str = "", user: dict = Depends(get_current_user)):
    if not _season_split_ready():
        return {"ready": False, "seasons": [], "items": [], "shareSum": {}, "seasonTotals": {}, "allConfirmed": False}
    seasons = _bu_seasons(fiscalYear, buCode)
    master = store.find_one("sales_split", "fiscal_year=%s AND bu_code=%s", (fiscalYear, buCode))
    if not master:
        return {"ready": True, "seasons": [{**s, "status": "draft"} for s in seasons], "items": [],
                "shareSum": {s["season_code"]: 0 for s in seasons},
                "seasonTotals": {s["season_code"]: 0 for s in seasons}, "allConfirmed": False}
    split_id = int(master["id"])
    srows = {r["season_code"]: r for r in store.list_rows("sales_split_season", "split_id=%s", (split_id,))}
    out_seasons = [{**s, "status": (srows.get(s["season_code"]) or {}).get("status", "draft")} for s in seasons]
    lines = store.list_rows("sales_split_line", "split_id=%s", (split_id,), "sort_no, category_id")
    lines = _apply_relationship_order(lines, buCode)
    lns = store.list_rows("sales_split_line_season", "split_id=%s", (split_id,))
    by_line: Dict[int, Dict[str, Any]] = {}
    for x in lns:
        by_line.setdefault(int(x["line_id"]), {})[x["season_code"]] = x
    share_sum = {s["season_code"]: 0.0 for s in seasons}
    season_totals = {s["season_code"]: 0.0 for s in seasons}
    items: List[Dict[str, Any]] = []
    for ln in lines:
        lid = int(ln["id"])
        seas: Dict[str, Any] = {}
        for s in seasons:
            code = s["season_code"]
            d = by_line.get(lid, {}).get(code) or {}
            try:
                months = json.loads(d["months_json"]) if d.get("months_json") else []
            except Exception:  # noqa: BLE001
                months = []
            share = engine.num(d.get("share"))
            amount = engine.num(d.get("amount"))
            seas[code] = {"share": share, "amount": amount, "months": months}
            share_sum[code] = engine.r2(share_sum[code] + share)
            season_totals[code] = engine.r3(season_totals[code] + amount)
        items.append({**ln, "seasons": seas})
    all_confirm = bool(out_seasons) and all(s["status"] == "confirmed" for s in out_seasons)
    return {"ready": True, "seasons": out_seasons, "items": items,
            "shareSum": share_sum, "seasonTotals": season_totals, "allConfirmed": all_confirm}


@router.post("/sales-split/season/init")
def sales_split_season_init(payload: ActionIn, user: dict = Depends(get_current_user)):
    if not _season_split_ready():
        raise HTTPException(status_code=400, detail="季节分解表未创建：请先执行 deploy/sql/bidb_otb_season_split.sql")
    if not payload.buCode:
        raise HTTPException(status_code=400, detail="请选择 BU")
    seasons = _bu_seasons(payload.fiscalYear, payload.buCode)
    monthly = _monthly_totals(payload.fiscalYear)
    cats = store.brand_categories(payload.buCode or None)
    rows = engine.init_sales_split_season_lines(cats, monthly, seasons, [1.0] * len(cats))
    master = store.find_one("sales_split", "fiscal_year=%s AND bu_code=%s", (payload.fiscalYear, payload.buCode))
    if master:
        split_id = int(master["id"])
        store.update_row("sales_split", split_id, {"modifier": _user(user)})
    else:
        split_id = store.insert_row("sales_split", {"fiscal_year": payload.fiscalYear, "bu_code": payload.buCode,
                                                    "status": "draft", "creator": _user(user)})

    # 增量保护：已确认的季整季冻结（不删、不改其明细），只重建「未确认/草稿/新增」季。
    existing_seasons = {r["season_code"]: r for r in store.list_rows("sales_split_season", "split_id=%s", (split_id,))}
    confirmed = {code for code, r in existing_seasons.items() if str(r.get("status")) == "confirmed"}
    for s in seasons:
        code = s["season_code"]
        if code in confirmed:
            continue
        meta = {
            "season_year": s.get("season_year") or "", "seq": s.get("seq", 0),
            "start_date": s.get("start_date"), "end_date": s.get("end_date"),
            "months": ",".join(str(m) for m in s.get("months") or []), "modifier": _user(user),
        }
        ex = existing_seasons.get(code)
        if ex:
            store.update_row("sales_split_season", int(ex["id"]), meta)
        else:
            store.insert_row("sales_split_season", {"split_id": split_id, "season_code": code,
                "status": "draft", "creator": _user(user), **meta})

    existing_lines = {str(l.get("category_id")): l for l in store.list_rows("sales_split_line", "split_id=%s", (split_id,))}

    def _sales_legacy(line_id: int) -> Dict[str, Any]:
        lns = store.list_rows("sales_split_line_season", "split_id=%s AND line_id=%s", (split_id, line_id))
        by = {x["season_code"]: x for x in lns}
        upd: Dict[str, Any] = {}
        annual = 0.0
        for i, s in enumerate(seasons[:4]):
            d = by.get(s["season_code"]) or {}
            upd[f"q{i + 1}_share"] = engine.r2(engine.num(d.get("share")))
            upd[f"q{i + 1}"] = engine.r1(engine.num(d.get("amount")))
            try:
                mv = json.loads(d["months_json"]) if d.get("months_json") else []
            except Exception:  # noqa: BLE001
                mv = []
            for j in range(3):
                upd[f"q{i + 1}m{j + 1}"] = engine.num(mv[j]) if j < len(mv) else 0
        for s in seasons:
            d = by.get(s["season_code"]) or {}
            annual += engine.num(d.get("amount"))
        upd["annual_target"] = engine.r1(annual)
        return upd

    for row in rows:
        cid = str(row.get("category_id") or "")
        sv_map = row.get("seasons") or {}
        ex = existing_lines.get(cid)
        if ex:
            lid = int(ex["id"])
            store.update_row("sales_split_line", lid, {k: row[k] for k in
                             ("category_name", "category_name_en", "sort_no") if k in row})
        else:
            line_ins = {k: row[k] for k in ("category_id", "category_name", "category_name_en", "sort_no") if k in row}
            line_ins["split_id"] = split_id
            lid = store.insert_row("sales_split_line", line_ins)
        for s in seasons:
            code = s["season_code"]
            if code in confirmed:
                continue
            sv = sv_map.get(code) or {}
            data = {"share": sv.get("share", 0), "amount": sv.get("amount", 0),
                    "months_json": json.dumps(sv.get("months") or [])}
            ex_ln = store.find_one("sales_split_line_season",
                                   "split_id=%s AND line_id=%s AND season_code=%s", (split_id, lid, code))
            if ex_ln:
                store.update_row("sales_split_line_season", int(ex_ln["id"]), data)
            else:
                store.insert_row("sales_split_line_season",
                                 {"split_id": split_id, "line_id": lid, "season_code": code, **data})
        store.update_row("sales_split_line", lid, _sales_legacy(lid))

    # 主表状态：全部季节均已确认才置 confirmed，否则 draft（不再无条件重置）
    refreshed = {r["season_code"]: str(r.get("status")) for r in store.list_rows("sales_split_season", "split_id=%s", (split_id,))}
    all_codes = [s["season_code"] for s in seasons]
    master_status = "confirmed" if (all_codes and all(refreshed.get(c) == "confirmed" for c in all_codes)) else "draft"
    store.update_row("sales_split", split_id, {"status": master_status})
    store.audit("sales_split", "season-init", _user(user), split_id,
                new_value=f"{len(rows)}x{len(seasons)} protected={sorted(confirmed)}")
    return {"ok": True, "splitId": split_id, "lines": len(rows), "seasons": len(seasons),
            "protected": sorted(confirmed)}


@router.post("/sales-split/season/cell")
def sales_split_season_cell(payload: ActionIn, user: dict = Depends(get_current_user)):
    """编辑某品类某季的销售占比，重算金额与月值（含旧列双写）。"""
    line_id = int(payload.extra.get("lineId") or 0)
    code = str(payload.extra.get("seasonCode") or "")
    share = engine.num(payload.extra.get("share"))
    if not line_id or not code:
        raise HTTPException(status_code=400, detail="参数错误")
    master = store.find_one("sales_split", "fiscal_year=%s AND bu_code=%s", (payload.fiscalYear, payload.buCode))
    if not master:
        raise HTTPException(status_code=400, detail="请先生成销售分解")
    split_id = int(master["id"])
    seasons = _bu_seasons(payload.fiscalYear, payload.buCode)
    season = next((s for s in seasons if s["season_code"] == code), None)
    if not season:
        raise HTTPException(status_code=400, detail=f"{code} 季节未配置")
    sm = store.find_one("sales_split_season", "split_id=%s AND season_code=%s", (split_id, code))
    if sm and str(sm.get("status")) == "confirmed":
        raise HTTPException(status_code=400, detail=f"{code} 已确认，不可修改占比")
    if not sm:
        # 历史数据在季节表建表前生成、尚未初始化季节明细：首次编辑时自动补建该季主记录（草稿）
        store.insert_row("sales_split_season", {
            "split_id": split_id, "season_code": code, "season_year": season.get("season_year") or "",
            "seq": season.get("seq", 0), "start_date": season.get("start_date"), "end_date": season.get("end_date"),
            "months": ",".join(str(m) for m in season.get("months") or []), "status": "draft", "creator": _user(user),
        })
        # 旧 q{i}_status 可能仍残留 confirmed，但季节明细实际不存在；编辑即视为重开该季，同步回 draft 保持口径一致
        _idx0 = next((i for i, s in enumerate(seasons) if s["season_code"] == code), -1)
        if 0 <= _idx0 < 4 and _qstatus_ready():
            store.update_row("sales_split", split_id,
                             {f"q{_idx0 + 1}_status": "draft", "status": "draft", "modifier": _user(user)})
    monthly = _monthly_totals(payload.fiscalYear)
    season_total = _season_month_totals(monthly, season["months"])
    amount = engine.r1(season_total * share / 100.0)
    mvals = engine.spread_n(amount, [engine.num(monthly[m - 1]) for m in season["months"]])
    ex = store.find_one("sales_split_line_season", "line_id=%s AND season_code=%s", (line_id, code))
    if ex:
        store.update_row("sales_split_line_season", int(ex["id"]),
                         {"share": engine.r2(share), "amount": amount, "months_json": json.dumps(mvals)})
    else:
        store.insert_row("sales_split_line_season", {"split_id": split_id, "line_id": line_id, "season_code": code,
                                                     "share": engine.r2(share), "amount": amount,
                                                     "months_json": json.dumps(mvals)})
    # 旧列双写：season 在该 BU 季节序列中的位置 i -> q(i+1)
    idx = next((i for i, s in enumerate(seasons) if s["season_code"] == code), -1)
    if 0 <= idx < 4:
        upd: Dict[str, Any] = {f"q{idx + 1}_share": engine.r2(share), f"q{idx + 1}": amount}
        for j in range(3):
            upd[f"q{idx + 1}m{j + 1}"] = mvals[j] if j < len(mvals) else 0
        store.update_row("sales_split_line", line_id, upd)
    store.audit("sales_split", "season-cell", _user(user), split_id, cell_key=f"{line_id}:{code}", new_value=share)
    return {"ok": True, "amount": amount, "months": mvals}


@router.post("/sales-split/season/confirm")
def sales_split_season_confirm(payload: ActionIn, user: dict = Depends(get_current_user)):
    code = str(payload.extra.get("seasonCode") or "")
    if not code:
        raise HTTPException(status_code=400, detail="季节参数错误")
    if not _season_split_ready():
        raise HTTPException(status_code=400, detail="季节分解表未创建：请先执行 deploy/sql/bidb_otb_season_split.sql")
    master = store.find_one("sales_split", "fiscal_year=%s AND bu_code=%s", (payload.fiscalYear, payload.buCode))
    if not master:
        raise HTTPException(status_code=400, detail="请先生成销售分解")
    split_id = int(master["id"])
    lns = store.list_rows("sales_split_line_season", "split_id=%s AND season_code=%s", (split_id, code))
    total = engine.r2(sum(engine.num(x.get("share")) for x in lns))
    if abs(total - 100) > 0.1:
        raise HTTPException(status_code=400, detail=f"{code} 品类销售占比合计 {total}%，应为 100% 才能确认")
    sm = store.find_one("sales_split_season", "split_id=%s AND season_code=%s", (split_id, code))
    if sm:
        store.update_row("sales_split_season", int(sm["id"]), {"status": "confirmed", "modifier": _user(user)})
    # 旧列状态双写
    seasons = _bu_seasons(payload.fiscalYear, payload.buCode)
    idx = next((i for i, s in enumerate(seasons) if s["season_code"] == code), -1)
    if 0 <= idx < 4 and _qstatus_ready():
        store.update_row("sales_split", split_id, {f"q{idx + 1}_status": "confirmed", "modifier": _user(user)})
    # 整年状态仅在「BU 全部季节均已确认」时置 confirmed（避免历史空季节表下只确认 Q1 就误判全年已确认）
    refreshed = {r["season_code"]: str(r.get("status")) for r in store.list_rows("sales_split_season", "split_id=%s", (split_id,))}
    all_codes = [s["season_code"] for s in seasons]
    if all_codes and all(refreshed.get(c) == "confirmed" for c in all_codes):
        store.update_row("sales_split", split_id, {"status": "confirmed"})
    store.audit("sales_split", "season-confirm", _user(user), split_id, new_value=code)
    return {"ok": True, "seasonCode": code}


@router.post("/sales-split/season/unconfirm")
def sales_split_season_unconfirm(payload: ActionIn, user: dict = Depends(get_current_user)):
    code = str(payload.extra.get("seasonCode") or "")
    if not code:
        raise HTTPException(status_code=400, detail="季节参数错误")
    master = store.find_one("sales_split", "fiscal_year=%s AND bu_code=%s", (payload.fiscalYear, payload.buCode))
    if not master:
        raise HTTPException(status_code=400, detail="销售分解不存在")
    split_id = int(master["id"])
    sm = store.find_one("sales_split_season", "split_id=%s AND season_code=%s", (split_id, code))
    if sm:
        store.update_row("sales_split_season", int(sm["id"]), {"status": "draft", "modifier": _user(user)})
    seasons = _bu_seasons(payload.fiscalYear, payload.buCode)
    idx = next((i for i, s in enumerate(seasons) if s["season_code"] == code), -1)
    upd: Dict[str, Any] = {"status": "draft", "modifier": _user(user)}
    if 0 <= idx < 4 and _qstatus_ready():
        upd[f"q{idx + 1}_status"] = "draft"
    store.update_row("sales_split", split_id, upd)
    store.audit("sales_split", "season-unconfirm", _user(user), split_id, new_value=code)
    return {"ok": True, "seasonCode": code}


# ---------------------------------------------------------------------------
# 菜单 9 · 采购分解
# ---------------------------------------------------------------------------
@router.get("/purchase-split/table-a")
def purchase_table_a(fiscalYear: str = "FY2027", buCode: str = "", user: dict = Depends(get_current_user)):
    return _purchase_table("A", fiscalYear, buCode)


@router.get("/purchase-split/table-b")
def purchase_table_b(fiscalYear: str = "FY2027", buCode: str = "", user: dict = Depends(get_current_user)):
    return _purchase_table("B", fiscalYear, buCode)


@router.get("/purchase-split/table-c")
def purchase_table_c(fiscalYear: str = "FY2027", buCode: str = "", user: dict = Depends(get_current_user)):
    return _purchase_table("C", fiscalYear, buCode)


def _purchase_table(code: str, fiscal_year: str, bu_code: str) -> Dict[str, Any]:
    ready = _qstatus_ready()
    p_ready = _purchase_qstatus_ready()
    master = store.find_one("purchase_split", "fiscal_year=%s AND bu_code=%s", (fiscal_year, bu_code))
    sales_master = store.find_one("sales_split", "fiscal_year=%s AND bu_code=%s", (fiscal_year, bu_code))
    q_status = [str((sales_master or {}).get(f"q{q}_status") or "draft") for q in range(1, 5)]
    # 采购分解自身的逐季确认状态（对应列未升级前一律 draft）
    p_status = [str((master or {}).get(f"q{q}_status") or "draft") for q in range(1, 5)]
    # 新老品分开确认状态（列未升级时一律 draft）
    part_ready = _purchase_part_ready()
    p_new = [str((master or {}).get(f"q{q}_new_status") or "draft") for q in range(1, 5)]
    p_old = [str((master or {}).get(f"q{q}_old_status") or "draft") for q in range(1, 5)]
    extra = {"purchaseNewStatus": p_new, "purchaseOldStatus": p_old, "purchasePartConfirm": part_ready}
    if not master:
        return {"items": [], "status": "none", "qStatus": q_status, "quarterConfirm": ready,
                "purchaseQStatus": p_status, "purchaseQuarterConfirm": p_ready, **extra}
    rows = store.list_rows("purchase_split_line", "split_id=%s AND table_code=%s", (master["id"], code), "sort_no, category_id")
    # 品类顺序对齐「品牌-品类关系」，并补全英文名（采购明细表无 category_name_en 列）
    rows = _apply_relationship_order(rows, bu_code)
    return {"items": rows, "status": master["status"], "qStatus": q_status, "quarterConfirm": ready,
            "purchaseQStatus": p_status, "purchaseQuarterConfirm": p_ready, **extra}


@router.post("/purchase-split/init")
def purchase_split_init(payload: ActionIn, user: dict = Depends(get_current_user)):
    # 生成阶段只要求销售分解已生成；具体某季能否编辑/分配由逐季门禁控制
    sales_master = store.find_one("sales_split", "fiscal_year=%s AND bu_code=%s",
                                  (payload.fiscalYear, payload.buCode))
    if not sales_master:
        raise HTTPException(status_code=400, detail="请先生成销售分解")
    sales_lines = store.list_rows("sales_split_line", "split_id=%s", (sales_master["id"],), "sort_no, category_id")
    ratios = [engine.num(x) for x in (payload.extra.get("ratios") or [])] or None
    if not ratios:
        # 未手工指定新品比例时，引用「品类」维护的新品默认比例（bidb.category_summary.new_ratio）；
        # 缺失该品类或无该列时回退 30%。
        default_map = store.category_default_ratios(payload.fiscalYear, payload.buCode)
        ratios = [engine.num(default_map.get(str(l.get("category_id") or "").strip(), 30.0))
                  for l in sales_lines]
    st_pct, dc_pct = _effective_purchase_param(payload.fiscalYear, payload.buCode)
    tables = engine.init_purchase_split_lines(sales_lines, ratios, st_pct, dc_pct)
    master = store.find_one("purchase_split", "fiscal_year=%s AND bu_code=%s", (payload.fiscalYear, payload.buCode))
    if master:
        split_id = int(master["id"])
        store.update_row("purchase_split", split_id, {"status": "draft", "sales_split_id": sales_master["id"], "modifier": _user(user)})
        store.clear_split_lines("purchase_split_line", split_id)
    else:
        split_id = store.insert_row("purchase_split", {
            "fiscal_year": payload.fiscalYear, "bu_code": payload.buCode,
            "sales_split_id": sales_master["id"], "status": "draft", "creator": _user(user),
        })
    for code in ("A", "B", "C"):
        for row in tables[code]:
            row = {k: v for k, v in row.items() if k in _PURCHASE_LINE_FIELDS}
            row["split_id"] = split_id
            row["table_code"] = code
            store.insert_row("purchase_split_line", row)
    store.audit("purchase_split", "init", _user(user), split_id, new_value=len(sales_lines))
    return {"ok": True, "splitId": split_id}


@router.post("/purchase-split/confirm")
def purchase_split_confirm(payload: ActionIn, user: dict = Depends(get_current_user)):
    master = store.find_one("purchase_split", "fiscal_year=%s AND bu_code=%s", (payload.fiscalYear, payload.buCode))
    if not master:
        raise HTTPException(status_code=400, detail="请先生成采购分解")
    rows = store.list_rows("purchase_split_line", "split_id=%s AND table_code='A'", (master["id"],))
    # 口径 B：新品比例为各品类自身新品占比（0–100%），跨品类不要求合计 100%。
    # 仅校验逐行取值落在 0–100% 区间，不再做“每季合计 = 100%”的校验。
    for r in rows:
        for q in range(1, 5):
            v = engine.num(r.get(f"ratio_q{q}"))
            if v < 0 or v > 100:
                name = r.get("category_name") or r.get("category_id") or ""
                raise HTTPException(status_code=400,
                                    detail=f"品类「{name}」Q{q} 新品比例 {v}% 超出 0–100% 范围")
    store.update_row("purchase_split", int(master["id"]), {"status": "confirmed", "modifier": _user(user)})
    store.audit("purchase_split", "confirm", _user(user), int(master["id"]))
    return {"ok": True}


@router.post("/purchase-split/confirm-quarter")
def purchase_split_confirm_quarter(payload: ActionIn, user: dict = Depends(get_current_user)):
    """按季确认采购分解：校验该季新品比例合法后置 confirmed，该季度才可进入品类分解（分配）。"""
    q = int(payload.extra.get("q") or 0)
    if q not in (1, 2, 3, 4):
        raise HTTPException(status_code=400, detail="季度参数错误")
    if not _purchase_qstatus_ready():
        raise HTTPException(status_code=400, detail="采购季度确认功能未启用：请先执行 backend/sql/otb_purchase_split_quarter_confirm.sql 升级列")
    master = store.find_one("purchase_split", "fiscal_year=%s AND bu_code=%s", (payload.fiscalYear, payload.buCode))
    if not master:
        raise HTTPException(status_code=400, detail="请先生成采购分解")
    # 对应季度销售分解须已确认，才可确认该季采购（采购编辑本就以销售季度确认为前提）
    sm = store.find_one("sales_split", "fiscal_year=%s AND bu_code=%s", (payload.fiscalYear, payload.buCode))
    if not sm or (sm.get(f"q{q}_status") or "draft") != "confirmed":
        raise HTTPException(status_code=400, detail=f"销售分解 Q{q} 尚未确认，不能确认该季度采购")
    rows = store.list_rows("purchase_split_line", "split_id=%s AND table_code='A'", (master["id"],))
    for r in rows:
        v = engine.num(r.get(f"ratio_q{q}"))
        if v < 0 or v > 100:
            name = r.get("category_name") or r.get("category_id") or ""
            raise HTTPException(status_code=400,
                                detail=f"品类「{name}」Q{q} 新品比例 {v}% 超出 0–100% 范围")
    if _purchase_part_ready():
        # 新老品分开确认启用后：整季确认 = 新品+老品同时确认
        store.update_row("purchase_split", int(master["id"]),
                         {f"q{q}_new_status": "confirmed", f"q{q}_old_status": "confirmed", "modifier": _user(user)})
        _sync_purchase_quarter_aggregate(int(master["id"]))
    else:
        store.update_row("purchase_split", int(master["id"]), {f"q{q}_status": "confirmed", "modifier": _user(user)})
        refreshed = store.find_one("purchase_split", "id=%s", (int(master["id"]),)) or {}
        if all((refreshed.get(f"q{i}_status") or "draft") == "confirmed" for i in range(1, 5)):
            store.update_row("purchase_split", int(master["id"]), {"status": "confirmed"})
    store.audit("purchase_split", "confirm-quarter", _user(user), int(master["id"]), new_value=f"Q{q}")
    return {"ok": True, "q": q}


@router.post("/purchase-split/unconfirm-quarter")
def purchase_split_unconfirm_quarter(payload: ActionIn, user: dict = Depends(get_current_user)):
    """取消某季采购确认：置回 draft，整年状态回退草稿，该季度不可再进入品类分解。"""
    q = int(payload.extra.get("q") or 0)
    if q not in (1, 2, 3, 4):
        raise HTTPException(status_code=400, detail="季度参数错误")
    if not _purchase_qstatus_ready():
        raise HTTPException(status_code=400, detail="采购季度确认功能未启用：请先执行 backend/sql/otb_purchase_split_quarter_confirm.sql 升级列")
    master = store.find_one("purchase_split", "fiscal_year=%s AND bu_code=%s", (payload.fiscalYear, payload.buCode))
    if not master:
        raise HTTPException(status_code=400, detail="采购分解不存在")
    upd = {f"q{q}_status": "draft", "status": "draft", "modifier": _user(user)}
    if _purchase_part_ready():
        upd[f"q{q}_new_status"] = "draft"
        upd[f"q{q}_old_status"] = "draft"
    store.update_row("purchase_split", int(master["id"]), upd)
    store.audit("purchase_split", "unconfirm-quarter", _user(user), int(master["id"]), new_value=f"Q{q}")
    return {"ok": True, "q": q}


@router.post("/purchase-split/confirm-part-quarter")
def purchase_split_confirm_part_quarter(payload: ActionIn, user: dict = Depends(get_current_user)):
    """新老品分开确认：part=new 确认新品（表A），part=old 确认老品（表B）。

    同一季度「新品」与「老品」均确认后，聚合该季 q{q}_status=confirmed，方可进入品类规划（分配）。
    """
    q = int(payload.extra.get("q") or 0)
    part = str(payload.extra.get("part") or "").lower()
    if q not in (1, 2, 3, 4) or part not in ("new", "old"):
        raise HTTPException(status_code=400, detail="参数错误")
    if not _purchase_qstatus_ready() or not _purchase_part_ready():
        raise HTTPException(status_code=400, detail="采购新老品确认功能未启用：请先执行 backend/sql/otb_purchase_split_newold_confirm.sql 升级列")
    master = store.find_one("purchase_split", "fiscal_year=%s AND bu_code=%s", (payload.fiscalYear, payload.buCode))
    if not master:
        raise HTTPException(status_code=400, detail="请先生成采购分解")
    sm = store.find_one("sales_split", "fiscal_year=%s AND bu_code=%s", (payload.fiscalYear, payload.buCode))
    if not sm or (sm.get(f"q{q}_status") or "draft") != "confirmed":
        raise HTTPException(status_code=400, detail=f"销售分解 Q{q} 尚未确认，不能确认该季度采购")
    if part == "new":
        rows = store.list_rows("purchase_split_line", "split_id=%s AND table_code='A'", (master["id"],))
        for r in rows:
            v = engine.num(r.get(f"ratio_q{q}"))
            if v < 0 or v > 100:
                name = r.get("category_name") or r.get("category_id") or ""
                raise HTTPException(status_code=400,
                                    detail=f"品类「{name}」Q{q} 新品比例 {v}% 超出 0–100% 范围")
        store.update_row("purchase_split", int(master["id"]), {f"q{q}_new_status": "confirmed", "modifier": _user(user)})
    else:
        store.update_row("purchase_split", int(master["id"]), {f"q{q}_old_status": "confirmed", "modifier": _user(user)})
    _sync_purchase_quarter_aggregate(int(master["id"]))
    store.audit("purchase_split", "confirm-part-quarter", _user(user), int(master["id"]), new_value=f"Q{q}-{part}")
    return {"ok": True, "q": q, "part": part}


@router.post("/purchase-split/unconfirm-part-quarter")
def purchase_split_unconfirm_part_quarter(payload: ActionIn, user: dict = Depends(get_current_user)):
    """取消某季新/老品确认：置回 draft，聚合该季状态与整年状态回退草稿。"""
    q = int(payload.extra.get("q") or 0)
    part = str(payload.extra.get("part") or "").lower()
    if q not in (1, 2, 3, 4) or part not in ("new", "old"):
        raise HTTPException(status_code=400, detail="参数错误")
    if not _purchase_qstatus_ready() or not _purchase_part_ready():
        raise HTTPException(status_code=400, detail="采购新老品确认功能未启用：请先执行 backend/sql/otb_purchase_split_newold_confirm.sql 升级列")
    master = store.find_one("purchase_split", "fiscal_year=%s AND bu_code=%s", (payload.fiscalYear, payload.buCode))
    if not master:
        raise HTTPException(status_code=400, detail="采购分解不存在")
    col = f"q{q}_new_status" if part == "new" else f"q{q}_old_status"
    store.update_row("purchase_split", int(master["id"]), {col: "draft", "modifier": _user(user)})
    _sync_purchase_quarter_aggregate(int(master["id"]))
    store.audit("purchase_split", "unconfirm-part-quarter", _user(user), int(master["id"]), new_value=f"Q{q}-{part}")
    return {"ok": True, "q": q, "part": part}


@router.post("/purchase-split/allocate")
def purchase_allocate(payload: ActionIn, user: dict = Depends(get_current_user)):
    category = payload.extra.get("categoryid") or payload.extra.get("category") or ""
    q = int(payload.extra.get("q") or 1)
    if not category:
        raise HTTPException(status_code=400, detail="缺少品类")
    # 对应季度销售分解未确认前，不可进入品类分解
    sales_master = store.find_one("sales_split", "fiscal_year=%s AND bu_code=%s",
                                  (payload.fiscalYear, payload.buCode))
    if not sales_master or (sales_master.get(f"q{q}_status") or "draft") != "confirmed":
        raise HTTPException(status_code=400, detail=f"销售分解 Q{q} 尚未确认，不能进入品类分解")
    # 对应季度采购分解须已确认，才可进入品类分解（分季确认门禁；列未升级时降级放行）
    if _purchase_qstatus_ready():
        pm = store.find_one("purchase_split", "fiscal_year=%s AND bu_code=%s",
                            (payload.fiscalYear, payload.buCode))
        if _purchase_part_ready():
            # 新老品分开确认：同季新品与老品均确认后方可进入品类规划
            new_ok = bool(pm) and (pm.get(f"q{q}_new_status") or "draft") == "confirmed"
            old_ok = bool(pm) and (pm.get(f"q{q}_old_status") or "draft") == "confirmed"
            if not (new_ok and old_ok):
                raise HTTPException(status_code=400, detail=f"采购分解 Q{q} 需「新品」「老品」均已确认，才能进入品类分解")
        elif not pm or (pm.get(f"q{q}_status") or "draft") != "confirmed":
            raise HTTPException(status_code=400, detail=f"采购分解 Q{q} 尚未确认，不能进入品类分解")
    allowed = store.list_rows("owner", "fiscal_year=%s AND bu_code=%s AND usercode=%s",
                              (payload.fiscalYear, payload.buCode, _user(user)))
    if category not in [r["categoryid"] for r in allowed]:
        raise HTTPException(status_code=403, detail="无权分配该品类")
    months = {1: ["JAN", "FEB", "MAR"], 2: ["APR", "MAY", "JUN"],
              3: ["JUL", "AUG", "SEP"], 4: ["OCT", "NOV", "DEC"]}[max(1, min(4, q))]
    store.audit("purchase_split", "allocate", _user(user), new_value=f"{category} Q{q}")
    return {"ok": True, "category": category, "q": q, "months": months}


@router.get("/purchase-split/export")
def purchase_split_export(fiscalYear: str = "FY2027", buCode: str = "", table: str = "A", user: dict = Depends(get_current_user)):
    master = store.find_one("purchase_split", "fiscal_year=%s AND bu_code=%s", (fiscalYear, buCode))
    rows = store.list_rows("purchase_split_line", "split_id=%s AND table_code=%s", (master["id"], table)) if master else []
    return _export_xlsx(rows, f"OTB_purchase_split_{table}")


# ---------------------------------------------------------------------------
# 菜单 9b · 采购分解（季节模型：任意 N 季动态列；旧 q1~q4 列与状态双写保留兼容）
# ---------------------------------------------------------------------------
def _purchase_season_ready() -> bool:
    try:
        return (store.column_exists("purchase_split_season", "id")
                and store.column_exists("purchase_split_line_season", "id"))
    except Exception:  # noqa: BLE001
        return False


def _sales_season_rows(fiscal_year: str, bu_code: str) -> List[Dict[str, Any]]:
    """取销售分解的季节行（含 seasons 映射：{code:{share,amount,months}}），供采购 init/重算使用。"""
    master = store.find_one("sales_split", "fiscal_year=%s AND bu_code=%s", (fiscal_year, bu_code))
    if not master:
        return []
    split_id = int(master["id"])
    lines = store.list_rows("sales_split_line", "split_id=%s", (split_id,), "sort_no, category_id")
    lines = _apply_relationship_order(lines, bu_code)
    lns = store.list_rows("sales_split_line_season", "split_id=%s", (split_id,))
    by_line: Dict[int, Dict[str, Any]] = {}
    for x in lns:
        by_line.setdefault(int(x["line_id"]), {})[x["season_code"]] = x
    out: List[Dict[str, Any]] = []
    for ln in lines:
        lid = int(ln["id"])
        seas: Dict[str, Any] = {}
        for code, d in (by_line.get(lid) or {}).items():
            try:
                months = json.loads(d["months_json"]) if d.get("months_json") else []
            except Exception:  # noqa: BLE001
                months = []
            seas[code] = {"share": engine.num(d.get("share")), "amount": engine.num(d.get("amount")), "months": months}
        out.append({**ln, "seasons": seas})
    return out


def _purchase_sales_amount(amount_map: Dict[str, Dict[str, Any]], category_id: str, code: str):
    d = (amount_map.get(category_id) or {}).get(code) or {}
    return engine.num(d.get("amount")), list(d.get("months") or [])


def _sync_purchase_season_aggregate(split_id: int) -> None:
    """按新/老品分项确认状态聚合每季状态；全部季节确认后主表 status=confirmed。"""
    rows = store.list_rows("purchase_split_season", "split_id=%s", (split_id,))
    for r in rows:
        both = str(r.get("new_status")) == "confirmed" and str(r.get("old_status")) == "confirmed"
        want = "confirmed" if both else "draft"
        if str(r.get("status")) != want:
            store.update_row("purchase_split_season", int(r["id"]), {"status": want})
    refreshed = store.list_rows("purchase_split_season", "split_id=%s", (split_id,))
    if refreshed and all(str(x.get("status")) == "confirmed" for x in refreshed):
        store.update_row("purchase_split", split_id, {"status": "confirmed"})
    else:
        store.update_row("purchase_split", split_id, {"status": "draft"})


def _write_purchase_season_cell(split_id: int, line_row: Dict[str, Any], tcode: str, code: str,
                                ratio_val: Any, total_val: Any, months_val: List[Any],
                                seasons: List[Dict[str, Any]]) -> None:
    """写入某行某表某季的比例/总值/月值/差异，并重算该行年度合计与旧 q1~q4 列（双写）。"""
    line_id = int(line_row["id"])
    diff_val = engine.r1(engine.num(total_val) - sum(engine.num(x) for x in months_val))
    ex = store.find_one("purchase_split_line_season",
                        "line_id=%s AND table_code=%s AND season_code=%s", (line_id, tcode, code))
    payload = {"ratio": engine.r2(ratio_val), "total": engine.r1(total_val),
               "months_json": json.dumps(months_val), "diff": diff_val}
    if ex:
        store.update_row("purchase_split_line_season", int(ex["id"]), payload)
    else:
        store.insert_row("purchase_split_line_season",
                         {"split_id": split_id, "line_id": line_id, "table_code": tcode, "season_code": code, **payload})
    amap = {x["season_code"]: x for x in store.list_rows(
        "purchase_split_line_season", "line_id=%s AND table_code=%s", (line_id, tcode))}
    idx = next((i for i, s in enumerate(seasons) if s["season_code"] == code), -1)
    upd: Dict[str, Any] = {}
    if 0 <= idx < 4:
        upd[f"ratio_q{idx + 1}"] = engine.r2(ratio_val)
        upd[f"q{idx + 1}_total"] = engine.r1(total_val)
        upd[f"q{idx + 1}_diff"] = diff_val
        for j in range(3):
            upd[f"q{idx + 1}m{j + 1}"] = months_val[j] if j < len(months_val) else 0
    annual = 0.0
    dt = 0.0
    for s in seasons:
        d = amap.get(s["season_code"]) or {}
        annual += engine.num(d.get("total"))
        dt += engine.num(d.get("diff"))
    upd["annual_target"] = engine.r1(annual)
    upd["total_diff"] = engine.r1(dt)
    store.update_row("purchase_split_line", line_id, upd)


@router.get("/purchase-split/season/all")
def purchase_split_season_all(fiscalYear: str = "FY2027", buCode: str = "", user: dict = Depends(get_current_user)):
    """采购分解季节视图：一次性返回 A/B/C 三表 + 季节清单（含逐季新/老品确认状态）+ 销售季节门禁。"""
    if not _purchase_season_ready():
        return {"ready": False, "seasons": [], "tables": {"a": [], "b": [], "c": []},
                "salesSeasonStatus": {}, "salesSeasonTotals": {}, "status": "none"}
    seasons = _bu_seasons(fiscalYear, buCode)
    monthly = _monthly_totals(fiscalYear)
    sales_season_totals = {s["season_code"]: engine.r3(_season_month_totals(monthly, s["months"])) for s in seasons}
    sales_season_status: Dict[str, str] = {s["season_code"]: "draft" for s in seasons}
    sales_master = store.find_one("sales_split", "fiscal_year=%s AND bu_code=%s", (fiscalYear, buCode))
    if sales_master and store.column_exists("sales_split_season", "id"):
        for r in store.list_rows("sales_split_season", "split_id=%s", (int(sales_master["id"]),)):
            if r.get("season_code") in sales_season_status:
                sales_season_status[r["season_code"]] = str(r.get("status") or "draft")
    pmaster = store.find_one("purchase_split", "fiscal_year=%s AND bu_code=%s", (fiscalYear, buCode))
    if not pmaster:
        return {"ready": True,
                "seasons": [{**s, "status": "draft", "new_status": "draft", "old_status": "draft"} for s in seasons],
                "tables": {"a": [], "b": [], "c": []},
                "salesSeasonStatus": sales_season_status, "salesSeasonTotals": sales_season_totals, "status": "none"}
    split_id = int(pmaster["id"])
    srows = {r["season_code"]: r for r in store.list_rows("purchase_split_season", "split_id=%s", (split_id,))}
    out_seasons = [{
        **s,
        "status": (srows.get(s["season_code"]) or {}).get("status", "draft"),
        "new_status": (srows.get(s["season_code"]) or {}).get("new_status", "draft"),
        "old_status": (srows.get(s["season_code"]) or {}).get("old_status", "draft"),
    } for s in seasons]
    lines_all = store.list_rows("purchase_split_line", "split_id=%s", (split_id,), "sort_no, category_id")
    lns = store.list_rows("purchase_split_line_season", "split_id=%s", (split_id,))
    by_key: Dict[Any, Dict[str, Any]] = {}
    for x in lns:
        by_key.setdefault((int(x["line_id"]), str(x["table_code"])), {})[x["season_code"]] = x
    tables: Dict[str, List[Dict[str, Any]]] = {}
    for tcode in ("A", "B", "C"):
        tlines = [l for l in lines_all if str(l.get("table_code")) == tcode]
        tlines = _apply_relationship_order(tlines, buCode)
        out: List[Dict[str, Any]] = []
        for ln in tlines:
            lid = int(ln["id"])
            seas: Dict[str, Any] = {}
            for s in seasons:
                code = s["season_code"]
                d = (by_key.get((lid, tcode)) or {}).get(code) or {}
                try:
                    months = json.loads(d["months_json"]) if d.get("months_json") else []
                except Exception:  # noqa: BLE001
                    months = []
                seas[code] = {"ratio": engine.num(d.get("ratio")), "total": engine.num(d.get("total")),
                              "months": months, "diff": engine.num(d.get("diff"))}
            out.append({**ln, "seasons": seas})
        tables[tcode.lower()] = out
    return {"ready": True, "seasons": out_seasons, "tables": tables,
            "salesSeasonStatus": sales_season_status, "salesSeasonTotals": sales_season_totals,
            "status": pmaster.get("status") or "draft"}


@router.post("/purchase-split/season/init")
def purchase_split_season_init(payload: ActionIn, user: dict = Depends(get_current_user)):
    if not _purchase_season_ready():
        raise HTTPException(status_code=400, detail="季节分解表未创建：请先执行 deploy/sql/bidb_otb_season_split.sql")
    if not payload.buCode:
        raise HTTPException(status_code=400, detail="请选择 BU")
    sales_master = store.find_one("sales_split", "fiscal_year=%s AND bu_code=%s", (payload.fiscalYear, payload.buCode))
    if not sales_master:
        raise HTTPException(status_code=400, detail="请先生成销售分解")
    sales_rows = _sales_season_rows(payload.fiscalYear, payload.buCode)
    seasons = _bu_seasons(payload.fiscalYear, payload.buCode)
    ratios = [engine.num(x) for x in (payload.extra.get("ratios") or [])] or None
    if not ratios:
        default_map = store.category_default_ratios(payload.fiscalYear, payload.buCode)
        ratios = [engine.num(default_map.get(str(l.get("category_id") or "").strip(), 30.0)) for l in sales_rows]
    st_pct, dc_pct = _effective_purchase_param(payload.fiscalYear, payload.buCode)
    tables = engine.init_purchase_split_season_lines(sales_rows, seasons, ratios, st_pct, dc_pct)
    pmaster = store.find_one("purchase_split", "fiscal_year=%s AND bu_code=%s", (payload.fiscalYear, payload.buCode))
    if pmaster:
        split_id = int(pmaster["id"])
        store.update_row("purchase_split", split_id,
                         {"sales_split_id": sales_master["id"], "modifier": _user(user)})
    else:
        split_id = store.insert_row("purchase_split", {
            "fiscal_year": payload.fiscalYear, "bu_code": payload.buCode,
            "sales_split_id": sales_master["id"], "status": "draft", "creator": _user(user),
        })

    # 增量保护：新品+老品都已确认的季整季冻结（不删、不改其明细），只重建未确认/草稿/新增季。
    existing_seasons = {r["season_code"]: r for r in store.list_rows("purchase_split_season", "split_id=%s", (split_id,))}
    confirmed = {code for code, r in existing_seasons.items()
                 if str(r.get("new_status")) == "confirmed" and str(r.get("old_status")) == "confirmed"}
    for s in seasons:
        code = s["season_code"]
        if code in confirmed:
            continue
        ex = existing_seasons.get(code)
        if ex:
            store.update_row("purchase_split_season", int(ex["id"]), {"seq": s.get("seq", 0), "modifier": _user(user)})
        else:
            store.insert_row("purchase_split_season", {
                "split_id": split_id, "season_code": code, "seq": s.get("seq", 0),
                "status": "draft", "new_status": "draft", "old_status": "draft", "creator": _user(user),
            })

    existing_lines = {(str(l.get("table_code")), str(l.get("category_id"))): l
                      for l in store.list_rows("purchase_split_line", "split_id=%s", (split_id,))}

    def _purchase_legacy(tcode: str, line_id: int) -> Dict[str, Any]:
        lns = store.list_rows("purchase_split_line_season",
                              "split_id=%s AND line_id=%s AND table_code=%s", (split_id, line_id, tcode))
        by = {x["season_code"]: x for x in lns}
        upd: Dict[str, Any] = {}
        annual = 0.0
        diff_total = 0.0
        for i, s in enumerate(seasons[:4]):
            d = by.get(s["season_code"]) or {}
            upd[f"ratio_q{i + 1}"] = engine.r2(engine.num(d.get("ratio")))
            upd[f"q{i + 1}_total"] = engine.r1(engine.num(d.get("total")))
            upd[f"q{i + 1}_diff"] = engine.r1(engine.num(d.get("diff")))
            try:
                mv = json.loads(d["months_json"]) if d.get("months_json") else []
            except Exception:  # noqa: BLE001
                mv = []
            for j in range(3):
                upd[f"q{i + 1}m{j + 1}"] = engine.num(mv[j]) if j < len(mv) else 0
        for s in seasons:
            d = by.get(s["season_code"]) or {}
            annual += engine.num(d.get("total"))
            diff_total += engine.num(d.get("diff"))
        upd["annual_target"] = engine.r1(annual)
        upd["total_diff"] = engine.r1(diff_total)
        return upd

    for tcode in ("A", "B", "C"):
        for row in tables[tcode]:
            cid = str(row.get("category_id") or "")
            smap = row.get("seasons") or {}
            ex = existing_lines.get((tcode, cid))
            if ex:
                lid = int(ex["id"])
                store.update_row("purchase_split_line", lid, {k: row[k] for k in
                                 ("category_name", "sort_no") if k in row})
            else:
                ins: Dict[str, Any] = {k: row[k] for k in ("category_id", "category_name", "sort_no") if k in row}
                ins["split_id"] = split_id
                ins["table_code"] = tcode
                lid = store.insert_row("purchase_split_line", ins)
            for s in seasons:
                code = s["season_code"]
                if code in confirmed:
                    continue
                sv = smap.get(code) or {}
                data = {"ratio": sv.get("ratio", 0), "total": sv.get("total", 0),
                        "months_json": json.dumps(sv.get("months") or []), "diff": sv.get("diff", 0)}
                ex_ln = store.find_one(
                    "purchase_split_line_season",
                    "split_id=%s AND line_id=%s AND table_code=%s AND season_code=%s",
                    (split_id, lid, tcode, code))
                if ex_ln:
                    store.update_row("purchase_split_line_season", int(ex_ln["id"]), data)
                else:
                    store.insert_row("purchase_split_line_season",
                                     {"split_id": split_id, "line_id": lid, "table_code": tcode,
                                      "season_code": code, **data})
            store.update_row("purchase_split_line", lid, _purchase_legacy(tcode, lid))

    # 按新/老品确认状态聚合每季状态并更新主表（全部季节确认才 confirmed，否则 draft）
    _sync_purchase_season_aggregate(split_id)
    store.audit("purchase_split", "season-init", _user(user), split_id,
                new_value=f"{len(seasons)}x{len(tables['A'])} protected={sorted(confirmed)}")
    return {"ok": True, "splitId": split_id, "seasons": len(seasons), "rows": len(tables["A"]),
            "protected": sorted(confirmed)}


@router.post("/purchase-split/season/cell")
def purchase_split_season_cell(payload: ActionIn, user: dict = Depends(get_current_user)):
    """编辑表 A 某品类某季的新品比例，联动重算 A/B/C 三表的采购总值、月值与差异。"""
    line_id = int(payload.extra.get("lineId") or 0)
    code = str(payload.extra.get("seasonCode") or "")
    ratio = engine.num(payload.extra.get("ratio"))
    if not line_id or not code:
        raise HTTPException(status_code=400, detail="参数错误")
    if ratio < 0 or ratio > 100:
        raise HTTPException(status_code=400, detail="新品比例需在 0–100% 之间")
    pmaster = store.find_one("purchase_split", "fiscal_year=%s AND bu_code=%s", (payload.fiscalYear, payload.buCode))
    if not pmaster:
        raise HTTPException(status_code=400, detail="请先生成采购分解")
    split_id = int(pmaster["id"])
    sm = store.find_one("purchase_split_season", "split_id=%s AND season_code=%s", (split_id, code))
    if not sm:
        raise HTTPException(status_code=400, detail=f"{code} 季节分解不存在")
    if str(sm.get("new_status")) == "confirmed":
        raise HTTPException(status_code=400, detail=f"{code} 新品已确认，不可修改比例")
    line_a = store.find_one("purchase_split_line", "id=%s", (line_id,))
    if not line_a:
        raise HTTPException(status_code=400, detail="采购行不存在")
    category_id = str(line_a.get("category_id") or "").strip()
    seasons = _bu_seasons(payload.fiscalYear, payload.buCode)
    # 该品类该季销售金额（来自销售季节明细）
    amount, months = 0.0, []
    sales_master = store.find_one("sales_split", "fiscal_year=%s AND bu_code=%s", (payload.fiscalYear, payload.buCode))
    if sales_master:
        sline = store.find_one("sales_split_line", "split_id=%s AND category_id=%s",
                               (int(sales_master["id"]), category_id))
        if sline:
            sle = store.find_one("sales_split_line_season", "line_id=%s AND season_code=%s", (int(sline["id"]), code))
            if sle:
                amount = engine.num(sle.get("amount"))
                try:
                    months = json.loads(sle["months_json"]) if sle.get("months_json") else []
                except Exception:  # noqa: BLE001
                    months = []
    st_pct, dc_pct = _effective_purchase_param(payload.fiscalYear, payload.buCode)
    a_total = engine.purchase_value(amount, ratio, st_pct, dc_pct)
    b_total = engine.old_purchase_value(amount, 100.0 - ratio)
    a_months = engine.spread_n(a_total, months)
    b_months = engine.spread_n(b_total, months)
    c_total = engine.r1(a_total + b_total)
    c_months = [engine.r1(engine.num(a_months[j]) + engine.num(b_months[j])) for j in range(len(a_months))]
    # A 行（本次编辑）
    _write_purchase_season_cell(split_id, line_a, "A", code, ratio, a_total, a_months, seasons)
    # B / C 行（同品类）
    line_b = store.find_one("purchase_split_line", "split_id=%s AND table_code='B' AND category_id=%s", (split_id, category_id))
    if line_b:
        _write_purchase_season_cell(split_id, line_b, "B", code, 100.0 - ratio, b_total, b_months, seasons)
    line_c = store.find_one("purchase_split_line", "split_id=%s AND table_code='C' AND category_id=%s", (split_id, category_id))
    if line_c:
        _write_purchase_season_cell(split_id, line_c, "C", code, ratio, c_total, c_months, seasons)
    store.audit("purchase_split", "season-cell", _user(user), split_id, cell_key=f"{category_id}:{code}", new_value=ratio)
    return {"ok": True, "totalA": a_total, "totalB": b_total, "totalC": c_total}


@router.post("/purchase-split/season/confirm-part")
def purchase_split_season_confirm_part(payload: ActionIn, user: dict = Depends(get_current_user)):
    """季节采购分解·新老品分项确认（part=new 表A / part=old 表B）；同季两者均确认后聚合该季 confirmed。"""
    code = str(payload.extra.get("seasonCode") or "")
    part = str(payload.extra.get("part") or "").lower()
    if not code or part not in ("new", "old"):
        raise HTTPException(status_code=400, detail="参数错误")
    if not _purchase_season_ready():
        raise HTTPException(status_code=400, detail="季节分解表未创建：请先执行 deploy/sql/bidb_otb_season_split.sql")
    pmaster = store.find_one("purchase_split", "fiscal_year=%s AND bu_code=%s", (payload.fiscalYear, payload.buCode))
    if not pmaster:
        raise HTTPException(status_code=400, detail="请先生成采购分解")
    split_id = int(pmaster["id"])
    # 销售季节须已确认
    sales_master = store.find_one("sales_split", "fiscal_year=%s AND bu_code=%s", (payload.fiscalYear, payload.buCode))
    sales_status = "draft"
    if sales_master and store.column_exists("sales_split_season", "id"):
        ss = store.find_one("sales_split_season", "split_id=%s AND season_code=%s", (int(sales_master["id"]), code))
        sales_status = str((ss or {}).get("status") or "draft")
    if sales_status != "confirmed":
        raise HTTPException(status_code=400, detail=f"销售分解 {code} 尚未确认，不能确认该季采购")
    if part == "new":
        rows = store.list_rows("purchase_split_line_season", "split_id=%s AND table_code='A' AND season_code=%s", (split_id, code))
        for r in rows:
            v = engine.num(r.get("ratio"))
            if v < 0 or v > 100:
                raise HTTPException(status_code=400, detail=f"新品比例 {v}% 超出 0–100% 范围")
        store.update_row("purchase_split_season", int(store.find_one(
            "purchase_split_season", "split_id=%s AND season_code=%s", (split_id, code))["id"]),
            {"new_status": "confirmed", "modifier": _user(user)})
    else:
        sm = store.find_one("purchase_split_season", "split_id=%s AND season_code=%s", (split_id, code))
        store.update_row("purchase_split_season", int(sm["id"]), {"old_status": "confirmed", "modifier": _user(user)})
    _sync_purchase_season_aggregate(split_id)
    store.audit("purchase_split", "season-confirm-part", _user(user), split_id, new_value=f"{code}-{part}")
    return {"ok": True, "seasonCode": code, "part": part}


@router.post("/purchase-split/season/unconfirm-part")
def purchase_split_season_unconfirm_part(payload: ActionIn, user: dict = Depends(get_current_user)):
    code = str(payload.extra.get("seasonCode") or "")
    part = str(payload.extra.get("part") or "").lower()
    if not code or part not in ("new", "old"):
        raise HTTPException(status_code=400, detail="参数错误")
    if not _purchase_season_ready():
        raise HTTPException(status_code=400, detail="季节分解表未创建：请先执行 deploy/sql/bidb_otb_season_split.sql")
    pmaster = store.find_one("purchase_split", "fiscal_year=%s AND bu_code=%s", (payload.fiscalYear, payload.buCode))
    if not pmaster:
        raise HTTPException(status_code=400, detail="采购分解不存在")
    split_id = int(pmaster["id"])
    sm = store.find_one("purchase_split_season", "split_id=%s AND season_code=%s", (split_id, code))
    if not sm:
        raise HTTPException(status_code=400, detail=f"{code} 季节分解不存在")
    col = "new_status" if part == "new" else "old_status"
    store.update_row("purchase_split_season", int(sm["id"]), {col: "draft", "modifier": _user(user)})
    _sync_purchase_season_aggregate(split_id)
    store.audit("purchase_split", "season-unconfirm-part", _user(user), split_id, new_value=f"{code}-{part}")
    return {"ok": True, "seasonCode": code, "part": part}


@router.post("/purchase-split/season/allocate")
def purchase_split_season_allocate(payload: ActionIn, user: dict = Depends(get_current_user)):
    """季节化「分配」：进入品类规划门禁 —— 销售季节已确认 + 采购该季新/老品均确认。"""
    code = str(payload.extra.get("seasonCode") or "")
    category = str(payload.extra.get("categoryid") or payload.extra.get("category") or "")
    if not code or not category:
        raise HTTPException(status_code=400, detail="参数错误")
    sales_master = store.find_one("sales_split", "fiscal_year=%s AND bu_code=%s", (payload.fiscalYear, payload.buCode))
    sales_status = "draft"
    if sales_master and store.column_exists("sales_split_season", "id"):
        ss = store.find_one("sales_split_season", "split_id=%s AND season_code=%s", (int(sales_master["id"]), code))
        sales_status = str((ss or {}).get("status") or "draft")
    if sales_status != "confirmed":
        raise HTTPException(status_code=400, detail=f"销售分解 {code} 尚未确认，不能进入品类分解")
    if _purchase_season_ready():
        pmaster = store.find_one("purchase_split", "fiscal_year=%s AND bu_code=%s", (payload.fiscalYear, payload.buCode))
        sm = store.find_one("purchase_split_season", "split_id=%s AND season_code=%s",
                            (int(pmaster["id"]) if pmaster else 0, code))
        if not sm or str(sm.get("new_status")) != "confirmed" or str(sm.get("old_status")) != "confirmed":
            raise HTTPException(status_code=400, detail=f"采购分解 {code} 需「新品」「老品」均已确认，才能进入品类分解")
    allowed = store.list_rows("owner", "fiscal_year=%s AND bu_code=%s AND usercode=%s",
                              (payload.fiscalYear, payload.buCode, _user(user)))
    if category not in [r["categoryid"] for r in allowed]:
        raise HTTPException(status_code=403, detail="无权分配该品类")
    all_seasons = _bu_seasons(payload.fiscalYear, payload.buCode)
    season = next((s for s in all_seasons if s["season_code"] == code), None)
    months = season["months"] if season else []
    store.audit("purchase_split", "season-allocate", _user(user), new_value=f"{category} {code}")
    return {"ok": True, "category": category, "seasonCode": code, "months": months}


# ---------------------------------------------------------------------------
# 菜单 10 · 品类分解
# ---------------------------------------------------------------------------
@router.get("/category-plan/state")
def category_plan_state(fiscalYear: str = "FY2027", buCode: str = "", categoryId: str = "3C Electronics", user: dict = Depends(get_current_user)):
    doc = store.find_one("category_plan", "fiscal_year=%s AND bu_code=%s AND category_id=%s",
                         (fiscalYear, buCode, categoryId))
    return {"doc": json.loads(doc["doc_json"]) if doc else {}, "status": doc["status"] if doc else "none"}


@router.post("/category-plan/init")
def category_plan_init(payload: ActionIn, user: dict = Depends(get_current_user)):
    category_id = payload.extra.get("categoryId") or "3C Electronics"
    doc = {
        "fiscalYear": payload.fiscalYear, "buCode": payload.buCode, "categoryId": category_id,
        "strategyRules": [], "model2Rows": [], "carry": {"cat": category_id, "q": 1},
        "kpiUnit": "AED",
    }
    existing = store.find_one("category_plan", "fiscal_year=%s AND bu_code=%s AND category_id=%s",
                              (payload.fiscalYear, payload.buCode, category_id))
    if existing:
        store.update_row("category_plan", int(existing["id"]),
                         {"doc_json": json.dumps(doc, ensure_ascii=False), "status": "draft", "modifier": _user(user)})
    else:
        store.insert_row("category_plan", {
            "fiscal_year": payload.fiscalYear, "bu_code": payload.buCode,
            "category_id": category_id, "doc_json": json.dumps(doc, ensure_ascii=False),
            "status": "draft", "creator": _user(user),
        })
    store.audit("category_plan", "init", _user(user), new_value=category_id)
    return {"ok": True, "doc": doc}


@router.post("/category-plan/cell")
def category_plan_cell(payload: CellIn, user: dict = Depends(get_current_user)):
    """品类分解页的单元格编辑：写入 doc_json.cells，按 key 覆盖。"""
    category_id = payload.categoryId or "3C Electronics"
    doc = store.find_one("category_plan", "fiscal_year=%s AND bu_code=%s AND category_id=%s",
                         (payload.fiscalYear, payload.buCode, category_id))
    if not doc:
        raise HTTPException(status_code=400, detail="请先初始化品类分解")
    body = json.loads(doc["doc_json"])
    cells = body.setdefault("cells", {})
    old = cells.get(payload.field)
    cells[payload.field] = payload.value
    store.update_row("category_plan", int(doc["id"]),
                     {"doc_json": json.dumps(body, ensure_ascii=False), "modifier": _user(user)})
    store.audit("category_plan", "cell", _user(user), int(doc["id"]), payload.field, old, payload.value)
    return {"ok": True, "cells": cells}


@router.post("/category-plan/carry")
def category_plan_carry(payload: ActionIn, user: dict = Depends(get_current_user)):
    category_id = payload.extra.get("categoryId") or "3C Electronics"
    q = int(payload.extra.get("q") or 1)
    doc = store.find_one("category_plan", "fiscal_year=%s AND bu_code=%s AND category_id=%s",
                         (payload.fiscalYear, payload.buCode, category_id))
    if not doc:
        raise HTTPException(status_code=400, detail="请先初始化品类分解")
    payload_doc = json.loads(doc["doc_json"])
    payload_doc["carry"] = {"cat": category_id, "q": q}
    store.update_row("category_plan", int(doc["id"]),
                     {"doc_json": json.dumps(payload_doc, ensure_ascii=False), "modifier": _user(user)})
    store.audit("category_plan", "carry", _user(user), int(doc["id"]), new_value=f"{category_id} Q{q}")
    months = {1: ["JAN", "FEB", "MAR"], 2: ["APR", "MAY", "JUN"],
              3: ["JUL", "AUG", "SEP"], 4: ["OCT", "NOV", "DEC"]}[max(1, min(4, q))]
    return {"ok": True, "carry": payload_doc["carry"], "months": months}


@router.get("/category-plan/export")
def category_plan_export(fiscalYear: str = "FY2027", buCode: str = "", categoryId: str = "3C Electronics", user: dict = Depends(get_current_user)):
    doc = store.find_one("category_plan", "fiscal_year=%s AND bu_code=%s AND category_id=%s",
                         (fiscalYear, buCode, categoryId))
    return {"doc": json.loads(doc["doc_json"]) if doc else {}, "exportedBy": _user(user)}


# ---------------------------------------------------------------------------
# 通用
# ---------------------------------------------------------------------------
@router.get("/audit")
def get_audit(module: Optional[str] = None, limit: int = 200, user: dict = Depends(get_current_user)):
    return {"items": store.audit_list(module, limit)}


@router.post("/publish")
def publish(payload: ActionIn, user: dict = Depends(get_current_user)):
    for key in ("fiscal", "sales_split", "purchase_split", "category_plan"):
        rows = store.list_rows(key, "fiscal_year=%s", (payload.fiscalYear,))
        for row in rows:
            store.update_row(key, int(row["id"]), {"status": "published", "modifier": _user(user)})
    store.audit("publish", "publish", _user(user), new_value=payload.fiscalYear)
    return {"ok": True}
