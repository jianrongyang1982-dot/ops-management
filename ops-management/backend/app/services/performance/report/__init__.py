"""报表模块门面。

拆分前是单文件 `report_service.py`（1471 行），现按职责拆为：
  common.py  名称映射缓存、类别树、品牌列表
  sqls.py    全部 SQL 常量与列定义辅助
  defs.py    REPORT_DEFS 报表配置
  engine.py  条件拼装、分页、汇总、导出
  dicts.py   报表字典

对外 API 与拆分前保持一致，调用方只需把
`from app.services.performance import report_service as svc`
改为 `from app.services.performance import report as svc`。
"""
from .common import brand_list, category_tree_by_prefix, enrich_inventory_rows
from .defs import REPORT_DEFS
from .dicts import dict_items
from .engine import (
    _build_where,
    _resolve_defn,
    _resolve_sql,
    enrich_transit_rows,
    export_rows,
    query,
    query_all,
    report_configs,
)

__all__ = [
    "REPORT_DEFS",
    "brand_list",
    "category_tree_by_prefix",
    "dict_items",
    "enrich_inventory_rows",
    "enrich_transit_rows",
    "export_rows",
    "query",
    "query_all",
    "report_configs",
    "_build_where",
    "_resolve_defn",
    "_resolve_sql",
]
