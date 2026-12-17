# -*- coding: utf-8 -*-
"""
主数据路由：严格只读，只提供 GET 查询接口。
任何写操作（POST/PUT/DELETE/PATCH）均不在此注册。
"""
import logging
from typing import Dict

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field

from app.core.auth import get_current_user
from app.services import master_data as svc
from app.services.master_data import goods_shop as goods_shop_svc

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/master-data", tags=["主数据"])


class ConditionItem(BaseModel):
    """单个查询条件（对齐集团中台 privatePara/search 的 condition 格式）。"""

    field: str = Field(default="", description="查询参数名或真实表字段名")
    operation: str = Field(default="eq", description="eq / like / in / exact / tree")
    value: object = Field(default=None, description="条件值，operation=in 时为数组")


class QueryBody(BaseModel):
    """POST 查询请求体。"""

    pageNo: int = Field(default=1, alias="pageNo", ge=1)
    pageSize: int = Field(default=50, alias="pageSize", ge=1, le=500)
    condition: list[ConditionItem] = Field(default_factory=list)


class GoodsShopQueryBody(BaseModel):
    """供货关系查询请求体（商品×供应商×国家×区域×机构业态×门店）。"""

    pageNo: int = Field(default=1, alias="pageNo", ge=1)
    pageSize: int = Field(default=10, alias="pageSize", ge=1, le=100)
    gdcode: str = Field(default="", description="商品编码（模糊）")
    barcode: str = Field(default="", description="条码资料（模糊）")
    vendercode: str = Field(default="", description="供应商编码（模糊）")
    country: str = Field(default="", description="国家编码（精确）")
    shoptype: str = Field(default="", description="机构业态编码（精确）")
    cat_node: str = Field(default="", description="左侧类别树选中节点 categoryid")


def _params(request: Request) -> Dict[str, object]:
    """读取展开后的查询参数（中间件已把 ?q=<JSON> 展开）。"""
    data: Dict[str, object] = {}
    for key, value in request.query_params.items():
        if key in ("page", "page_size"):
            continue
        data[key] = value
    return data


@router.post("/goods-shop/query")
def api_goods_shop_query(body: "GoodsShopQueryBody", current_user: dict = Depends(get_current_user)):
    """供货关系查询：商品×供应商×国家×区域×机构业态×门店（按 商品×供应商 组合分页）。

    请求体：{pageNo, pageSize, gdcode, barcode, vendercode, country, shoptype, cat_node}
    返回：  {returncode:"0", data:{pageNo, pageSize, pageCount, total, items:[...]}}
    """
    try:
        payload = body.model_dump(by_alias=True)
        result = goods_shop_svc.query_goods_shop(
            {
                "gdcode": payload.get("gdcode"),
                "barcode": payload.get("barcode"),
                "vendercode": payload.get("vendercode"),
                "country": payload.get("country"),
                "shoptype": payload.get("shoptype"),
                "cat_node": payload.get("cat_node"),
            },
            int(payload.get("pageNo") or 1),
            int(payload.get("pageSize") or 10),
        )
        total = int(result.get("total") or 0)
        ps = int(result.get("page_size") or 10) or 10
        page_count = (total + ps - 1) // ps if ps else 0
        return {
            "returncode": "0",
            "data": {
                "pageNo": result.get("page", 1),
                "pageSize": ps,
                "pageCount": page_count,
                "total": total,
                "items": result.get("items") or [],
            },
        }
    except Exception as exc:
        logger.exception("供货关系查询失败: %s", exc)
        return {
            "returncode": "1",
            "data": {"pageNo": 1, "pageSize": 0, "pageCount": 0, "total": 0, "items": []},
            "error": str(exc),
        }


@router.get("/goods-shop/lookups")
def api_goods_shop_lookups(current_user: dict = Depends(get_current_user)):
    """供货关系下拉字典：国家列表 + 机构业态列表。"""
    try:
        return {"lookups": goods_shop_svc.goods_shop_lookups()}
    except Exception as exc:
        logger.exception("供货关系字典查询失败: %s", exc)
        return {"lookups": {"countries": [], "shoptypes": []}, "error": str(exc)}


