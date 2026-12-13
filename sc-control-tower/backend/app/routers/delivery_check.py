# -*- coding: utf-8 -*-
"""
配送检查路由
============
  GET  /api/delivery-check/shops?keyword=        机构列表（下拉）
  GET  /api/delivery-check/places?shopid=        机构下的存货地列表
  POST /api/delivery-check/import                上传 Excel，返回解析后的明细项（不查库存）
  POST /api/delivery-check/check                 按机构+存货地+明细带出可用库存
"""
import logging
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel

from app.core.auth import get_current_user
from app.services.order import delivery_check_service as svc

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/delivery-check", tags=["配送检查"])


class CheckItem(BaseModel):
    code: str
    qty: float = 0


class CheckBody(BaseModel):
    shopid: str
    placeid: str
    items: List[CheckItem] = []


@router.get("/shops")
def api_shops(keyword: Optional[str] = None, limit: int = 300,
              _: dict = Depends(get_current_user)):
    try:
        return {"rows": svc.list_shops(keyword, limit)}
    except Exception as exc:  # noqa: BLE001
        logger.exception("配送检查-机构列表失败: %s", exc)
        return {"rows": [], "error": f"加载机构失败：{exc}"}


@router.get("/places")
def api_places(shopid: str = "", _: dict = Depends(get_current_user)):
    try:
        return {"rows": svc.list_places(shopid)}
    except Exception as exc:  # noqa: BLE001
        logger.exception("配送检查-存货地列表失败: %s", exc)
        return {"rows": [], "error": f"加载存货地失败：{exc}"}


@router.post("/import")
async def api_import(file: UploadFile = File(...), _: dict = Depends(get_current_user)):
    if not file.filename or not file.filename.lower().endswith((".xlsx", ".xlsm", ".xls")):
        raise HTTPException(status_code=400, detail="请上传 .xlsx / .xls 文件")
    content = await file.read()
    try:
        items, errors, sheets = svc.parse_excel(content)
    except Exception as exc:  # noqa: BLE001
        logger.exception("配送检查-解析Excel失败: %s", exc)
        raise HTTPException(status_code=500, detail=f"解析失败：{exc}")
    return {"items": items, "errors": errors, "sheets": sheets, "count": len(items)}


@router.post("/check")
def api_check(body: CheckBody, _: dict = Depends(get_current_user)):
    try:
        result = svc.check(
            body.shopid, body.placeid,
            [{"code": it.code, "qty": it.qty} for it in body.items],
        )
        return result
    except Exception as exc:  # noqa: BLE001
        logger.exception("配送检查-库存检查失败: %s", exc)
        return {"rows": [], "unmatched": [], "item_count": 0, "total_qty": 0,
                "short_count": 0, "error": f"检查失败：{exc}"}
