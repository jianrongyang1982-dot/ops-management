"""报表 SQL 常量与列定义辅助（纯数据，无业务逻辑）。"""
from typing import Any, Dict, List, Tuple


# ---------------------------------------------------------------------------
# 在途库存查询 SQL（用户提供）
#   别名 a=expectinventorylist / g=goods，filters 直接复用这些别名
# ---------------------------------------------------------------------------
IN_TRANSIT_SQL = """
SELECT
    a.shopid,
    a.SHEETID,
    a.gdid,
    g.gdbarcode,
    g.gdname,
    a.placeid,
    a.sheettype,
    a.sheettypename,
    a.directflag,
    a.qty,
    a.directflag * a.qty AS total_qty,
    a.CREATOR,
    a.createtime
FROM imsdb.expectinventorylist a
LEFT JOIN mdmgoodsdb.goods g
    ON a.gdid = g.gdid AND a.entid = g.entid
{where}
ORDER BY a.createtime DESC, a.SHEETID
"""


# ---------------------------------------------------------------------------
# 库存查询新增 TAB SQL（用户提供）
#   第一页：按机构+商品汇总总库存
#   第二页：按机构+存货地+商品汇总库存
#   第三页：保留原有 INVENTORY_SQL 不变
#   别名统一用 base / dm，便于复用 filters 中的列名配置
# ---------------------------------------------------------------------------
INVENTORY_TOTAL_SQL = """
SELECT
    base.shopid,
    base.gdid,
    MAX(dm.gdname) AS gdname,
    MAX(dm.brandid) AS brandid,
    MAX(dm.catid) AS catid,
    SUM(base.qty) AS total_qty
FROM imsdb.shopstock base
INNER JOIN mdmgoodsdb.goods dm ON base.gdid = dm.gdid
{where}
GROUP BY base.shopid, base.gdid
ORDER BY base.shopid, base.gdid
"""

INVENTORY_PLACE_SQL = """
SELECT
    base.shopid,
    base.placeid,
    base.gdid,
    MAX(dm.gdname) AS gdname,
    MAX(dm.brandid) AS brandid,
    MAX(dm.catid) AS catid,
    SUM(base.qty) AS total_qty
FROM imsdb.shopstock base
INNER JOIN mdmgoodsdb.goods dm ON base.gdid = dm.gdid
{where}
GROUP BY base.shopid, base.placeid, base.gdid
ORDER BY base.shopid, base.placeid, base.gdid
"""


