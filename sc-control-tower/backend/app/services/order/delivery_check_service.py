# -*- coding: utf-8 -*-
"""
配送检查服务（Delivery Check）
==============================
业务流程：
  1. 选择机构号（mdmbasedb.shop.shopid，即“机构”）
  2. 选择该机构下的存货地（mdmbasedb.place.placeid）
  3. 导入订单明细（商品编码/条码 + 订单数量）
  4. 按「机构号 + 存货地 + 商品」自动带出可用库存

可用库存口径（与“库存报表”INVENTORY_SQL 的 avail_stock 保持一致，按存货地维度）：
    avail_stock = 当前库存(current) - 预期出库(exp_out) - 预期批发(exp_wholesale)

数据来源：
  - 机构：mdmbasedb.shop（dbsplitcode='1'）
  - 存货地：mdmbasedb.place（dbsplitcode='1'，按 shopid 取）
  - 当前库存：imsdb.shopstock（entid='1'，按 shopid + placeid + gdid）
  - 预期出入/批发：imsdb.expectinventory（entid='1'，同维度）
  - 商品：sync_mdmdb.goods（dbsplitcode='1'）

本模块只读，不做任何写库操作。
"""
import io
from typing import Any, Dict, List, Optional, Tuple

from app.core import database as db

# 商品表与库存表
T_SHOP = "mdmbasedb.shop"
T_PLACE = "mdmbasedb.place"
T_STOCK = "imsdb.shopstock"
T_EXP = "imsdb.expectinventory"
T_GOODS = "sync_mdmdb.goods"

ENT_ID = "1"

# Excel 表头别名（归一化后匹配）
_HEADER_GOODS = {
    "商品编码", "商品编号", "商品代码", "商品", "货号", "编码",
    "gdid", "goodsno", "goods_id", "goods", "item", "itemcode", "sku",
}
_HEADER_BARCODE = {
    "条码", "商品条码", "条形码", "国际条码", "barcode", "gdbarcode", "ean", "upc",
}
_HEADER_QTY = {
    "订单数量", "订购数量", "数量", "订货数量", "需求数量",
    "qty", "quantity", "orderqty", "order_qty", "qtyordered",
}


# ---------------------------------------------------------------------------
# 通用工具
# ---------------------------------------------------------------------------
def _s(v: Any) -> str:
    return "" if v is None else str(v).strip()


def _to_float(v: Any) -> float:
    if v is None or v == "":
        return 0.0
    try:
        return float(str(v).replace(",", "").strip())
    except (TypeError, ValueError):
        return 0.0


def _chunks(seq: List[str], size: int = 500):
    for i in range(0, len(seq), size):
        yield seq[i:i + size]


# ---------------------------------------------------------------------------
# 机构 / 存货地
# ---------------------------------------------------------------------------
def list_shops(keyword: Optional[str] = None, limit: int = 300) -> List[Dict[str, Any]]:
    """机构列表（供下拉选择）。配送中心(SHOPTYPE=22)排在前。"""
    where = ["dbsplitcode = '1'"]
    args: List[Any] = []
    kw = _s(keyword)
    if kw:
        where.append("(shopid LIKE %s OR shopname LIKE %s OR shoplname LIKE %s)")
        like = f"%{kw}%"
        args += [like, like, like]
    sql = f"""
        SELECT shopid, shopname, shoplname, shoptype
        FROM {T_SHOP}
        WHERE {' AND '.join(where)}
        ORDER BY (CASE WHEN IFNULL(shoptype,0) = 22 THEN 0 ELSE 1 END), shopid
        LIMIT {int(limit)}
    """
    rows = db.fetch_all(sql, tuple(args))
    return [
        {
            "shopid": _s(r.get("shopid")),
            "shopname": _s(r.get("shopname")) or _s(r.get("shoplname")),
            "shoptype": r.get("shoptype"),
        }
        for r in rows
    ]


