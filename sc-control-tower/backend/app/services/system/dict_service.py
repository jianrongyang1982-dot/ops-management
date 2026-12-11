"""
字典数据服务：货主/品牌/货代/船公司/仓库/起运港/目的港 下拉
统一返回 {value, label}，value 存库（fieldvalue / 品牌 note）
品牌 value 用 note（MMS/DZL/XB），note 为空时回退 brandname，保证保存后仍是原来的品牌简称而非数字编码
label 支持中英文：中文用 lookup（中文名），英文用 fieldvalue（code，拉丁字母标识）
货主与品牌属于跨页面公共字典，get_common_dicts() 一次返回，供新页面统一复用。
"""
from typing import List, Dict
import time
import logging

from app.core.database import fetch_all
from app.core.ports import port_display_name
from app.schemas import DictItem

logger = logging.getLogger(__name__)

# 字典缓存（5分钟），避免频繁查库。key 带语言后缀区分中英文
_cache: Dict[str, tuple] = {}
CACHE_TTL = 300


def _is_en(lang: str) -> bool:
    return bool(lang) and lang.lower().startswith("en")


def _cached(key: str, lang: str, loader) -> List[DictItem]:
    cache_key = f"{key}:{'en' if _is_en(lang) else 'zh'}"
    now = time.time()
    if cache_key in _cache and now - _cache[cache_key][0] < CACHE_TTL:
        return _cache[cache_key][1]
    try:
        data = loader()
        _cache[cache_key] = (now, data)
        return data
    except Exception as e:
        logger.exception("加载字典 %s 失败", cache_key)
        if cache_key in _cache:
            return _cache[cache_key][1]
        raise


def _label(code, name, lang: str) -> str:
    """中文显示中文名，英文显示 code（拉丁字母标识）"""
    code_s = str(code)
    if _is_en(lang):
        return code_s
    return str(name or code_s)


def _label_with_code(code, name, lang: str) -> str:
    """label 带上代码，便于下拉框按英文代码/简称检索

    中文：`达飞 (CMDU)`、`宁波港 (CNNGB)`；英文：`CMDU`、`CNNGB`
    名称与代码相同时不重复拼接。
    """
    code_s = str(code or "").strip()
    if _is_en(lang):
        return code_s
    name_s = str(name or "").strip()
    if not code_s:
        return name_s
    if not name_s or name_s.upper() == code_s.upper():
        return code_s
    return f"{name_s} ({code_s})"


def get_owners(lang: str = "zh-CN") -> List[DictItem]:
    """货主字典：value 用 ownerid，label 用 ownername（英文名称，中英文一致）"""
    def load():
        rows = fetch_all(
            "SELECT ownerid AS Owner_ID, ownername AS Owner_Name "
            "FROM iscemdmdb.bmowner ORDER BY ownerid"
        )
        return [
            DictItem(
                value=str(r["Owner_ID"]).strip(),
                label=str(r.get("Owner_Name") or r["Owner_ID"]).strip(),
            )
            for r in rows
            if r.get("Owner_ID")
        ]
    return _cached("owners", lang, load)


def get_common_dicts(lang: str = "zh-CN") -> Dict[str, List[DictItem]]:
    """跨页面公共字典：货主 + 品牌，新页面统一从这里加载"""
    return {
        "owners": get_owners(lang),
        "brands": get_brands(lang),
    }


def get_brands(lang: str = "zh-CN") -> List[DictItem]:
    # value 存品牌简称 note（MMS/DZL/XB），note 为空回退 brandname；
    # label 显示品牌名（MUMUSO 等英文商标，中英文一致）
    def load():
        rows = fetch_all(
            "SELECT brandid, brandname, note FROM mdmbasedb.brand "
            "WHERE dbsplitcode=1 ORDER BY brandid"
        )
        items = []
        for r in rows:
            note = str(r["note"]).strip() if r.get("note") else ""
            value = note or str(r["brandname"] or r["brandid"]).strip()
            label = str(r["brandname"] or value)
            items.append(DictItem(value=value, label=label))
        return items
    return _cached("brands", lang, load)


def get_forwarders(lang: str = "zh-CN") -> List[DictItem]:
    """货代：value 存代码；label 带代码（`亦邦 (YB)`），支持中文名与英文代码检索"""
    def load():
        rows = fetch_all(
            "SELECT fieldvalue AS code, lookup AS name FROM glsdb.lookupitem "
            "WHERE locale='zh-CN' AND lookupid='FORWARD'"
        )
        return [
            DictItem(value=str(r["code"]), label=_label_with_code(r["code"], r["name"], lang))
            for r in rows
        ]
    return _cached("forwarders", lang, load)


def get_ship_companies(lang: str = "zh-CN") -> List[DictItem]:
    """船公司：value 存飞驼 carrierCode；label 带代码，支持英文/代码检索"""
    def load():
        rows = fetch_all(
            "SELECT fieldvalue AS code, lookup AS name FROM glsdb.lookupitem "
            "WHERE locale='zh-CN' AND lookupid='FEITUOCARRIERCODE'"
        )
        return [
            DictItem(value=str(r["code"]), label=_label_with_code(r["code"], r["name"], lang))
            for r in rows
        ]
    return _cached("ship_co", lang, load)


def get_warehouses(lang: str = "zh-CN") -> List[DictItem]:
    def load():
        rows = fetch_all(
            "SELECT fieldvalue AS code FROM glsdb.lookupitem "
            "WHERE locale='zh-CN' AND lookupid='WH'"
        )
        # 仓库 code（YIWU/SHANGHAI）本身为英文标识，中英文一致
        return [DictItem(value=str(r["code"]), label=str(r["code"])) for r in rows]
    return _cached("warehouses", lang, load)


def get_ports(kind: str, lang: str = "zh-CN") -> List[DictItem]:
    """起运港/目的港字典

    - value 存飞驼港区代码（CNSHA/CNNGB...），与数据库 `pol`/`pod` 一致
    - 起运港 label 用**英文城市名 + 代码**（`NINGBO (CNNGB)`），既符合用户阅读习惯，
      又能直接输入 `cnngb` / `ningbo` 检索；未收录的城市回退中文名 + 代码
    """
    lookupid = "FEITUOPORTCODE" if kind == "pol" else "DestPORTCODE"

    def load():
        rows = fetch_all(
            "SELECT fieldvalue AS code, lookup AS name FROM glsdb.lookupitem "
            "WHERE locale='zh-CN' AND lookupid=%s",
            (lookupid,),
        )
        if kind != "pol":
            return [DictItem(value=str(r["code"]), label=_label(r["code"], r["name"], lang)) for r in rows]
        items = []
        for r in rows:
            code = str(r["code"] or "").strip()
            en_name = port_display_name(code)
            # port_display_name 未收录时原样返回代码，此时用中文名兜底
            display = en_name if en_name and en_name.upper() != code.upper() else str(r["name"] or code)
            items.append(DictItem(value=code, label=_label_with_code(code, display, lang)))
        return items
    return _cached(f"ports_{kind}", lang, load)


def get_cargotypes(lang: str = "zh-CN") -> List[DictItem]:
    """货物类型：与每周更新 Excel 的「商品/非商」列一致，0=非商(非商品)、1=商品"""
    if _is_en(lang):
        return [DictItem(value="0", label="Non-product"), DictItem(value="1", label="Product")]
    return [DictItem(value="0", label="非商品"), DictItem(value="1", label="商品")]