# ---------------------------------------------------------------------------
# 库存查询 SQL（用户提供，逻辑修正版）
#   预期库存 = 当前 + 预期入 - 预期出 - 预期批发
#   可用库存 = 当前 - 预期出 - 预期批发
#   总库存   = 当前 + 冻结
# {where} 占位符用于注入动态查询条件（见 _build_where）
# ---------------------------------------------------------------------------
INVENTORY_SQL = """
SELECT
    base.entid,
    base.shopid,
    base.gdid,
    base.current_stock,
    base.exp_trans_in,
    base.exp_trans_out,
    base.expect_wholesale,
    (base.current_stock + base.exp_trans_in - base.exp_trans_out - base.expect_wholesale) AS expect_stock,
    (base.current_stock - base.exp_trans_out - base.expect_wholesale) AS avail_stock,
    dm.brandid,
    dm.gdname,
    dm.gdbarcode,
    dm.skcnum AS SKC,
    dm.goodsspec,
    dm.unitname,
    dm3.price AS retail_price,
    dm.catid,
    IFNULL(ts3.hold_stock, 0) AS hold_stock,
    (base.current_stock + IFNULL(ts3.hold_stock, 0)) AS gross_stock,
    base.reserved_stock,
    dm.size
FROM (
    SELECT
        entid, shopid, gdid,
        SUM(current_stock) AS current_stock,
        SUM(reserved_stock) AS reserved_stock,
        SUM(total_exp_out) AS exp_trans_out,
        SUM(total_exp_in) AS exp_trans_in,
        SUM(expect_wholesale) AS expect_wholesale
    FROM (
        SELECT
            entid, shopid, gdid,
            CASE WHEN placeid = '000000' THEN qty ELSE 0 END AS current_stock,
            CASE WHEN placeid = '999999' THEN qty ELSE 0 END AS reserved_stock,
            0 AS total_exp_out,
            0 AS total_exp_in,
            0 AS expect_wholesale
        FROM imsdb.shopstock
        WHERE placeid IN ('000000', '999999')
        UNION ALL
        SELECT
            entid, shopid, gdid,
            0 AS current_stock,
            0 AS reserved_stock,
            (IFNULL(outretnote, 0) + IFNULL(outrationnote, 0) + IFNULL(outtrannote, 0) + IFNULL(outother, 0)) AS total_exp_out,
            (IFNULL(inpurask, 0) + IFNULL(inpurchase, 0) + IFNULL(inrationnote, 0) + IFNULL(intrannote, 0) + IFNULL(inration, 0) + IFNULL(intran, 0) + IFNULL(inother, 0)) AS total_exp_in,
            CASE WHEN outsale > 0 THEN 0 WHEN placeid = '999999' THEN 0 ELSE IFNULL(outsale, 0) END AS expect_wholesale
        FROM imsdb.expectinventory
        WHERE placeid IN ('000000', '999999')
    ) AS merged
    GROUP BY entid, shopid, gdid
) AS base
LEFT JOIN sync_mdmdb.goods dm
    ON base.gdid = dm.gdid AND dm.dbsplitcode = '1'
LEFT JOIN (
    SELECT gdid, shopgrpid, MAX(price) AS price
    FROM sync_mdmdb.goodsprice
    WHERE dbsplitcode = '1'
    GROUP BY gdid, shopgrpid
) dm3
    ON base.gdid = dm3.gdid AND base.shopid = dm3.shopgrpid
LEFT JOIN (
    SELECT shopid, gdid, SUM(qty) AS hold_stock
    FROM imsdb.shopstock
    WHERE placeid = '888888' AND entid = 1
    GROUP BY shopid, gdid
) ts3
    ON base.gdid = ts3.gdid AND base.shopid = ts3.shopid
{where}
ORDER BY base.shopid, base.gdid
"""


# ---------------------------------------------------------------------------
# 库存三级账查询（用户提供 SQL）
#   记账明细主表 ims_jxcgoodslist + 商品主数据，按机构/存货地/商品记录出入库流水
#   - entid / dbsplitcode 是固定过滤，放 static_clauses，避免前端传入
#   - 合计只对数量、结存数量求和（金额/币种等非数值列不参与）
# ---------------------------------------------------------------------------
INVENTORY_LEDGER_SQL = """
SELECT
    t1.accdate,
    t1.shopid,
    t1.placeid,
    t1.gdid,
    t2.gdname,
    t1.categoryid,
    t1.brandid,
    t1.venderid,
    t1.directflag,
    t1.qty,
    t1.closeqty,
    t1.shoptype,
    t1.snote,
    t1.instkno,
    t1.stime,
    t1.acccurrency
FROM imsdb.ims_jxcgoodslist t1
INNER JOIN mdmgoodsdb.goods t2
    ON t1.gdid = t2.gdid AND t2.dbsplitcode = '1'
{where}
ORDER BY t1.accdate DESC, t1.stime DESC, t1.instkno
"""