@router.post("/{entity}/query")
def api_query_post(entity: str, body: QueryBody, current_user: dict = Depends(get_current_user)):
    """POST 分页查询主数据（只读）。

    请求体：{pageNo, pageSize, condition: [{field, operation, value}]}
    返回：  {returncode: "0", data: {pageNo, pageSize, pageCount, total, pageData, columns}}
    """
    try:
        payload = body.model_dump(by_alias=True)
        return svc.query_body(entity, payload)
    except ValueError as exc:
        return {
            "returncode": "1",
            "data": {"pageNo": 1, "pageSize": 0, "pageCount": 0, "total": 0,
                     "pageData": [], "columns": []},
            "error": str(exc),
        }
    except Exception as exc:
        logger.exception("主数据查询失败 entity=%s: %s", entity, exc)
        return {
            "returncode": "1",
            "data": {"pageNo": 1, "pageSize": 0, "pageCount": 0, "total": 0,
                     "pageData": [], "columns": []},
            "error": str(exc),
        }


@router.get("/{entity}/columns")
def api_columns(entity: str, current_user: dict = Depends(get_current_user)):
    """读取真实表结构（SHOW COLUMNS），返回字段列表。"""
    try:
        return {"columns": svc.get_columns(entity)}
    except ValueError as exc:
        return {"columns": [], "error": str(exc)}
    except Exception as exc:
        logger.exception("读取主数据表结构失败 entity=%s: %s", entity, exc)
        return {"columns": [], "error": str(exc)}


@router.get("/{entity}/query")
def api_query(entity: str, request: Request, current_user: dict = Depends(get_current_user)):
    """分页查询主数据（只读）。"""
    page = int(request.query_params.get("page") or 1)
    page_size = int(request.query_params.get("page_size") or 50)
    try:
        return svc.query(entity, _params(request), page, page_size)
    except ValueError as exc:
        return {"columns": [], "items": [], "total": 0, "error": str(exc)}
    except Exception as exc:
        logger.exception("主数据查询失败 entity=%s: %s", entity, exc)
        return {"columns": [], "items": [], "total": 0, "error": str(exc)}


@router.get("/{entity}/row")
def api_row(entity: str, request: Request, current_user: dict = Depends(get_current_user)):
    """按主键字段取单条记录。参数：pk_field、pk_value。"""
    pk_field = request.query_params.get("pk_field") or ""
    pk_value = request.query_params.get("pk_value") or ""
    try:
        row = svc.get_row(entity, pk_field, pk_value)
        return {"row": row, "columns": svc.get_columns(entity)}
    except Exception as exc:
        logger.exception("主数据详情查询失败 entity=%s: %s", entity, exc)
        return {"row": None, "columns": [], "error": str(exc)}


@router.get("/shop/lookups")
def api_shop_lookups(current_user: dict = Depends(get_current_user)):
    """门店编码字典：用于把门店等级/店型/品牌/业态/状态/商圈/国家/城市 的编码转换为名称。"""
    try:
        return {"lookups": svc.shop_lookups()}
    except Exception as exc:
        logger.exception("门店字典查询失败: %s", exc)
        return {"lookups": {}, "error": str(exc)}


@router.get("/goods/lookups")
def api_goods_lookups(current_user: dict = Depends(get_current_user)):
    """商品编码字典：用于把品牌、商品状态、产地、子品牌的编码转换为名称。"""
    try:
        return {"lookups": svc.goods_lookups()}
    except Exception as exc:
        logger.exception("商品字典查询失败: %s", exc)
        return {"lookups": {}, "error": str(exc)}


@router.get("/brand/lookups")
def api_brand_lookups(current_user: dict = Depends(get_current_user)):
    """品牌编码字典：用于把品牌状态的编码转换为名称。"""
    try:
        return {"lookups": svc.brand_lookups()}
    except Exception as exc:
        logger.exception("品牌字典查询失败: %s", exc)
        return {"lookups": {}, "error": str(exc)}


@router.get("/shop/tree")
def api_shop_tree(request: Request, current_user: dict = Depends(get_current_user)):
    """门店树。scope=shop（国家→城市→品牌）/ scope=dc（配送中心，仅国家）。"""
    scope = request.query_params.get("scope") or "shop"
    try:
        return {"items": svc.shop_tree(scope)}
    except Exception as exc:
        logger.exception("门店树查询失败: %s", exc)
        return {"items": [], "error": str(exc)}


@router.get("/category/tree")
def api_category_tree(request: Request, current_user: dict = Depends(get_current_user)):
    """类别树。with_goods_count=1 时每个节点额外返回商品 SKU 数（含子孙类别）。"""
    with_count = str(request.query_params.get("with_goods_count") or "").lower() in ("1", "true", "yes")
    try:
        return {"items": svc.category_tree(with_goods_count=with_count)}
    except Exception as exc:
        logger.exception("类别树查询失败: %s", exc)
        return {"items": [], "error": str(exc)}
