"""
Excel 导入服务 - 支持一个工作簿的多个 sheet 页一起导入。

列结构（按「在途整柜每周更新」Excel，A:O 共 15 列）：
    SN / Brand / WH / Forwarder / BL / SHIP CO / SHIP NAME / CONTAINER NO. /
    POL / POD / Load date / ETA / period(海运周期) / 商品/非商 / Remark

- 兼容旧 14 列模板（没有「商品/非商」列，Remark 在 N 列）：按表头文字识别，识别不到再按位置兜底。
- period 为公式列，由系统计算（不入库时用不到）。
- N 列「商品/非商」→ cargotype，口径为 **0=非商(非商品)、1=商品**；
  无该列时按备注含 shopfitting 判定为非商(0)。
- container_no / brand 为空拒绝；日期为 Excel 序列号时转换。
- 同一个 BL + 集装箱号 + 品牌再次导入时，只覆盖 cargotype（见 import_records）。
"""
import io
import logging
import re
from datetime import datetime, date
from typing import Dict, List, Tuple, Any, Optional

from app.core.ports import to_port_code

from openpyxl import load_workbook

from app.services.inventory import container_service

logger = logging.getLogger(__name__)

# 新 Excel 的列顺序（15 列），作为表头文字识别失败时的位置兜底
HEADERS = [
    "sn", "brand", "wh", "forwarder", "bl", "ship_co", "ship_name",
    "container_no", "pol", "pod", "load_date", "eta", "period",
    "cargotype", "remark",
]

# 表头文字 -> 字段（归一化后比对，兼容中英文、大小写、点号/空格差异）
HEADER_ALIASES = {
    "sn": "sn", "序号": "sn", "no": "sn",
    "brand": "brand", "品牌": "brand",
    "wh": "wh", "warehouse": "wh", "仓库": "wh",
    "forwarder": "forwarder", "货代": "forwarder",
    "bl": "bl", "b/l": "bl", "blno": "bl", "提单号": "bl",
    "shipco": "ship_co", "shipcompany": "ship_co", "船公司": "ship_co",
    "shipname": "ship_name", "船名": "ship_name",
    "containerno": "container_no", "集装箱号": "container_no", "柜号": "container_no",
    "pol": "pol", "起运港": "pol",
    "pod": "pod", "目的港": "pod",
    "loaddate": "load_date", "装货日期": "load_date", "装船日期": "load_date",
    "eta": "eta", "预计到港": "eta", "预计到达": "eta",
    "period": "period", "海运周期": "period", "周期": "period",
    "cargotype": "cargotype", "商品/非商": "cargotype", "商品/非商品": "cargotype",
    "货物类型": "cargotype", "cargo": "cargotype",
    "remark": "remark", "备注": "remark",
}
# 用于判断某行是否为表头行
_HEADER_HINTS = {"sn", "brand", "containerno", "bl", "商品/非商", "remark"}


def _cell_value(v) -> Any:
    if v is None:
        return None
    if isinstance(v, str):
        return v.strip()
    return v


def _norm_header(v) -> str:
    """表头归一化：小写、去空白与常见标点（保留中文与斜杠语义）"""
    s = str(v or "").strip().lower()
    s = re.sub(r"[\s._\-()（）]+", "", s)
    return s


def _to_datetime(v) -> Any:
    if v is None or v == "":
        return None
    if isinstance(v, datetime):
        return v
    if isinstance(v, date):
        return datetime(v.year, v.month, v.day)
    if isinstance(v, (int, float)):
        # Excel 日期序列号（K/L 列实测为 46275 这类数值）
        try:
            from openpyxl.utils.datetime import from_excel
            return from_excel(v)
        except Exception:
            return None
    s = str(v).strip()
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%m/%d/%y", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    return None


def _to_cargotype(v) -> Optional[int]:
    """「商品/非商」列 -> cargotype：0=非商(非商品)、1=商品"""
    if v is None or v == "":
        return None
    if isinstance(v, bool):
        return 1 if v else 0
    if isinstance(v, (int, float)):
        n = int(v)
        return n if n in (0, 1) else None
    s = str(v).strip().lower()
    if s in ("1", "商品", "product", "goods", "y", "yes", "true"):
        return 1
    if s in ("0", "非商", "非商品", "non-product", "nonproduct", "shopfitting", "n", "no", "false"):
        return 0
    return None


def _to_code(v) -> Optional[str]:
    """BL / 集装箱号等编码列：数值型（含 Excel 的 float）统一转字符串，避免去重键类型不一致"""
    if v is None or v == "":
        return None
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v).strip()


def _column_keys(header_cells: List[Any]) -> List[Optional[str]]:
    """按表头文字识别列；识别不到的列按位置兜底"""
    keys: List[Optional[str]] = []
    for i, raw in enumerate(header_cells):
        key = HEADER_ALIASES.get(_norm_header(raw))
        if key is None and i < len(HEADERS):
            key = HEADERS[i]
        keys.append(key)
    return keys