# ---------------------------------------------------------------------------
# 呆滞库存查询（用户提供 SQL，2026-12-03 第二版：品牌维度改为类别维度）
#   主表：库位库存 invcellqty + 库位 cmcell + 商品档案，按 机构+货主+商品 汇总
#   补充 t2：近 30 天出库汇总（omexp）→ 出库数量、分配数量、最近出库日期
#   补充 t3：近 30 天入库汇总（imchecksum）→ 入库数量、最近入库日期
#
#   说明：
#   - 类别来自 iscemdmdb.bmclassowner（bmgoodsowner.groupno 前 3 位 = cateid），
#     其编码体系与 mdmbasedb.category 完全一致，故查询条件可直接复用 category 字典。
#   - 外层输出的 ShopID 实际取自 ownerid（货主编码 W01/W02…），
#     不是 mdmbasedb.shop 的机构编码，所以「货主」条件必须用 owner 字典，不能用 shop。
#   - 两个补充查询按 Owner_ID + Item_No 关联（用户 SQL 口径，不含 shopid）。
#   - 数据库为 OceanBase 4.2（MySQL 5.7 兼容模式）：不支持 NVL，已改为 IFNULL。
#   - {where} 独占一行，位于最后一个 LEFT JOIN 之后（_build_where 自带 WHERE 关键字）。
# ---------------------------------------------------------------------------
SLOW_MOVING_SQL = """
SELECT
    t1.Owner_ID AS ShopID,
    t1.CateID,
    t1.CateName,
    t1.Item_No,
    t1.Item_Name,
    t1.Barcode,
    t1.Unit,
    t1.Inventory_Qty,
    t1.Last_In_Date,
    t1.Last_Out_Date,
    t2.Order_Date,
    IFNULL(t2.Order_Qty_30d, 0) AS Order_Qty_30d,
    IFNULL(t2.Allocate_Qty_30d, 0) AS Allocate_Qty_30d,
    t3.Receiving_Date,
    IFNULL(t3.Receiving_Qty_30d, 0) AS Receiving_Qty_30d,
    t1.Aging_Over_Days,
    t1.Aging_Bucket,
    CASE t1.Aging_Bucket
        WHEN 1 THEN '0-30天'
        WHEN 2 THEN '31-60天'
        WHEN 3 THEN '61-90天'
        WHEN 4 THEN '91-180天'
        ELSE '180天以上'
    END AS Aging_Bucket_Name
FROM (
    SELECT
        T1.SHOPID,
        T1.ownerid AS Owner_ID,
        MAX(t1.ownername) AS Owner_Name,
        MAX(t5.cateid) AS CateID,
        MAX(t5.catename) AS CateName,
        t1.gdid AS Item_No,
        MAX(t1.gdname) AS Item_Name,
        MAX(t1.barcode) AS Barcode,
        MAX(t1.skuunit) AS Unit,
        SUM(t1.qty) AS Inventory_Qty,
        MAX(t3.lastindate) AS Last_In_Date,
        MAX(t3.lastoutdate) AS Last_Out_Date,
        DATEDIFF(CURDATE(), MAX(t3.lastoutdate)) AS Aging_Over_Days,
        CASE
            WHEN DATEDIFF(CURDATE(), CASE WHEN MAX(t3.lastoutdate) IS NOT NULL THEN MAX(t3.lastoutdate) ELSE MAX(t3.lastindate) END) BETWEEN 0 AND 30 THEN 1
            WHEN DATEDIFF(CURDATE(), CASE WHEN MAX(t3.lastoutdate) IS NOT NULL THEN MAX(t3.lastoutdate) ELSE MAX(t3.lastindate) END) BETWEEN 31 AND 60 THEN 2
            WHEN DATEDIFF(CURDATE(), CASE WHEN MAX(t3.lastoutdate) IS NOT NULL THEN MAX(t3.lastoutdate) ELSE MAX(t3.lastindate) END) BETWEEN 61 AND 90 THEN 3
            WHEN DATEDIFF(CURDATE(), CASE WHEN MAX(t3.lastoutdate) IS NOT NULL THEN MAX(t3.lastoutdate) ELSE MAX(t3.lastindate) END) BETWEEN 91 AND 180 THEN 4
            ELSE 5
        END AS Aging_Bucket
    FROM iscewmsdb.invcellqty t1
    INNER JOIN iscewmsdb.cmcell t2
        ON t1.shopid = t2.shopid
        AND t1.cellno = t2.cellno
        AND t2.buffertype IN ('0')
        AND t2.cellhabitude IN ('1', '5')
    LEFT JOIN iscemdmdb.bmgoodsdc t3
        ON t1.shopid = t3.shopid
        AND t1.ownerid = t3.ownerid
        AND t1.gdid = t3.gdid
    LEFT JOIN iscemdmdb.bmgoodsowner t4
        ON t1.ownerid = t4.ownerid
        AND t1.gdid = t4.gdid
    LEFT JOIN iscemdmdb.bmclassowner t5
        ON t4.ownerid = t5.ownerid
        AND SUBSTR(t4.groupno, 1, 3) = t5.cateid
    WHERE t1.deptid IN ('000000')
    GROUP BY T1.shopid, t1.ownerid, t1.gdid
) t1
LEFT JOIN (
    SELECT
        t1.OwnerID AS Owner_ID,
        t2.gdid AS Item_No,
        SUM(t2.orderqty) AS Order_Qty_30d,
        SUM(t2.locateqty) AS Allocate_Qty_30d,
        MAX(t1.sheetdate) AS Order_Date
    FROM iscewmsdb.omexp t1
    INNER JOIN iscewmsdb.omexpitem t2
        ON t1.sheetid = t2.sheetid
    LEFT JOIN iscemdmdb.bmgoodsowner t4
        ON t2.ownerid = t4.ownerid
        AND t2.gdid = t4.gdid
    WHERE t1.sheettype IN ('9123000', '9123008', '9123002', '9123003')
      AND t1.sheetdate >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)
    GROUP BY t1.OwnerID, t2.gdid
) t2
    ON t1.Owner_ID = t2.Owner_ID
    AND t1.Item_No = t2.Item_No
LEFT JOIN (
    SELECT
        t1.ownerid AS Owner_ID,
        t2.gdid AS Item_No,
        SUM(t2.checkqty) AS Receiving_Qty_30d,
        MAX(t1.sheetdate) AS Receiving_Date
    FROM iscewmsdb.imchecksum t1
    INNER JOIN iscewmsdb.imchecksumitem t2
        ON t1.sheetid = t2.sheetid
    LEFT JOIN iscemdmdb.bmgoodsowner t4
        ON t2.ownerid = t4.ownerid
        AND t2.gdid = t4.gdid
    INNER JOIN iscemdmdb.bmbrand t5
        ON t4.brandid = t5.brandid
    WHERE t1.flag <> 99
      AND t1.sheetdate >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)
    GROUP BY t1.ownerid, t2.gdid
) t3
    ON t1.Owner_ID = t3.Owner_ID
    AND t1.Item_No = t3.Item_No
{where}
ORDER BY t1.SHOPID, t1.Owner_ID, t1.Item_No
"""


