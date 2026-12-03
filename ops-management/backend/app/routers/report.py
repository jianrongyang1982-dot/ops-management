"""报表模块：配置驱动的通用查询接口。"""
import csv
import io
import logging
from typing import Dict

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse

from app.core.auth import get_current_user
from app.services.performance import report_service as svc

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/report", tags=["报表"])


def _lang_of(request: Request) -> str:
    return request.query_params.get("lang") or "zhCN"


def _params_from(request: Request) -> Dict[str, object]:
    """读取展开后的查询参数（中间件已把 ?q=<JSON> 展开为普通 query 参数）。"""
    data: Dict[str, object] = {}
    for key, value in request.query_params.items():
        if key in ("page", "page_size", "lang", "tab"):
            continue
        data[key] = value
    return data


@router.get("/configs")
def api_configs(request: Request, current_user: dict = Depends(get_current_user)):
    """返回全部报表配置（名称、提示、查询字段、表格列）。"""
    return {"items": svc.report_configs(_lang_of(request))}


@router.get("/category-tree")
def api_category_tree(current_user: dict = Depends(get_current_user)):
    """库存查询用：按编码前缀(3/5/7/9位)构建的四级类别树。"""
    try:
        return {"items": svc.category_tree_by_prefix()}
    except Exception as exc:
        logger.exception("类别树查询失败: %s", exc)
        return {"items": [], "error": str(exc)}


@router.get("/brand-list")
def api_brand_list(current_user: dict = Depends(get_current_user)):
    """库存查询用：左侧品牌列表（已按 brandid 去重，按编码排序）。"""
    try:
        return {"items": svc.brand_list()}
    except Exception as exc:
        logger.exception("品牌列表查询失败: %s", exc)
        return {"items": [], "error": str(exc)}


@router.get("/dict/{kind}")
def api_dict(kind: str, request: Request, current_user: dict = Depends(get_current_user)):
    """报表字典（shop/brand/category/place/值列表）：供弹窗多选与下拉使用。"""
    keyword = request.query_params.get("keyword") or request.query_params.get("q") or ""
    page = int(request.query_params.get("page") or 1)
    page_size = int(request.query_params.get("page_size") or 20)
    lang = request.query_params.get("lang") or "zhCN"
    try:
        return svc.dict_items(kind, keyword, page, page_size, lang)
    except ValueError as exc:
        return {"items": [], "total": 0, "error": str(exc)}
    except Exception as exc:
        logger.exception("报表字典查询失败 kind=%s: %s", kind, exc)
        return {"items": [], "total": 0, "error": str(exc)}


@router.get("/{code}/query-all")
def api_query_all(code: str, request: Request, current_user: dict = Depends(get_current_user)):
    """一次返回报表所有 TAB 的首页数据（用户点一次查询即可）。"""
    page = int(request.query_params.get("page") or 1)
    page_size = int(request.query_params.get("page_size") or 50)
    try:
        return svc.query_all(code, _params_from(request), page, page_size)
    except ValueError as exc:
        return {"error": str(exc)}
    except Exception as exc:
        logger.exception("报表全 TAB 查询失败 code=%s: %s", code, exc)
        return {"error": str(exc)}


@router.get("/{code}/query")
def api_query(code: str, request: Request, current_user: dict = Depends(get_current_user)):
    """通用报表查询。"""
    page = int(request.query_params.get("page") or 1)
    page_size = int(request.query_params.get("page_size") or 50)
    tab = request.query_params.get("tab") or ""
    try:
        return svc.query(code, _params_from(request), page, page_size, tab)
    except ValueError as exc:
        return {"items": [], "total": 0, "ready": False, "error": str(exc)}
    except Exception as exc:
        logger.exception("报表查询失败 code=%s: %s", code, exc)
        return {"items": [], "total": 0, "ready": False, "error": str(exc)}


@router.get("/{code}/export")
def api_export(code: str, request: Request, current_user: dict = Depends(get_current_user)):
    """通用报表导出 CSV。"""
    tab = request.query_params.get("tab") or ""
    try:
        rows = svc.export_rows(code, _params_from(request), tab)
    except Exception as exc:
        logger.exception("报表导出失败 code=%s: %s", code, exc)
        rows = []
    try:
        defn = svc._resolve_defn(code, tab)
    except Exception:
        defn = {}
    cols = defn.get("columns", [])
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow([c.get("label") or c.get("prop") for c in cols] or ["数据"])
    for r in rows:
        writer.writerow([r.get(c.get("prop"), "") for c in cols] if cols else list(r.values()))
    content = "\ufeff" + out.getvalue()
    return StreamingResponse(
        iter([content.encode("utf-8")]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=%s.csv" % code},
    )
