"""报表配置定义：REPORT_DEFS 按业务域集中登记。"""
from typing import Any, Dict

from .sqls import (
    CATEGORY_INV_BRAND_SQL,
    CATEGORY_INV_OWNER_SQL,
    INVENTORY_LEDGER_SQL,
    INVENTORY_PLACE_COLUMNS,
    INVENTORY_PLACE_SQL,
    INVENTORY_SQL,
    INVENTORY_TOTAL_COLUMNS,
    INVENTORY_TOTAL_SQL,
    IN_TRANSIT_SQL,
    SLOW_MOVING_SQL,
    _category_inv_dept_columns,
    _category_inv_dept_summary,
)


# ---------------------------------------------------------------------------
# 报表配置（SQL 由用户提供后填入，详见文件头说明）
# ---------------------------------------------------------------------------
REPORT_DEFS: Dict[str, Dict[str, Any]] = {
    "inventory": {
        "name": "库存查询", "name_en": "Inventory Query",
        "tip": "按机构、商品、品牌、类别查询当前库存与预期库存。",
        "tip_en": "Query current & expected stock by shop, product, brand and category.",
        "ready": True, "sql": INVENTORY_SQL,
        # 左侧类别树点击节点时传入 cat_prefix（编码前缀），含子孙过滤：
        # 生成 dm.catid LIKE 'prefix%'；不在可见查询条件中展示。
        "prefix_filter": {"param": "cat_prefix", "column": "dm.catid"},
        "filters": [
            {"key": "shopids", "label": "机构", "label_en": "Shop",
             "type": "dict", "column": "base.shopid", "dict": "shop"},
            # 商品编码（含条码）与商品名称拆成两个独立输入，互不干扰
            {"key": "gdid", "label": "商品编码", "label_en": "Product Code",
             "type": "text_multi", "column": "base.gdid", "columns": ["base.gdid", "dm.gdbarcode"]},
            {"key": "gdname", "label": "商品名称", "label_en": "Product Name",
             "type": "text", "column": "dm.gdname"},
            # 品牌/类别改由左侧品牌列表与类别树选择，不再出现在查询表单中。
            # visible=False 只影响前端展示，_build_where 仍会按参数生成过滤条件。
            {"key": "placeids", "label": "存货地", "label_en": "Storage Location",
             "type": "dict", "column": "base.placeid", "dict": "place",
             # 三个 TAB 的 base 别名都有 shopid/gdid；用 EXISTS 兼容无 placeid 的明细 TAB
             "exists": {
                 "table": "imsdb.shopstock", "alias": "ps",
                 "join": {"shopid": "base.shopid", "gdid": "base.gdid"},
                 "column": "placeid",
             }},
            # 品牌/类别改由左侧品牌列表与类别树选择，不再出现在查询表单中。
            # visible=False 只影响前端展示，_build_where 仍会按参数生成过滤条件。
            {"key": "brandid", "label": "品牌", "label_en": "Brand",
             "type": "select", "column": "dm.brandid", "dict": "brand", "visible": False},
        ],
        # 三个 TAB：第一页总库存、第二页各存货地库存、第三页保留原库存明细
        "tabs": [
            {
                "key": "total", "label": "总库存", "label_en": "Total Stock",
                "sql": INVENTORY_TOTAL_SQL, "columns": INVENTORY_TOTAL_COLUMNS,
                "static_clauses": [
                    {"column": "dm.entid", "value": "1"},
                    {"column": "dm.dbsplitcode", "value": "1"},
                ],
            },
            {
                "key": "place", "label": "各存货地库存", "label_en": "Stock by Place",
                "sql": INVENTORY_PLACE_SQL, "columns": INVENTORY_PLACE_COLUMNS,
                "static_clauses": [
                    {"column": "dm.entid", "value": "1"},
                    {"column": "dm.dbsplitcode", "value": "1"},
                ],
            },
            # 明细 TAB 不指定 sql/columns，沿用本报表原有的 INVENTORY_SQL 与 columns
            {"key": "detail", "label": "库存明细", "label_en": "Stock Detail"},
        ],
        "columns": [
            {"prop": "shopid", "label": "机构编码", "label_en": "Shop ID", "width": 110},
            {"prop": "shopname", "label": "机构名称", "label_en": "Shop Name", "width": 150},
            {"prop": "gdid", "label": "商品编码", "label_en": "Product Code", "width": 120},
            {"prop": "gdname", "label": "商品名称", "label_en": "Product Name", "width": 180},
            {"prop": "brandid", "label": "品牌编码", "label_en": "Brand Code", "width": 120},
            {"prop": "brandname", "label": "品牌名称", "label_en": "Brand Name", "width": 130},
            {"prop": "catid", "label": "类别编码", "label_en": "Category Code", "width": 110},
            {"prop": "cat_l1_name", "label": "一级分类", "label_en": "Category L1", "width": 110},
            {"prop": "cat_l2_name", "label": "品类", "label_en": "Category L2", "width": 110},
            {"prop": "cat_l3_name", "label": "大类", "label_en": "Category L3", "width": 110},
            {"prop": "cat_l4_name", "label": "中类", "label_en": "Category L4", "width": 110},
            {"prop": "cat_l5_name", "label": "小类", "label_en": "Category L5", "width": 110},
            {"prop": "current_stock", "label": "当前库存", "label_en": "Current Stock", "width": 110, "align": "right", "fmt": "int"},
            {"prop": "reserved_stock", "label": "预留库存", "label_en": "Reserved Stock", "width": 110, "align": "right", "fmt": "int"},
            {"prop": "hold_stock", "label": "冻结库存", "label_en": "Hold Stock", "width": 110, "align": "right", "fmt": "int"},
            {"prop": "gross_stock", "label": "总库存", "label_en": "Gross Stock", "width": 110, "align": "right", "fmt": "int"},
            {"prop": "exp_trans_in", "label": "预期入库", "label_en": "Expected In", "width": 110, "align": "right", "fmt": "int"},
            {"prop": "exp_trans_out", "label": "预期出库", "label_en": "Expected Out", "width": 110, "align": "right", "fmt": "int"},
            {"prop": "expect_wholesale", "label": "预期批发", "label_en": "Expected Wholesale", "width": 110, "align": "right", "fmt": "int"},
            {"prop": "expect_stock", "label": "预期库存", "label_en": "Expected Stock", "width": 110, "align": "right", "fmt": "int"},
            {"prop": "avail_stock", "label": "可用库存", "label_en": "Available Stock", "width": 110, "align": "right", "fmt": "int"},
            {"prop": "retail_price", "label": "零售价", "label_en": "Retail Price", "width": 110, "align": "right", "fmt": "amount"},
            {"prop": "gdbarcode", "label": "商品条码", "label_en": "Barcode", "width": 120},
            {"prop": "SKC", "label": "SKC", "label_en": "SKC", "width": 80},
            {"prop": "goodsspec", "label": "规格", "label_en": "Specification", "width": 110},
            {"prop": "unitname", "label": "单位", "label_en": "Unit", "width": 80},
            {"prop": "size", "label": "尺码", "label_en": "Size", "width": 80},
        ],
    },
    "in-transit": {
        "name": "在途库存查询", "name_en": "In-transit Inventory",
        "tip": "查询已订货未到货的在途库存明细。",
        "tip_en": "Query in-transit inventory details.",
        "ready": True, "sql": IN_TRANSIT_SQL,
        "static_clauses": [{"column": "a.entid", "value": "1"}],
        "filters": [
            {"key": "shopids", "label": "机构", "label_en": "Shop",
             "type": "dict", "column": "a.shopid", "dict": "shop"},
            {"key": "sheetid", "label": "单据编号", "label_en": "Sheet ID",
             "type": "text", "column": "a.SHEETID"},
            {"key": "gdid", "label": "商品编码", "label_en": "Product Code",
             "type": "text", "column": "a.gdid"},
            {"key": "gdbarcode", "label": "商品条码", "label_en": "Barcode",
             "type": "text", "column": "g.gdbarcode"},
            {"key": "sheettype", "label": "单据类型", "label_en": "Sheet Type",
             "type": "select", "column": "a.sheettype", "dict": "in_transit_sheettype",
             "columns": ["a.sheettype", "a.sheettypename"]},
            # 创建日期区间：createtime 为 timestamp，结束日按 < 次日 处理避免丢当天数据
            {"key": "createtime", "label": "创建日期", "label_en": "Created Date",
             "type": "daterange", "column": "a.createtime", "timestamp": True},
        ],
        "columns": [
            {"prop": "shopid", "label": "机构编码", "label_en": "Shop ID", "width": 110},
            {"prop": "shopname", "label": "机构名称", "label_en": "Shop Name", "width": 160},
            {"prop": "SHEETID", "label": "单据编号", "label_en": "Sheet ID", "width": 150},
            {"prop": "gdid", "label": "商品编码", "label_en": "Product Code", "width": 120},
            {"prop": "gdbarcode", "label": "商品条码", "label_en": "Barcode", "width": 130},
            {"prop": "gdname", "label": "商品名称", "label_en": "Product Name", "width": 180},
            {"prop": "placeid", "label": "存货地编码", "label_en": "Place ID", "width": 110},
            {"prop": "placename", "label": "存货地名称", "label_en": "Place Name", "width": 130},
            {"prop": "sheettype", "label": "单据类型", "label_en": "Sheet Type", "width": 110},
            {"prop": "sheettypename", "label": "单据类型名称", "label_en": "Sheet Type Name", "width": 140},
            {"prop": "directflag", "label": "直发标志", "label_en": "Direct Flag", "width": 100},
            {"prop": "qty", "label": "数量", "label_en": "Qty", "width": 110, "align": "right", "fmt": "int"},
            {"prop": "total_qty", "label": "总数量", "label_en": "Total Qty", "width": 110, "align": "right", "fmt": "int"},
            {"prop": "CREATOR", "label": "创建人", "label_en": "Creator", "width": 100},
            # fmt=date：只显示日期部分（YYYY-MM-DD），与订货单查询的验收日期展示口径一致
            {"prop": "createtime", "label": "创建日期", "label_en": "Created Date", "width": 110,
             "align": "center", "fmt": "date"},
        ],
        # 表格下方汇总：对全部匹配记录求和（不只是当前页）
        "summary": [
            {"prop": "qty", "label": "数量合计", "label_en": "Total Qty", "fmt": "int"},
            {"prop": "total_qty", "label": "总数量合计", "label_en": "Total Total Qty", "fmt": "int"},
        ],
    },
    "inventory-ledger": {
        "name": "库存三级账查询", "name_en": "Inventory Ledger",
        "tip": "查询库存三级账明细。",
        "tip_en": "Query inventory ledger details.",
        "ready": True, "sql": INVENTORY_LEDGER_SQL,
        # entid 固定为 1（单机构库），不下发给前端
        "static_clauses": [{"column": "t1.entid", "value": "1"}],
        "filters": [
            # 记账日期：accdate 为纯日期列（无时间部分），用 <= 结束日即可
            {"key": "accdate", "label": "记账日期", "label_en": "Accounting Date",
             "type": "daterange", "column": "t1.accdate"},
            {"key": "shopids", "label": "机构", "label_en": "Shop",
             "type": "dict", "column": "t1.shopid", "dict": "shop"},
            {"key": "gdid", "label": "商品编码", "label_en": "Product Code",
             "type": "text", "column": "t1.gdid"},
            {"key": "instkno", "label": "入库单号", "label_en": "Inbound No.",
             "type": "text", "column": "t1.instkno"},
        ],
        "columns": [
            {"prop": "accdate", "label": "记账日期", "label_en": "Accounting Date",
             "width": 110, "align": "center", "fmt": "date"},
            {"prop": "shopid", "label": "机构编码", "label_en": "Shop ID", "width": 100},
            {"prop": "shopname", "label": "机构名称", "label_en": "Shop Name", "width": 160},
            {"prop": "placeid", "label": "存货地", "label_en": "Place ID", "width": 100},
            {"prop": "gdid", "label": "商品编码", "label_en": "Product Code", "width": 120},
            {"prop": "gdname", "label": "商品名称", "label_en": "Product Name", "width": 200},
            {"prop": "categoryid", "label": "类别", "label_en": "Category", "width": 110},
            {"prop": "brandid", "label": "品牌", "label_en": "Brand", "width": 100},
            {"prop": "venderid", "label": "供应商", "label_en": "Supplier", "width": 110},
            {"prop": "directflag", "label": "直发标志", "label_en": "Direct Flag", "width": 100},
            {"prop": "qty", "label": "数量", "label_en": "Qty",
             "width": 110, "align": "right", "fmt": "qty"},
            {"prop": "closeqty", "label": "结存数量", "label_en": "Closing Qty",
             "width": 110, "align": "right", "fmt": "qty"},
            {"prop": "shoptype", "label": "机构业态", "label_en": "Shop Type", "width": 100},
            {"prop": "snote", "label": "备注", "label_en": "Remark", "width": 180},
            {"prop": "instkno", "label": "入库单号", "label_en": "Inbound No.", "width": 150},
            {"prop": "stime", "label": "入库时间", "label_en": "Inbound Time", "width": 160},
            {"prop": "acccurrency", "label": "结算币种", "label_en": "Currency", "width": 100},
        ],
        # 表格合计行：对全部匹配记录求和（不只是当前页）
        "summary": [
            {"prop": "qty", "label": "数量合计", "label_en": "Total Qty", "fmt": "qty"},
            {"prop": "closeqty", "label": "结存数量合计", "label_en": "Total Closing Qty", "fmt": "qty"},
        ],
    },
    "slow-moving": {
        "name": "呆滞库存查询", "name_en": "Slow-moving Inventory",
        "tip": "查询库存账龄与近 30 天出入库、分配情况，可按类别、货主、账龄分组筛选。",
        "tip_en": "Query inventory aging with 30-day inbound/outbound and allocation, filter by category, owner and aging bucket.",
        "ready": True, "sql": SLOW_MOVING_SQL,
        "filters": [
            # 类别编码体系与 mdmbasedb.category 一致，直接复用 category 字典
            {"key": "cateid", "label": "类别", "label_en": "Category",
             "type": "dict", "column": "t1.CateID", "dict": "category"},
            # 注意：输出列 ShopID 实际是货主编码（W01/W02…），不是 mdmbasedb.shop 的机构编码，
            # 因此这里用 owner 字典，不能用 shop 字典
            {"key": "ownerid", "label": "货主", "label_en": "Owner",
             "type": "dict", "column": "t1.Owner_ID", "dict": "owner"},
            {"key": "gdid", "label": "商品编码", "label_en": "Product Code",
             "type": "text", "column": "t1.Item_No"},
            # 账龄分组：固定枚举（5 档），不依赖字典表
            {"key": "aging_bucket", "label": "账龄分组", "label_en": "Aging Bucket",
             "type": "select", "column": "t1.Aging_Bucket",
             "options": [
                 {"label": "0-30天", "value": "1"},
                 {"label": "31-60天", "value": "2"},
                 {"label": "61-90天", "value": "3"},
                 {"label": "91-180天", "value": "4"},
                 {"label": "180天以上", "value": "5"},
             ]},
        ],
        "columns": [
            {"prop": "ShopID", "label": "货主编码", "label_en": "Owner ID", "width": 100},
            {"prop": "CateID", "label": "类别编码", "label_en": "Category Code", "width": 110},
            {"prop": "CateName", "label": "类别名称", "label_en": "Category Name", "width": 150},
            {"prop": "Item_No", "label": "商品编码", "label_en": "Product Code", "width": 120},
            {"prop": "Item_Name", "label": "商品名称", "label_en": "Product Name", "width": 240},
            {"prop": "Barcode", "label": "商品条码", "label_en": "Barcode", "width": 140},
            {"prop": "Unit", "label": "单位", "label_en": "Unit", "width": 70},
            {"prop": "Inventory_Qty", "label": "库存数量", "label_en": "Inventory Qty",
             "width": 110, "align": "right", "fmt": "qty"},
            # 商品档案里的最后出入库日期
            {"prop": "Last_In_Date", "label": "最后入库日期", "label_en": "Last Inbound Date",
             "width": 120, "align": "center", "fmt": "date"},
            {"prop": "Last_Out_Date", "label": "最后出库日期", "label_en": "Last Outbound Date",
             "width": 120, "align": "center", "fmt": "date"},
            # 近 30 天窗口（出库单 omexp / 验收单 imchecksum）
            {"prop": "Order_Date", "label": "近30天最近出库日", "label_en": "Last Outbound Date 30d",
             "width": 140, "align": "center", "fmt": "date"},
            {"prop": "Order_Qty_30d", "label": "近30天出库数量", "label_en": "Outbound Qty 30d",
             "width": 130, "align": "right", "fmt": "qty"},
            {"prop": "Allocate_Qty_30d", "label": "近30天分配数量", "label_en": "Allocated Qty 30d",
             "width": 130, "align": "right", "fmt": "qty"},
            {"prop": "Receiving_Date", "label": "近30天最近入库日", "label_en": "Last Inbound Date 30d",
             "width": 140, "align": "center", "fmt": "date"},
            {"prop": "Receiving_Qty_30d", "label": "近30天入库数量", "label_en": "Inbound Qty 30d",
             "width": 130, "align": "right", "fmt": "qty"},
            {"prop": "Aging_Over_Days", "label": "呆滞天数", "label_en": "Aging Days",
             "width": 100, "align": "right", "fmt": "int"},
            {"prop": "Aging_Bucket_Name", "label": "账龄分组", "label_en": "Aging Bucket",
             "width": 110, "align": "center"},
        ],
        # 合计行：对全部匹配记录求和（不只是当前页）
        "summary": [
            {"prop": "Inventory_Qty", "label": "库存数量合计", "label_en": "Total Inventory Qty", "fmt": "qty"},
            {"prop": "Order_Qty_30d", "label": "近30天出库合计", "label_en": "Total Outbound 30d", "fmt": "qty"},
            {"prop": "Allocate_Qty_30d", "label": "近30天分配合计", "label_en": "Total Allocated 30d", "fmt": "qty"},
            {"prop": "Receiving_Qty_30d", "label": "近30天入库合计", "label_en": "Total Inbound 30d", "fmt": "qty"},
        ],
    },
    "category-inventory": {
        "name": "品类库存查询", "name_en": "Category Inventory",
        "tip": "按品牌或货主横向查看各存货地的库存数量与金额（已转置：行=品牌/货主，列=存货地）。",
        "tip_en": "Inventory qty and amount pivoted by storage location: rows = brand/owner, columns = locations.",
        "ready": True, "sql": CATEGORY_INV_BRAND_SQL,
        "filters": [
            # 存货地 = invcellqty.deptid，取值与 mdmbasedb.place.placeid 一致
            {"key": "deptids", "label": "存货地", "label_en": "Storage Location",
             "type": "dict", "column": "T1.deptid", "dict": "place"},
            # 品牌：TAB2 已额外 LEFT JOIN bmbrand，保证此条件两个 TAB 都生效
            {"key": "brandid", "label": "品牌", "label_en": "Brand",
             "type": "dict", "column": "T4.brandid", "dict": "brand"},
            {"key": "ownerid", "label": "货主", "label_en": "Owner",
             "type": "dict", "column": "T1.ownerid", "dict": "owner"},
        ],
        "tabs": [
            {
                "key": "brand", "label": "品牌维度", "label_en": "By Brand",
                "sql": CATEGORY_INV_BRAND_SQL,
                "columns": [
                    {"prop": "Brand_ID", "label": "品牌编码", "label_en": "Brand Code", "width": 110},
                    {"prop": "Brand_Name", "label": "品牌名称", "label_en": "Brand Name", "width": 150},
                    {"prop": "Sku_Count", "label": "SKU 数", "label_en": "SKU Count",
                     "width": 100, "align": "right", "fmt": "int"},
                ] + _category_inv_dept_columns(),
            },
            {
                "key": "owner", "label": "货主维度", "label_en": "By Owner",
                "sql": CATEGORY_INV_OWNER_SQL,
                "columns": [
                    {"prop": "Shop_ID", "label": "货主编码", "label_en": "Owner ID", "width": 110},
                    {"prop": "Sku_Count", "label": "SKU 数", "label_en": "SKU Count",
                     "width": 100, "align": "right", "fmt": "int"},
                ] + _category_inv_dept_columns(),
            },
        ],
        # 默认（未指定 TAB 时）沿用品牌维度
        "columns": [
            {"prop": "Brand_ID", "label": "品牌编码", "label_en": "Brand Code", "width": 110},
            {"prop": "Brand_Name", "label": "品牌名称", "label_en": "Brand Name", "width": 150},
            {"prop": "Sku_Count", "label": "SKU 数", "label_en": "SKU Count",
             "width": 100, "align": "right", "fmt": "int"},
        ] + _category_inv_dept_columns(),
        # 合计行：与转置列一一对应；SKU 数是 COUNT(DISTINCT)，求和会重复计数，故不参与合计
        "summary": _category_inv_dept_summary(),
    },
    "purchase-order": {
        "name": "订货通知单查询", "name_en": "Purchase Order Query",
        "tip": "查询订货通知单。SQL 待配置。",
        "tip_en": "Query purchase orders. SQL pending.",
        "ready": False, "sql": "",
        "filters": [], "columns": [],
    },
    "container-acceptance": {
        "name": "集装箱验收查询", "name_en": "Container Acceptance",
        "tip": "查询集装箱验收记录。SQL 待配置。",
        "tip_en": "Query container acceptance records. SQL pending.",
        "ready": False, "sql": "",
        "filters": [], "columns": [],
    },
    "shipping-notice": {
        "name": "出货通知单查询", "name_en": "Shipping Notice",
        "tip": "查询出货通知单。SQL 待配置。",
        "tip_en": "Query shipping notices. SQL pending.",
        "ready": False, "sql": "",
        "filters": [], "columns": [],
    },
    "delivery-note": {
        "name": "配送单查询", "name_en": "Delivery Note",
        "tip": "查询配送单。SQL 待配置。",
        "tip_en": "Query delivery notes. SQL pending.",
        "ready": False, "sql": "",
        "filters": [], "columns": [],
    },
    "return-notice": {
        "name": "返配通知单查询", "name_en": "Return Notice",
        "tip": "查询返配通知单。SQL 待配置。",
        "tip_en": "Query return notices. SQL pending.",
        "ready": False, "sql": "",
        "filters": [], "columns": [],
    },
    "return-tracking": {
        "name": "返配通知单跟踪", "name_en": "Return Tracking",
        "tip": "跟踪返配通知单执行状态。SQL 待配置。",
        "tip_en": "Track return notice status. SQL pending.",
        "ready": False, "sql": "",
        "filters": [], "columns": [],
    },
    "product-tracking": {
        "name": "商品跟踪查询", "name_en": "Product Tracking",
        "tip": "按商品跟踪其流转记录。SQL 待配置。",
        "tip_en": "Track product movement. SQL pending.",
        "ready": False, "sql": "",
        "filters": [], "columns": [],
    },
}