# ---------------------------------------------------------------------------
# 库存查询 TAB 列定义：机构/商品/品牌/类别名称在所有 TAB 中保持一致
# ---------------------------------------------------------------------------
def _inv_common_columns() -> List[Dict[str, Any]]:
    return [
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
    ]


# ---------------------------------------------------------------------------
# 品类库存查询（用户提供 SQL）：按「存货地」维度汇总
#   TAB1 品牌维度：品牌 × 存货地
#   TAB2 货主维度：货主 × 存货地
#
#   说明：
#   - WMS 的「存货地」就是 invcellqty.deptid，取值与 mdmbasedb.place.placeid 完全一致
#     （000000=Normal、000001=Damaged、777777=Discrepancy…），所以存货地条件直接复用 place 字典。
#   - 第二段 SQL 额外 LEFT JOIN bmbrand：只为让「品牌」条件在两个 TAB 都能生效；
#     bmbrand.brandid 唯一（10=10），LEFT JOIN 不会改变结果行数。
#   - v_goods.gdid 唯一（78956=78956），INNER JOIN 不会放大库存行数。
#   - {where} 放在所有 JOIN 之后、GROUP BY 之前。
# ---------------------------------------------------------------------------
CATEGORY_INV_BRAND_SQL = """
SELECT
    T4.brandid AS Brand_ID,
    MAX(T4.brandname) AS Brand_Name,
    COUNT(DISTINCT T1.gdid) AS Sku_Count,
    SUM(CASE WHEN T1.deptid = '000000' THEN T1.qty ELSE 0 END) AS qty_000000,
    SUM(CASE WHEN T1.deptid = '000000' THEN T1.qty * T5.adviceprice ELSE 0 END) AS amt_000000,
    SUM(CASE WHEN T1.deptid = '000001' THEN T1.qty ELSE 0 END) AS qty_000001,
    SUM(CASE WHEN T1.deptid = '000001' THEN T1.qty * T5.adviceprice ELSE 0 END) AS amt_000001,
    SUM(CASE WHEN T1.deptid = '000008' THEN T1.qty ELSE 0 END) AS qty_000008,
    SUM(CASE WHEN T1.deptid = '000008' THEN T1.qty * T5.adviceprice ELSE 0 END) AS amt_000008,
    SUM(CASE WHEN T1.deptid = '000009' THEN T1.qty ELSE 0 END) AS qty_000009,
    SUM(CASE WHEN T1.deptid = '000009' THEN T1.qty * T5.adviceprice ELSE 0 END) AS amt_000009,
    SUM(CASE WHEN T1.deptid = '777777' THEN T1.qty ELSE 0 END) AS qty_777777,
    SUM(CASE WHEN T1.deptid = '777777' THEN T1.qty * T5.adviceprice ELSE 0 END) AS amt_777777,
    SUM(CASE WHEN T1.deptid = '888888' THEN T1.qty ELSE 0 END) AS qty_888888,
    SUM(CASE WHEN T1.deptid = '888888' THEN T1.qty * T5.adviceprice ELSE 0 END) AS amt_888888,
    SUM(CASE WHEN T1.deptid = '999999' THEN T1.qty ELSE 0 END) AS qty_999999,
    SUM(CASE WHEN T1.deptid = '999999' THEN T1.qty * T5.adviceprice ELSE 0 END) AS amt_999999
FROM iscewmsdb.invcellqty T1
INNER JOIN iscewmsdb.cmcell T2
    ON T1.SHOPID = T2.SHOPID
    AND T1.CELLNO = T2.CELLNO
    AND T2.buffertype = '0'
LEFT JOIN iscemdmdb.bmgoodsowner T3
    ON T1.ownerid = T3.ownerid
    AND T1.gdid = T3.GDID
INNER JOIN iscemdmdb.bmbrand T4
    ON T3.brandid = T4.brandid
INNER JOIN iscewmsdb.v_goods T5
    ON T1.GDID = T5.GDID
    AND T5.dbsplitcode = '1'
{where}
GROUP BY T4.brandid
ORDER BY T4.brandid
"""

