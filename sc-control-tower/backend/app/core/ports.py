"""
港口代码映射（飞驼 UN/LOCODE）

- 数据库 `pol` 存的是**港区代码**（CNSHA / CNNGB / CNSHK ...，与飞驼接口一致）
- 页面展示给用户时用**城市英文名**（NINGBO / Shenzhen ...）
- 飞驼按柜号查询需要 portCode，若库里存的是城市名则用 CITY_TO_PORT_CODE 反查

新增港口时只改 PORT_CODE_NAMES 一处即可，其它地方（字典、列表展示、飞驼查询）自动生效。
"""
from typing import Optional


def _normalize(value: Optional[str]) -> str:
    """统一大小写，去掉空格/下划线，便于「Dachan Bay」「NINGBO, CHINA」这类写法匹配"""
    return (value or "").strip().upper().replace(" ", "").replace("_", "")


# 港区代码 -> 展示名（图3 飞驼港区代码表）
PORT_CODE_NAMES = {
    "CNSHA": "Shanghai",
    "CNNGB": "NINGBO",
    "CNYTN": "Yantian",
    "CNSHK": "Shenzhen",
    "CNCWN": "Chiwan",
    "CNDCB": "Dachan Bay",
    "CNNSA": "Nansha",
    "CNTAO": "Qingdao",
    "CNTXG": "Tianjin",
    "CNXMN": "Xiamen",
    "CNDLC": "Dalian",
    "CNWUH": "Wuhan",
    "CNFOC": "Fuzhou",
    "CNQZH": "Qinzhou",
    "CNYIK": "Yingkou",
    "CNHMN": "Haimen",
}

# 城市名（已归一化）-> 港区代码，用于把库里存的城市名反查成代码
CITY_TO_PORT_CODE = {_normalize(name): code for code, name in PORT_CODE_NAMES.items()}


def to_port_code(value: Optional[str]) -> str:
    """城市名/代码 -> 飞驼 portCode

    - NINGBO / Shenzhen / NINGBO, CHINA -> CNNGB / CNSHK / CNNGB
    - 已是 5 位 CN*** 代码 -> 原样返回
    - 未收录的城市 -> 原样返回（由飞驼自行判断，便于日志定位）
    """
    raw = (value or "").strip()
    if not raw:
        return ""
    key = _normalize(raw)
    if key in PORT_CODE_NAMES:
        return key
    if key in CITY_TO_PORT_CODE:
        return CITY_TO_PORT_CODE[key]
    for name, code in CITY_TO_PORT_CODE.items():
        if key.startswith(name):
            return code
    if len(key) == 5 and key.isalpha() and key.startswith("CN"):
        return key
    return raw


def port_display_name(value: Optional[str]) -> str:
    """代码/城市名 -> 展示名（NINGBO / Shenzhen ...），未收录时原样返回"""
    raw = (value or "").strip()
    if not raw:
        return ""
    key = _normalize(raw)
    if key in PORT_CODE_NAMES:
        return PORT_CODE_NAMES[key]
    if key in CITY_TO_PORT_CODE:
        return PORT_CODE_NAMES[CITY_TO_PORT_CODE[key]]
    # 「NINGBO, CHINA」这类带后缀的写法按城市名前缀匹配
    for name, code in CITY_TO_PORT_CODE.items():
        if key.startswith(name):
            return PORT_CODE_NAMES[code]
    return raw