def list_places(shopid: str) -> List[Dict[str, Any]]:
    """指定机构下的存货地列表（placeid 去重）。"""
    sid = _s(shopid)
    if not sid:
        return []
    rows = db.fetch_all(
        f"""
        SELECT placeid, placename
        FROM {T_PLACE}
        WHERE dbsplitcode = '1' AND shopid = %s
        GROUP BY placeid, placename
        ORDER BY placeid
        """,
        (sid,),
    )
    return [
        {"placeid": _s(r.get("placeid")), "placename": _s(r.get("placename"))}
        for r in rows
    ]


# ---------------------------------------------------------------------------
# 商品解析（编码或条码 -> 商品）
# ---------------------------------------------------------------------------
def _resolve_goods(codes: List[str]) -> Tuple[Dict[str, Dict[str, Any]], Dict[str, Dict[str, Any]]]:
    """按商品编码(gdid) 或 条码(gdbarcode) 批量解析。

    返回 (by_gdid, by_barcode)。
    """
    by_gdid: Dict[str, Dict[str, Any]] = {}
    by_barcode: Dict[str, Dict[str, Any]] = {}
    codes = [c for c in dict.fromkeys(codes) if c]
    if not codes:
        return by_gdid, by_barcode
    for chunk in _chunks(codes):
        ph = ",".join(["%s"] * len(chunk))
        rows = db.fetch_all(
            f"""
            SELECT gdid, gdbarcode, gdname, goodsspec, size, unitname, brandid, catid
            FROM {T_GOODS}
            WHERE dbsplitcode = '1' AND (gdid IN ({ph}) OR gdbarcode IN ({ph}))
            """,
            tuple(chunk) + tuple(chunk),
        )
        for r in rows:
            item = {
                "gdid": _s(r.get("gdid")),
                "gdbarcode": _s(r.get("gdbarcode")),
                "gdname": _s(r.get("gdname")),
                "goodsspec": _s(r.get("goodsspec")),
                "size": _s(r.get("size")),
                "unitname": _s(r.get("unitname")),
                "brandid": _s(r.get("brandid")),
                "catid": _s(r.get("catid")),
            }
            if item["gdid"]:
                by_gdid[item["gdid"]] = item
            if item["gdbarcode"]:
                by_barcode[item["gdbarcode"]] = item
    return by_gdid, by_barcode


# ---------------------------------------------------------------------------
# 可用库存（按 机构 + 存货地 + 商品）
# ---------------------------------------------------------------------------
def _stock_map(shopid: str, placeid: str, gdids: List[str]) -> Dict[str, Dict[str, float]]:
    """返回 {gdid: {current, exp_out, avail}}。

    口径（取“库存查询”报表同一数据源，落在所选存货地）：
      current   = 该存货地当前库存（imsdb.shopstock.qty）
      exp_out   = 预期出库（配送 + 批发）＝配送出库字段之和 + 批发 outsale（带符号，通常为负）
      avail     = 库存 + 预期出库（带符号，保证 ≤ 库存）
    """
    out: Dict[str, Dict[str, float]] = {}
    gdids = [g for g in dict.fromkeys(gdids) if g]
    if not gdids:
        return out
    for chunk in _chunks(gdids):
        ph = ",".join(["%s"] * len(chunk))
        stock_rows = db.fetch_all(
            f"""
            SELECT gdid, SUM(IFNULL(qty,0)) AS qty
            FROM {T_STOCK}
            WHERE entid = %s AND shopid = %s AND placeid = %s AND gdid IN ({ph})
            GROUP BY gdid
            """,
            (ENT_ID, shopid, placeid, *chunk),
        )
        exp_rows = db.fetch_all(
            f"""
            SELECT gdid,
                SUM(IFNULL(outretnote,0) + IFNULL(outrationnote,0)
                    + IFNULL(outtrannote,0) + IFNULL(outother,0)) AS exp_out,
                SUM(CASE WHEN outsale > 0 THEN 0
                         WHEN placeid = '999999' THEN 0
                         ELSE IFNULL(outsale,0) END) AS exp_wholesale
            FROM {T_EXP}
            WHERE entid = %s AND shopid = %s AND placeid = %s AND gdid IN ({ph})
            GROUP BY gdid
            """,
            (ENT_ID, shopid, placeid, *chunk),
        )
        for r in stock_rows:
            g = _s(r.get("gdid"))
            cur = _to_float(r.get("qty"))
            out.setdefault(g, {"current": 0.0, "exp_out": 0.0, "exp_wholesale": 0.0})
            out[g]["current"] = cur
        for r in exp_rows:
            g = _s(r.get("gdid"))
            out.setdefault(g, {"current": 0.0, "exp_out": 0.0, "exp_wholesale": 0.0})
            out[g]["exp_out"] = _to_float(r.get("exp_out"))
            out[g]["exp_wholesale"] = _to_float(r.get("exp_wholesale"))
    for g, d in out.items():
        # 预期出库（配送+批发）= 配送出库 + 批发（带符号）
        exp_out_total = d["exp_out"] + d.get("exp_wholesale", 0.0)
        d["exp_out"] = exp_out_total
        # 可用库存 = 库存 + 预期出库（带符号），因此不会超过该存货地库存
        d["avail"] = d["current"] + exp_out_total
    return out