CATEGORY_INV_OWNER_SQL = """
SELECT
    T1.ownerid AS Shop_ID,
    COUNT(DISTINCT T1.gdid) AS Sku_Count,
    SUM(CASE WHEN T1.deptid = '000000' THEN T1.qty ELSE 0 END) AS qty_000000,
    SUM(CASE WHEN T1.deptid = '000000' THEN T1.qty * T5.adviceprice ELSE 0 END) AS amt_000000,
    SUM(CASE WHEN T1.deptid = '000001' THEN T1.qty ELSE 0 END) AS qty_000001,
    SUM(CASE WHEN T1.deptid = '000001' THEN T1.qty * T5.adviceprice ELSE 0 END) AS amt_000001,
    SUM(CASE WHEN T1.deptid = '000008' THEN T1.qty ELSE 0 END) AS qty_000008,
    SUM(CASE WHEN T1.deptid = '000008' THEN T1.qty * T5.adviceprice ELSE 0 END) AS amt_000008,
    SUM(CASE WHEN T1.deptid = '000009' THEN T1.qty ELSE 0 END) AS qty_000009,
    SUM(CASE WHEN T1.deptid = '000009' THEN T1.qty * T5.adviceprice ELSE 0 END) AS amt_000009,
    SUM(CASE WHEN T1.deptid = '777777' THEN T1.qty ELSE 0 END) AS qty_777777,
    SUM(CASE WHEN T1.deptid = '777777' THEN T1.qty * T5.adviceprice ELSE 0 END) AS amt_777777,
    SUM(CASE WHEN T1.deptid = '888888' THEN T1.qty ELSE 0 END) AS qty_888888,
    SUM(CASE WHEN T1.deptid = '888888' THEN T1.qty * T5.adviceprice ELSE 0 END) AS amt_888888,
    SUM(CASE WHEN T1.deptid = '999999' THEN T1.qty ELSE 0 END) AS qty_999999,
    SUM(CASE WHEN T1.deptid = '999999' THEN T1.qty * T5.adviceprice ELSE 0 END) AS amt_999999
FROM iscewmsdb.invcellqty T1
INNER JOIN iscewmsdb.cmcell T2
    ON T1.SHOPID = T2.SHOPID
    AND T1.CELLNO = T2.CELLNO
    AND T2.buffertype = '0'
LEFT JOIN iscemdmdb.bmgoodsowner T3
    ON T1.ownerid = T3.ownerid
    AND T1.gdid = T3.GDID
LEFT JOIN iscemdmdb.bmbrand T4
    ON T3.brandid = T4.brandid
INNER JOIN iscewmsdb.v_goods T5
    ON T1.GDID = T5.GDID
    AND T5.dbsplitcode = '1'
{where}
GROUP BY T1.ownerid
ORDER BY T1.ownerid
"""


