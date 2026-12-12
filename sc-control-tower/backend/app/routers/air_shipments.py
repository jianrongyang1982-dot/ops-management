"""
空运跟踪路由：录入、查询、编辑、删除（对应「空运跟踪」页面，允许录入）。

与「空运单查询」（实时查飞驼、只读）区分：本页维护本地空运票台账。
表见 deploy/sql/bidb_transit_air_shipment.sql。
"""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request

from app.core.auth import get_current_user
from app.core.config import settings
from app.schemas import AirShipmentIn, AirShipmentOut, AirShipmentPage
from app.services.inventory import air_tracking_service, air_query_log_service
from app.services.logistics import freightower_service

router = APIRouter(prefix=f"{settings.API_PREFIX}/air-shipments", tags=["空运跟踪"])


def _client_ip(request: Request) -> str:
    xff = request.headers.get("x-forwarded-for", "")
    if xff:
        return xff.split(",")[0].strip()
    return request.headers.get("x-real-ip", "") or (request.client.host if request.client else "")


@router.get("", response_model=AirShipmentPage)
def list_air_shipments(
    business_number: Optional[str] = None,
    carrier_code: Optional[str] = None,
    status: Optional[str] = None,
    is_direct: Optional[int] = None,
    origin: Optional[str] = None,
    dest: Optional[str] = None,
    creator: Optional[str] = None,
    eta_from: Optional[str] = None,
    eta_to: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=200),
    _: dict = Depends(get_current_user),
):
    filters = dict(
        business_number=business_number, carrier_code=carrier_code, status=status,
        is_direct=is_direct, origin=origin, dest=dest, creator=creator,
        eta_from=eta_from, eta_to=eta_to,
    )
    try:
        total, items = air_tracking_service.query_air_shipments(filters, page, page_size)
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    return AirShipmentPage(total=total, page=page, page_size=page_size, items=items)


@router.get("/{id}", response_model=AirShipmentOut)
def get_air_shipment(id: int, _: dict = Depends(get_current_user)):
    row = air_tracking_service.get_air_shipment(id)
    if not row:
        raise HTTPException(status_code=404, detail="记录不存在")
    return row


@router.post("", response_model=AirShipmentOut)
def create_air_shipment(payload: AirShipmentIn, current: dict = Depends(get_current_user)):
    if air_tracking_service.exists_duplicate(payload.business_number):
        raise HTTPException(status_code=409, detail="该运单号已存在")
    try:
        return air_tracking_service.create_air_shipment(payload.model_dump(), current["usercode"])
    except Exception as e:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"新增失败：{e}")


@router.put("/{id}", response_model=AirShipmentOut)
def update_air_shipment(id: int, payload: AirShipmentIn, current: dict = Depends(get_current_user)):
    if not air_tracking_service.get_air_shipment(id):
        raise HTTPException(status_code=404, detail="记录不存在")
    if air_tracking_service.exists_duplicate(payload.business_number, exclude_id=id):
        raise HTTPException(status_code=409, detail="该运单号已存在")
    try:
        return air_tracking_service.update_air_shipment(payload.model_dump(), id, current["usercode"])
    except Exception as e:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"保存失败：{e}")


@router.delete("/{id}")
def delete_air_shipment(id: int, _: dict = Depends(get_current_user)):
    if not air_tracking_service.delete_air_shipment(id):
        raise HTTPException(status_code=404, detail="记录不存在")
    return {"ok": True}


@router.post("/{id}/sync")
def sync_air_shipment(id: int, request: Request, current: dict = Depends(get_current_user)):
    """对指定空运票调用飞驼空运接口（订阅+查询），成功后把返回值回写到该记录。

    - 入参：路径 id（本地记录主键），运单号取自记录本身的 business_number。
    - 成功：回写航司/货物/起运地/目的地/日期/状态/详情链接/当前状态等字段，返回更新后的记录 + 原始展示结构。
    - 同时写入「空运查询日志」（日志表不存在或异常自动跳过）。
    """
    row = air_tracking_service.get_air_shipment(id)
    if not row:
        raise HTTPException(status_code=404, detail="记录不存在")
    bn = str(row.get("business_number") or "").strip()
    if not bn:
        raise HTTPException(status_code=400, detail="该记录缺少运单号，无法查询")

    view = None
    message = ""
    try:
        view, _sub_id = freightower_service.query_air(bn)
        message = "查询成功" if view else "未查询到空运轨迹数据，请核对运单号"
    except Exception as e:  # noqa: BLE001
        message = f"查询失败：{e}"

    summary_brief = None
    if view:
        s = view.get("summary") or {}
        summary_brief = {
            "businessNumber": s.get("businessNumber"),
            "carrier": s.get("carrier"),
            "origin": (s.get("origin") or {}).get("name") if s.get("origin") else None,
            "destination": (s.get("destination") or {}).get("name") if s.get("destination") else None,
            "status": s.get("status"),
            "eventCount": len(view.get("timeline") or []),
        }
    air_query_log_service.write_log(
        operator=current.get("usercode") or "",
        operator_name=current.get("accountname") or "",
        ip=_client_ip(request),
        user_agent=request.headers.get("user-agent", ""),
        business_number=bn, mode="air", success=bool(view), message=message,
        result_summary=summary_brief,
    )

    if not view:
        return {"success": False, "message": message, "data": None, "view": None}

    fields = air_tracking_service.map_view_to_fields(view)
    updated = air_tracking_service.update_air_shipment(fields, id, current.get("usercode") or "")
    return {"success": True, "message": "查询成功", "data": updated, "view": view}
