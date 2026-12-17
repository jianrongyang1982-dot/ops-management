# -*- coding: utf-8 -*-
"""
主数据服务包（只读）
====================
按业务实体拆分为独立模块，公共逻辑集中在 common：

  common.py    公共底座：表结构读取、列展示规则、WHERE 构造、分页/去重、实体注册与 dispatch
  shop.py      门店资料（+ 门店树、门店字典）
  category.py  类别资料（+ 类别树、类别映射缓存、类别商品数）
  brand.py     品牌资料
  goods.py     商品资料（+ 品类层级名称、商品字典）
  barcode.py   商品条码
  place.py     存货地

本 __init__ 负责按固定顺序导入各实体模块（导入即完成 register_entity 注册），
再对外暴露统一入口，路由层只需 from app.services import master_data 即可。

  统一入口：
    get_columns(entity)                     动态列
    query(entity, params, page, page_size)  分页查询（按实体分发）
    get_row(entity, pk_field, pk_value)     单条详情（按实体分发）
    shop_lookups() / shop_tree()            门店字典 / 门店树
    goods_lookups()                         商品字典
    category_tree(with_goods_count)         类别树
"""
from app.services.master_data import common  # noqa: F401  （先加载底座）

# 各实体模块：导入即注册（顺序不影响结果，仅为可读性按业务顺序排列）
from app.services.master_data import (  # noqa: F401,E402
    brand,
    barcode,
    category,
    goods,
    place,
    shop,
    vender,
)

# 审计字段中文名（所有实体共用）
common.register_labels({
    "creator": "引入人", "createtime": "引入时间",
    "modifier": "修改人", "modifytime": "修改时间",
    "dbsplitcode": "数据拆分码",
})

# ---------------------------------------------------------------------------
# 对外统一入口
# ---------------------------------------------------------------------------
get_columns = common.get_columns
query = common.query
query_body = common.query_body
get_row = common.get_row
registered_entities = common.registered_entities

shop_lookups = shop.shop_lookups
shop_tree = shop.shop_tree
goods_lookups = goods.goods_lookups
brand_lookups = brand.brand_lookups
category_tree = category.category_tree

__all__ = [
    "get_columns",
    "query",
    "query_body",
    "get_row",
    "registered_entities",
    "shop_lookups",
    "shop_tree",
    "goods_lookups",
    "brand_lookups",
    "category_tree",
]