# 品类库存：转置后每个存货地占「数量 + 金额」两列。
# 顺序即列顺序；存货地取值与 mdmbasedb.place 一致（deptid = placeid）。
CATEGORY_INV_DEPTS: List[Tuple[str, str]] = [
    ("000000", "Normal"),
    ("000001", "Damaged"),
    ("000008", "Marketing"),
    ("000009", "Near Expiry"),
    ("777777", "Discrepancy"),
    ("888888", "lock dept"),
    ("999999", "Overseas"),
]


def _category_inv_dept_columns() -> List[Dict[str, Any]]:
    """转置列：每个存货地一对（库存数量 / 库存金额）。"""
    cols: List[Dict[str, Any]] = []
    for code, name in CATEGORY_INV_DEPTS:
        cols.append({"prop": f"qty_{code}", "label": f"{name} 数量", "label_en": f"{name} Qty",
                     "width": 115, "align": "right", "fmt": "qty"})
        cols.append({"prop": f"amt_{code}", "label": f"{name} 金额", "label_en": f"{name} Amount",
                     "width": 140, "align": "right", "fmt": "amount"})
    return cols


def _category_inv_dept_summary() -> List[Dict[str, Any]]:
    """转置列的合计项：与列一一对应，落在各自列下方。"""
    out: List[Dict[str, Any]] = []
    for code, name in CATEGORY_INV_DEPTS:
        out.append({"prop": f"qty_{code}", "label": f"{name} 数量合计",
                    "label_en": f"Total {name} Qty", "fmt": "qty"})
        out.append({"prop": f"amt_{code}", "label": f"{name} 金额合计",
                    "label_en": f"Total {name} Amount", "fmt": "amount"})
    return out


INVENTORY_QTY_COLUMN: Dict[str, Any] = {
    "prop": "total_qty", "label": "库存数量", "label_en": "Stock Qty",
    "width": 110, "align": "right", "fmt": "int",
}
INVENTORY_TOTAL_COLUMNS: List[Dict[str, Any]] = _inv_common_columns() + [INVENTORY_QTY_COLUMN]
INVENTORY_PLACE_COLUMNS: List[Dict[str, Any]] = (
    _inv_common_columns()[:2]
    + [
        {"prop": "placeid", "label": "存货地编码", "label_en": "Place ID", "width": 110},
        {"prop": "placename", "label": "存货地名称", "label_en": "Place Name", "width": 130},
    ]
    + _inv_common_columns()[2:]
    + [INVENTORY_QTY_COLUMN]
)
