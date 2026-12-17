"""
商品补货 · 商品发货明细 API

菜单「商品发货」(/otb/product-shipment) 的后端接口。

- GET  /list            列表（品牌 / 品类 / 发货类型 / 装柜时间区间 过滤 + 分页）
- GET  /filter-options  下拉选项（品牌 / 品类 / 发货类型 去重）
- GET  /template        Excel 导入模板下载
- POST /import          Excel 导入（按「集装箱编号+国标码+装柜时间+品名」自然键增量 upsert）
- GET  /export          导出当前筛选结果

数据表：bidb.OTB_product_shipment（含审计字段 created_by/created_time/updated_by/updated_time）。
"""
from __future__ import annotations

import io
from datetime import date, datetime
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import StreamingResponse

from app.core.auth import get_current_user
from app.core.config import settings
from app.core.database import execute, fetch_all, fetch_one, insert as db_insert

router = APIRouter(prefix=f"{settings.API_PREFIX}/otb-product-shipment", tags=["OTB商品发货"])

TABLE = "bidb.OTB_product_shipment"

# 导入列定义：表头名 -> (字段, 类型)
IMPORT_COLUMNS: List[tuple] = [
    ("装柜时间", "load_date", "date"),
    ("集装箱编号", "container_no", "text"),
    ("品牌", "brand", "text"),
    ("品类", "category", "text"),
    ("CAT.", "cat_code", "text"),
    ("国标码", "national_code", "text"),
    ("品名", "product_name", "text"),
    ("数量", "qty", "num"),
    ("首次到仓时间", "first_arrival_date", "date"),
    ("发货类型", "ship_type", "text"),
    ("零售价", "retail_price", "num"),
    ("金额", "amount", "num"),
    ("实际到仓时间", "actual_arrival_date", "date"),
    ("运输周期", "transport_cycle", "int"),
    ("预计到货月份", "expected_arrival_month", "text"),
    ("满足销售的季度", "sales_quarter", "text"),
    ("备注", "remark", "text"),
]

SELECT_COLS = (
    "id, load_date, container_no, brand, category, cat_code, national_code, product_name, "
    "qty, first_arrival_date, ship_type, retail_price, amount, actual_arrival_date, "
    "transport_cycle, expected_arrival_month, sales_quarter, remark, "
    "created_by, created_time, updated_by, updated_time"
)


# ---------------------------------------------------------------------------
# 工具
# ---------------------------------------------------------------------------
def _user(user: dict) -> str:
    return (user or {}).get("usercode") or (user or {}).get("username") or "system"


def _canon_header(h: Any) -> str:
    """表头归一：去空白、全角括号转半角、截断括号注释、ASCII 小写。"""
    if h is None:
        return ""
    s = str(h).strip().replace(" ", "").replace("\u3000", "")
    s = s.replace("（", "(").replace("）", ")")
    if "(" in s:
        s = s.split("(", 1)[0]
    return s.lower()


_ALIASES: Dict[str, str] = {}
for _cn, _f, _t in IMPORT_COLUMNS:
    _ALIASES[_canon_header(_cn)] = _f
# 额外别名
for _a, _f in {
    "装柜日期": "load_date", "loaddate": "load_date",
    "柜号": "container_no", "集装箱号": "container_no", "containerno": "container_no",
    "brand": "brand",
    "category": "category",
    "cat": "cat_code", "cat码": "cat_code", "catcode": "cat_code",
    "国标": "national_code", "nationalcode": "national_code",
    "商品名称": "product_name", "productname": "product_name", "name": "product_name",
    "qty": "qty", "quantity": "qty",
    "firstarrivaldate": "first_arrival_date",
    "ship_type": "ship_type", "shiptype": "ship_type",
    "retailprice": "retail_price", "price": "retail_price",
    "amount": "amount",
    "actualarrivaldate": "actual_arrival_date",
    "transportcycle": "transport_cycle",
    "expectedarrivalmonth": "expected_arrival_month",
    "salesquarter": "sales_quarter", "季度": "sales_quarter",
    "remark": "remark",
}.items():
    _ALIASES.setdefault(_a, _f)


def _fnum(v: Any, default: Optional[float] = None) -> Optional[float]:
    try:
        if v is None or v == "":
            return default
        return float(str(v).replace(",", "").strip())
    except (TypeError, ValueError):
        return default


def _to_date(v: Any) -> Optional[str]:
    if v is None or v == "":
        return None
    if isinstance(v, datetime):
        return v.date().isoformat()
    if isinstance(v, date):
        return v.isoformat()
    if isinstance(v, (int, float)):
        try:
            from openpyxl.utils.datetime import from_excel

            d = from_excel(v)
            return d.date().isoformat() if isinstance(d, datetime) else d.isoformat()
        except Exception:  # noqa: BLE001
            return None
    s = str(v).strip()
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%Y.%m.%d", "%Y-%m-%d %H:%M:%S", "%Y/%m/%d %H:%M:%S"):
        try:
            return datetime.strptime(s, fmt).date().isoformat()
        except ValueError:
            continue
    return None