def _find_header_row(rows: List[Tuple[Any, ...]]) -> int:
    """在前 5 行内找表头行；找不到则按第 1 行是表头的约定"""
    for i, row in enumerate(rows[:5]):
        norms = {_norm_header(_cell_value(c)) for c in row}
        if len(norms & _HEADER_HINTS) >= 2:
            return i
    return 0


def parse_excel(file_bytes: bytes) -> Tuple[List[Dict[str, Any]], List[str], int]:
    """解析 Excel 全部（可见）sheet 页，返回 (有效行数据列表, 错误列表, sheet 数)"""
    errors: List[str] = []
    try:
        wb = load_workbook(io.BytesIO(file_bytes), data_only=True, read_only=True)
    except Exception as e:
        return [], [f"无法读取 Excel 文件：{e}"], 0

    records: List[Dict[str, Any]] = []
    sheet_count = 0
    for ws in wb.worksheets:
        if ws.sheet_state != "visible":
            continue
        sheet_count += 1
        sheet = ws.title
        prefix = f"[{sheet}] "
        try:
            rows = list(ws.iter_rows(values_only=True))
        except Exception as e:
            errors.append(f"{prefix}无法读取 sheet：{e}")
            continue
        if not rows:
            continue

        h = _find_header_row(rows)
        keys = _column_keys([_cell_value(c) for c in rows[h]])
        for idx, row in enumerate(rows[h + 1:], start=h + 2):
            cells = [_cell_value(c) for c in row]
            if not any(c is not None and c != "" for c in cells):
                continue
            rec: Dict[str, Any] = {}
            for i, key in enumerate(keys):
                if key and i < len(cells) and cells[i] is not None and cells[i] != "":
                    rec[key] = cells[i]

            # 必填校验
            container_no = _to_code(rec.get("container_no"))
            brand = _to_code(rec.get("brand"))
            if not container_no:
                errors.append(f"{prefix}第{idx}行：集装箱号为空，已跳过")
                continue
            if not brand:
                errors.append(f"{prefix}第{idx}行：品牌为空，已跳过")
                continue
            # 编码列统一转大写：集装箱号 / 提单号 / 船公司(carrierCode)
            rec["container_no"] = container_no.upper()
            rec["brand"] = brand
            for key in ("wh", "forwarder", "bl", "ship_co", "ship_name", "pol", "pod", "remark"):
                if key in ("bl", "ship_co"):
                    code = _to_code(rec.get(key))
                    rec[key] = code.upper() if code else None
                elif rec.get(key) is not None:
                    rec[key] = str(rec[key]).strip()
            # 起运港统一存港区代码（Excel 里写 NINGBO / Shenzhen 也转成 CNNGB / CNSHK）
            if rec.get("pol"):
                rec["pol"] = to_port_code(rec["pol"])
            try:
                rec["sn"] = int(rec["sn"]) if rec.get("sn") is not None else None
            except (ValueError, TypeError):
                rec["sn"] = None

            # 货物类型：0=非商(非商品)、1=商品；显式列优先，备注兜底
            cargotype = _to_cargotype(rec.get("cargotype"))
            if cargotype is None and "shopfitting" in str(rec.get("remark") or "").lower():
                cargotype = 0
            rec["cargotype"] = cargotype

            rec["load_date"] = _to_datetime(rec.get("load_date"))
            rec["eta"] = _to_datetime(rec.get("eta"))
            rec.pop("period", None)  # 公式列，由系统计算

            rec = {k: v for k, v in rec.items() if v is not None}
            rec["_sheet"] = sheet  # 仅用于错误定位，不入库（FIELD_MAP 未登记）
            records.append(rec)
    return records, errors, sheet_count


def import_records(records: List[Dict[str, Any]], creator: str, sheets: int = 0) -> Dict[str, Any]:
    """执行导入。

    同一个 BL + 集装箱号 + 品牌再次导入时，**只覆盖 cargotype**（其它字段与审计字段均不动）；
    没有新 cargotype 或值未变化的重复行按原有逻辑跳过。
    """
    imported = 0
    skipped = 0
    updated_cargotype = 0
    errors: List[str] = []
    for rec in records:
        prefix = f"[{rec['_sheet']}] " if rec.get("_sheet") else ""
        try:
            dup = container_service.find_duplicate(
                rec["brand"], rec.get("bl"), rec["container_no"]
            )
            if dup:
                new_type = rec.get("cargotype")
                old_type = dup.get("cargotype")
                old_type = int(old_type) if old_type is not None else None
                if new_type is None or old_type == new_type:
                    skipped += 1
                elif container_service.update_cargotype_only(dup["id"], new_type):
                    updated_cargotype += 1
                else:
                    skipped += 1
                continue
            container_service.create_container(rec, creator)
            imported += 1
        except Exception as e:
            errors.append(prefix + f"{rec.get('container_no')}: {e}")
            logger.exception("导入失败")
    return {
        "total_rows": len(records),
        "imported": imported,
        "skipped_duplicate": skipped,
        "skipped_invalid": len(errors),
        "updated_cargotype": updated_cargotype,
        "sheets": sheets,
        "errors": errors,
    }