# ---------------------------------------------------------------------------
# 检查
# ---------------------------------------------------------------------------
def check(shopid: str, placeid: str, items: List[Dict[str, Any]]) -> Dict[str, Any]:
    """按机构号 + 存货地 + 导入明细带出可用库存。

    items: [{"code": 商品编码或条码, "qty": 订单数量}, ...]
    返回:
      rows: 有商品匹配的明细行（保持导入顺序，同商品合并数量）
      unmatched: 未匹配到商品的编码
      item_count / total_qty / short_count
    """
    sid = _s(shopid)
    pid = _s(placeid)
    if not sid or not pid:
        return {"rows": [], "unmatched": [], "item_count": 0, "total_qty": 0.0,
                "short_count": 0, "error": "请选择机构号和存货地"}

    # 归一化导入项
    norm: List[Tuple[str, float]] = []
    for it in items or []:
        code = _s(it.get("code"))
        if not code:
            continue
        norm.append((code, _to_float(it.get("qty"))))
    if not norm:
        return {"rows": [], "unmatched": [], "item_count": 0, "total_qty": 0.0,
                "short_count": 0, "error": "没有可检查的明细"}

    by_gdid, by_barcode = _resolve_goods([c for c, _ in norm])

    # 归并到 gdid，保持导入顺序
    order: List[str] = []
    qty_map: Dict[str, float] = {}
    unmatched: List[str] = []
    seen_unmatched = set()
    for code, qty in norm:
        g = by_gdid.get(code) or by_barcode.get(code)
        if not g:
            if code not in seen_unmatched:
                seen_unmatched.add(code)
                unmatched.append(code)
            continue
        gdid = g["gdid"]
        if gdid not in qty_map:
            qty_map[gdid] = 0.0
            order.append(gdid)
        qty_map[gdid] += qty

    stock = _stock_map(sid, pid, order)

    rows: List[Dict[str, Any]] = []
    short_count = 0
    total_qty = 0.0
    for gdid in order:
        g = by_gdid.get(gdid) or by_barcode.get(gdid) or {}
        q = round(qty_map.get(gdid, 0.0), 3)
        st = stock.get(gdid, {"current": 0.0, "exp_out": 0.0, "avail": 0.0})
        avail = round(st.get("avail", 0.0), 3)
        short_qty = round(max(q - avail, 0.0), 3)
        if short_qty > 0:
            status = "short"
            short_count += 1
        else:
            status = "ok"
        total_qty += q
        rows.append({
            "gdid": gdid,
            "gdbarcode": g.get("gdbarcode", ""),
            "gdname": g.get("gdname", ""),
            "goodsspec": g.get("goodsspec", ""),
            "size": g.get("size", ""),
            "unitname": g.get("unitname", ""),
            "brandid": g.get("brandid", ""),
            "catid": g.get("catid", ""),
            "order_qty": q,
            "current_stock": round(st.get("current", 0.0), 3),   # 库存
            "exp_out": round(st.get("exp_out", 0.0), 3),          # 预期出库（配送+批发）
            "avail_stock": avail,                                 # 可用库存 = 库存 + 预期出库
            "short_qty": short_qty,
            "status": status,
        })

    return {
        "rows": rows,
        "unmatched": unmatched,
        "item_count": len(rows),
        "total_qty": round(total_qty, 3),
        "short_count": short_count,
    }