def _s(v: Any) -> str:
    return "" if v is None else str(v).strip()


def _table_ready() -> bool:
    try:
        r = fetch_one(
            "SELECT COUNT(*) AS n FROM information_schema.tables "
            "WHERE table_schema='bidb' AND table_name='OTB_product_shipment'"
        )
        return bool(r and int(r.get("n") or 0) > 0)
    except Exception:  # noqa: BLE001
        return False


def _out(r: Dict[str, Any]) -> Dict[str, Any]:
    """行 -> 前端友好的 JSON（日期转字符串、Decimal 转 float）。"""
    d: Dict[str, Any] = {}
    for k, v in r.items():
        if isinstance(v, datetime):
            d[k] = v.strftime("%Y-%m-%d %H:%M:%S")
        elif isinstance(v, date):
            d[k] = v.isoformat()
        elif isinstance(v, (bytes, bytearray)):
            d[k] = v.decode("utf-8", "ignore")
        else:
            # Decimal -> float
            try:
                from decimal import Decimal

                d[k] = float(v) if isinstance(v, Decimal) else v
            except Exception:  # noqa: BLE001
                d[k] = v
    return d


def _build_where(brand: str, category: str, ship_type: str,
                 load_start: str, load_end: str) -> tuple:
    where = ["1=1"]
    params: List[Any] = []
    if brand:
        where.append("brand=%s")
        params.append(brand)
    if category:
        where.append("category=%s")
        params.append(category)
    if ship_type:
        where.append("ship_type=%s")
        params.append(ship_type)
    if load_start:
        where.append("load_date>=%s")
        params.append(load_start)
    if load_end:
        where.append("load_date<=%s")
        params.append(load_end)
    return " AND ".join(where), tuple(params)


# ---------------------------------------------------------------------------
# 列表
# ---------------------------------------------------------------------------
@router.get("/list")
def ps_list(
    brand: str = Query(""),
    category: str = Query(""),
    ship_type: str = Query(""),
    load_start: str = Query(""),
    load_end: str = Query(""),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=1000),
    user: dict = Depends(get_current_user),
):
    if not _table_ready():
        return {"items": [], "total": 0, "page": page, "page_size": page_size, "table_missing": True}
    where, params = _build_where(brand, category, ship_type, load_start, load_end)
    cnt = fetch_one(f"SELECT COUNT(*) AS n FROM {TABLE} WHERE {where}", params)
    total = int((cnt or {}).get("n") or 0)
    offset = (page - 1) * page_size
    rows = fetch_all(
        f"SELECT {SELECT_COLS} FROM {TABLE} WHERE {where} "
        f"ORDER BY load_date DESC, id DESC LIMIT %s OFFSET %s",
        params + (page_size, offset),
    )
    return {"items": [_out(r) for r in rows], "total": total,
            "page": page, "page_size": page_size, "table_missing": False}


@router.get("/filter-options")
def ps_filter_options(user: dict = Depends(get_current_user)):
    if not _table_ready():
        return {"brands": [], "categories": [], "ship_types": [], "table_missing": True}

    def _distinct(col: str) -> List[str]:
        rows = fetch_all(
            f"SELECT DISTINCT `{col}` AS v FROM {TABLE} "
            f"WHERE `{col}` IS NOT NULL AND `{col}`<>'' ORDER BY `{col}`"
        )
        return [str(r["v"]) for r in rows]

    return {"brands": _distinct("brand"), "categories": _distinct("category"),
            "ship_types": _distinct("ship_type"), "table_missing": False}


# ---------------------------------------------------------------------------
# Excel 模板
# ---------------------------------------------------------------------------
def _write_header(ws) -> None:
    from openpyxl.utils import get_column_letter

    ws.append([c[0] for c in IMPORT_COLUMNS])
    widths = {
        "装柜时间": 12, "集装箱编号": 16, "品牌": 12, "品类": 14, "CAT.": 12,
        "国标码": 14, "品名": 30, "数量": 10, "首次到仓时间": 14, "发货类型": 12,
        "零售价": 12, "金额": 14, "实际到仓时间": 14, "运输周期": 10,
        "预计到货月份": 14, "满足销售的季度": 14, "备注": 24,
    }
    for i, (cn, _f, _t) in enumerate(IMPORT_COLUMNS, start=1):
        ws.column_dimensions[get_column_letter(i)].width = widths.get(cn, 14)


@router.get("/template")
def ps_template(user: dict = Depends(get_current_user)):
    try:
        from openpyxl import Workbook
        from openpyxl.utils import get_column_letter
    except ImportError:
        raise HTTPException(status_code=500, detail="openpyxl 未安装，无法生成模板")
    wb = Workbook()
    ws = wb.active
    ws.title = "商品发货明细"
    _write_header(ws)
    # 示例行（仅供格式参考，导入前请删除）
    sample = [
        "2026-11-20", "CONT1234567", "MUJI", "鞋类", "SHOES", "6901234567890",
        "示例商品 A", 120, "2026-11-25", "补货", 99.0, 11880.0, "2027-01-05",
        60, "2027-02", "Q1", "示例行，导入前请删除",
    ]
    ws.append(sample)
    # 日期/编码列设为文本，防止 Excel 自动转换
    text_cols = [1, 2, 6, 9, 13]
    for col in text_cols:
        for row_idx in range(2, ws.max_row + 1):
            ws.cell(row=row_idx, column=col).number_format = "@"
    # 冻结首行
    ws.freeze_panes = "A2"
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="OTB_product_shipment_template.xlsx"'},
    )


