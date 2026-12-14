# -*- coding: utf-8 -*-
"""
配送差异单查询（特殊）路由
==========================
  GET  /api/ration-diff/query   按单据号 / 相关单号 / 门店号查询入库为 0 的配送差异（分页）
  POST /api/ration-diff/mark    标记 / 取消标记已处理（写 ipcmdb.rationdiff.locname）

说明：本功能为临时查询工具，标记仅为在 locname 上打一个「已处理」标记，可撤销。
"""
import logging
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel

from app.core.auth import get_current_user
from app.services.order import ration_diff_service as svc

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/ration-diff", tags=["配送差异"])

_EMPTY: Dict[str, Any] = {"rows": [], "total": 0, "page": 1, "page_size": 50}


class MarkBody(BaseModel):
    sheetids: List[str] = []
    processed: bool = True


@router.get("/query")
def api_query(request: Request, current_user: dict = Depends(get_current_user)):
    """分页查询入库数量为 0 的配送差异。

    参数：sheetid、refsheetid、inshopid（模糊匹配，均可空）、
          only_unprocessed=true 只看未处理、page、page_size
    """
    params: Dict[str, Any] = dict(request.query_params)
    only_unprocessed = str(params.get("only_unprocessed") or "").lower() in ("1", "true", "yes")
    try:
        page = int(params.get("page") or 1)
    except (TypeError, ValueError):
        page = 1
    try:
        page_size = int(params.get("page_size") or 50)
    except (TypeError, ValueError):
        page_size = 50
    try:
        return svc.query(
            sheetid=params.get("sheetid"),
            refsheetid=params.get("refsheetid"),
            inshopid=params.get("inshopid"),
            only_unprocessed=only_unprocessed,
            page=page,
            page_size=page_size,
        )
    except Exception as exc:  # noqa: BLE001
        logger.exception("配送差异查询失败: %s", exc)
        return {**_EMPTY, "error": f"查询失败：{exc}"}


@router.post("/mark")
def api_mark(body: MarkBody, current_user: dict = Depends(get_current_user)):
    """标记（processed=true）或取消标记（processed=false）给定单据号。"""
    operator = (current_user or {}).get("usercode") or ""
    try:
        return svc.mark(body.sheetids, body.processed, operator=operator)
    except Exception as exc:  # noqa: BLE001
        logger.exception("配送差异标记失败: %s", exc)
        return {"updated": 0, "error": f"标记失败：{exc}"}