# ---------------------------------------------------------------------------
# Excel 解析
# ---------------------------------------------------------------------------
def _norm_header(v: Any) -> str:
    s = _s(v).lower()
    return "".join(ch for ch in s if not ch.isspace())


def _find_header_row(rows: List[Tuple[Any, ...]]) -> int:
    hints = _HEADER_GOODS | _HEADER_BARCODE | _HEADER_QTY
    for i, row in enumerate(rows[:8]):
        norms = {_norm_header(c) for c in row}
        if len(norms & hints) >= 1 and (norms & _HEADER_QTY):
            return i
    # 兜底：返回第一行
    return 0


def parse_excel(file_bytes: bytes) -> Tuple[List[Dict[str, Any]], List[str], int]:
    """解析 Excel，返回 (明细项列表, 错误列表, sheet 数)。

    明细项：{"code": 商品编码或条码, "qty": 数量, "row": 行号, "sheet": 表名}
    支持：商品编码列（编码/条码任一） + 订单数量列；也支持“商品编码 + 条码”两列并存。
    """
    from openpyxl import load_workbook

    errors: List[str] = []
    try:
        wb = load_workbook(io.BytesIO(file_bytes), data_only=True, read_only=True)
    except Exception as e:  # noqa: BLE001
        return [], [f"无法读取 Excel 文件：{e}"], 0

    items: List[Dict[str, Any]] = []
    sheet_count = 0
    for ws in wb.worksheets:
        if ws.sheet_state != "visible":
            continue
        sheet_count += 1
        title = ws.title
        prefix = f"[{title}] "
        try:
            rows = list(ws.iter_rows(values_only=True))
        except Exception as e:  # noqa: BLE001
            errors.append(f"{prefix}无法读取工作表：{e}")
            continue
        if not rows:
            continue

        h = _find_header_row(rows)
        headers = [_norm_header(c) for c in rows[h]]

        idx_goods = idx_barcode = idx_qty = None
        for i, hd in enumerate(headers):
            if idx_qty is None and hd in _HEADER_QTY:
                idx_qty = i
            elif idx_goods is None and hd in _HEADER_GOODS:
                idx_goods = i
            elif idx_barcode is None and hd in _HEADER_BARCODE:
                idx_barcode = i
        # “商品”列若写成“商品条码”，会被归入条码；编码列缺失时用条码列兜底
        if idx_goods is None and idx_barcode is not None:
            idx_goods = idx_barcode
            idx_barcode = None
        if idx_qty is None or (idx_goods is None and idx_barcode is None):
            errors.append(f"{prefix}未找到“商品编码/条码”或“订单数量”列，已跳过该表")
            continue

        for ri, row in enumerate(rows[h + 1:], start=h + 2):
            cells = list(row)
            def cell(i):
                return cells[i] if i is not None and i < len(cells) else None
            code = _s(cell(idx_goods))
            if not code and idx_barcode is not None:
                code = _s(cell(idx_barcode))
            qty_raw = cell(idx_qty)
            if not code and (qty_raw is None or _s(qty_raw) == ""):
                continue  # 整行为空
            if not code:
                errors.append(f"{prefix}第{ri}行：商品编码为空，已跳过")
                continue
            qty = _to_float(qty_raw)
            items.append({"code": code, "qty": qty, "row": ri, "sheet": title})

    return items, errors, sheet_count