# ---------------------------------------------------------------------------
# Excel 导入（自然键增量 upsert）
# ---------------------------------------------------------------------------
@router.post("/import")
async def ps_import(file: UploadFile = File(...), user: dict = Depends(get_current_user)):
    if not _table_ready():
        raise HTTPException(status_code=400, detail="商品发货表尚未创建，请先执行 deploy/sql/bidb_otb_product_shipment.sql")
    operator = _user(user)
    content = await file.read()
    try:
        from openpyxl import load_workbook

        wb = load_workbook(io.BytesIO(content), data_only=True)
        ws = wb.active
        raw_headers = [c.value for c in ws[1]]
        rows = list(ws.iter_rows(min_row=2, values_only=True))
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=f"文件解析失败：{exc}")

    field_by_col: List[Optional[str]] = [_ALIASES.get(_canon_header(h)) for h in raw_headers]
    if "container_no" not in field_by_col and "product_name" not in field_by_col:
        raise HTTPException(status_code=400, detail="表头无法识别，请使用「下载模板」中的列名（至少含 集装箱编号 或 品名）")

    inserted = updated = skipped = 0
    errors: List[str] = []
    for idx, values in enumerate(rows, start=2):
        payload: Dict[str, Any] = {}
        for i, field in enumerate(field_by_col):
            if not field or i >= len(values):
                continue
            raw = values[i]
            if field in ("load_date", "first_arrival_date", "actual_arrival_date"):
                payload[field] = _to_date(raw)
            elif field in ("qty", "retail_price", "amount"):
                payload[field] = _fnum(raw)
            elif field == "transport_cycle":
                fv = _fnum(raw)
                payload[field] = int(fv) if fv is not None else None
            else:
                payload[field] = _s(raw)
        # 空行跳过
        if not any((v != "" and v is not None) for v in payload.values()):
            continue
        container_no = _s(payload.get("container_no"))
        product_name = _s(payload.get("product_name"))
        if not (container_no or product_name):
            skipped += 1
            continue
        try:
            exist = None
            if container_no and product_name and payload.get("load_date"):
                exist = fetch_one(
                    f"SELECT id FROM {TABLE} WHERE container_no=%s AND COALESCE(national_code,'')=%s "
                    f"AND load_date=%s AND product_name=%s LIMIT 1",
                    (container_no, _s(payload.get("national_code")), payload.get("load_date"), product_name),
                )
            if exist:
                sets = ", ".join(f"`{k}`=%s" for k in payload.keys())
                execute(
                    f"UPDATE {TABLE} SET {sets}, updated_by=%s, updated_time=NOW() WHERE id=%s",
                    tuple(payload.values()) + (operator, int(exist["id"])),
                )
                updated += 1
            else:
                cols = list(payload.keys()) + ["created_by", "created_time"]
                ph = ", ".join(["%s"] * len(payload)) + ", %s, NOW()"
                db_insert(
                    f"INSERT INTO {TABLE} ({', '.join(f'`{c}`' for c in cols)}) VALUES ({ph})",
                    tuple(payload.values()) + (operator,),
                )
                inserted += 1
        except Exception as exc:  # noqa: BLE001
            errors.append(f"第 {idx} 行（{container_no or product_name}）：{exc}")

    return {"ok": True, "inserted": inserted, "updated": updated,
            "skipped": skipped, "errors": errors[:20]}


# ---------------------------------------------------------------------------
# 导出
# ---------------------------------------------------------------------------
@router.get("/export")
def ps_export(
    brand: str = Query(""),
    category: str = Query(""),
    ship_type: str = Query(""),
    load_start: str = Query(""),
    load_end: str = Query(""),
    user: dict = Depends(get_current_user),
):
    if not _table_ready():
        raise HTTPException(status_code=400, detail="商品发货表尚未创建，请先执行建表脚本")
    try:
        from openpyxl import Workbook
    except ImportError:
        raise HTTPException(status_code=500, detail="openpyxl 未安装，无法导出")
    where, params = _build_where(brand, category, ship_type, load_start, load_end)
    rows = fetch_all(
        f"SELECT {SELECT_COLS} FROM {TABLE} WHERE {where} ORDER BY load_date DESC, id DESC",
        params,
    )
    wb = Workbook()
    ws = wb.active
    ws.title = "商品发货明细"
    _write_header(ws)
    keys = [c[1] for c in IMPORT_COLUMNS]
    for r in rows:
        out = _out(r)
        ws.append([out.get(k) for k in keys])
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="OTB_product_shipment_export.xlsx"'},
    )
