# -*- coding: utf-8 -*-
"""
数据权限管理路由（系统管理 → 数据权限管理）

人员维度的品类 / 品牌授权，全局生效（不分财年、不分 BU）。
"""
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.core.auth import get_current_user
from app.core.config import settings
from app.services.system import data_permission_service as svc

router = APIRouter(prefix=f"{settings.API_PREFIX}/data-permission", tags=["数据权限管理"])


class CategoryItem(BaseModel):
    categoryid: str = ""
    categoryname: str = ""
    categoryname_en: str = ""


class BrandItem(BaseModel):
    brandid: str = ""
    brand_name: str = ""
    brand_note: str = ""


class SaveIn(BaseModel):
    usercode: str = Field("", description="员工账号")
    categories: List[CategoryItem] = Field(default_factory=list)
    brands: List[BrandItem] = Field(default_factory=list)


def _handle(exc: Exception):
    msg = str(exc)
    if "数据表尚未创建" in msg:
        raise HTTPException(status_code=503, detail=msg)
    if "不能为空" in msg:
        raise HTTPException(status_code=400, detail=msg)
    raise HTTPException(status_code=500, detail=msg)


@router.get("/users")
def users(keyword: str = "", _: dict = Depends(get_current_user)):
    """人员下拉（账号 / 姓名模糊检索）。"""
    return {"items": svc.user_options(keyword)}


@router.get("/categories")
def categories(keyword: str = "", _: dict = Depends(get_current_user)):
    """品类下拉（3 位业务品类）。"""
    return {"items": svc.category_options(keyword)}


@router.get("/brands")
def brands(keyword: str = "", _: dict = Depends(get_current_user)):
    """品牌下拉。"""
    return {"items": svc.brand_options(keyword)}


@router.get("/list")
def list_users(keyword: str = "", page: int = 1, page_size: int = 20, _: dict = Depends(get_current_user)):
    """已配置数据权限的人员列表（服务端分页）。"""
    try:
        return svc.list_users(keyword, page, page_size)
    except Exception as exc:  # noqa: BLE001
        _handle(exc)


@router.get("/user")
def get_user(usercode: str, _: dict = Depends(get_current_user)):
    """单个人员的授权明细（编辑回显）。"""
    try:
        return svc.get_user(usercode)
    except Exception as exc:  # noqa: BLE001
        _handle(exc)


@router.post("/save")
def save(payload: SaveIn, user: dict = Depends(get_current_user)):
    """覆盖式保存某人员的品类 / 品牌授权。"""
    try:
        return svc.save_user(payload.model_dump(), user.get("usercode", "sys"))
    except Exception as exc:  # noqa: BLE001
        _handle(exc)


@router.delete("/user")
def delete_user(usercode: str, _: dict = Depends(get_current_user)):
    """清空某人员的全部数据授权。"""
    try:
        return svc.delete_user(usercode)
    except Exception as exc:  # noqa: BLE001
        _handle(exc)
