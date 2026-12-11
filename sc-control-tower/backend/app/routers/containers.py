"""
集装箱路由：录入、查询、编辑、删除、导入
"""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request, UploadFile, File

from app.core.auth import get_current_user
from app.core.config import settings
from app.core.ports import to_port_code
from app.schemas import ContainerIn, ContainerOut, ContainerUpdate, PageResult, ImportResult
from app.services.inventory import container_service, import_service, container_query_log_service
from app.services.logistics import freightower_service

router = APIRouter(prefix=f"{settings.API_PREFIX}/containers", tags=["集装箱"])


def _client_ip(request: Request) -> str:
    xff = request.headers.get("x-forwarded-for", "")
    if xff:
        return xff.split(",")[0].strip()
    return request.headers.get("x-real-ip", "") or (request.client.host if request.client else "")


@router.get("", response_model=PageResult)
def list_containers(
    brand: Optional[str] = None,
    wh: Optional[str] = None,
    forwarder: Optional[str] = None,
    ship_co: Optional[str] = None,
    cargotype: Optional[int] = None,
    flag: Optional[int] = None,
    bl: Optional[str] = None,
    container_no: Optional[str] = None,
    ship_name: Optional[str] = None,
    pol: Optional[str] = None,
    pod: Optional[str] = None,
    status: Optional[str] = None,
    delay: Optional[str] = None,
    creator: Optional[str] = None,
    load_date_from: Optional[str] = None,
    load_date_to: Optional[str] = None,
    eta_from: Optional[str] = None,
    eta_to: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=200),
    _: dict = Depends(get_current_user),
):
    filters = dict(
        brand=brand, wh=wh, forwarder=forwarder, ship_co=ship_co,
        cargotype=cargotype, flag=flag, bl=bl, container_no=container_no,
        ship_name=ship_name, pol=pol, pod=pod, status=status, delay=delay,
        creator=creator,
        load_date_from=load_date_from, load_date_to=load_date_to,
        eta_from=eta_from, eta_to=eta_to,
    )
    total, items = container_service.query_containers(filters, page, page_size)
    return PageResult(total=total, page=page, page_size=page_size, items=items)


@router.get("/track")
def track_container(
    request: Request,
    bl: str = "",
    container_no: str = "",
    pol: str = "",
    ship_co: str = "",
    current: dict = Depends(get_current_user),
):
    """只读：实时查询飞驼集装箱轨迹（按 BL / 箱号 + 起运港 + 船公司），**不写业务数据表**。

    对应「集装箱查询」页面「只要查询、无需存储」的需求：取飞驼轨迹并整理为展示结构，
    不回写 transit_containers；仅向独立的「查询日志表」写入一条审计记录（便于追溯谁查过）。
    """
    bl = (bl or "").strip()
    container_no = (container_no or "").strip()
    pol = (pol or "").strip()
    ship_co = (ship_co or "").strip()

    result = None
    mode = None
    last_err = ""
    message = ""
    if not bl and not container_no:
        message = "请输入提单号或集装箱号"
    else:
        # 方式一：提单号
        if bl:
            try:
                result = freightower_service.query_tracking(bl)
                mode = "billNo"
            except Exception as e:  # noqa: BLE001
                last_err = str(e)
        # 方式二：柜号 + 船公司 + 起运港（提单号查不到或未填时兜底）
        if not result and container_no:
            try:
                result = freightower_service.query_by_container(
                    container_no, ship_co or "auto", to_port_code(pol)
                )
                mode = "containerNo"
            except Exception as e:  # noqa: BLE001
                last_err = str(e)
        message = "查询成功" if result else ("未查询到轨迹数据" + (f"（{last_err}）" if last_err else ""))

    data = freightower_service.build_track_view(result, container_no or None) if result else None

    # 写审计日志（表不存在或异常自动跳过，绝不影响查询）
    summary_brief = None
    if data:
        s = data.get("summary") or {}
        cs = data.get("containers") or []
        summary_brief = {
            "pol": s.get("pol"), "pod": s.get("pod"), "transitPorts": s.get("transitPorts"),
            "vessel": s.get("vessel"), "voyage": s.get("voyage"),
            "containers": [c.get("containerNo") for c in cs],
            "eventCount": len(cs[0].get("events") or []) if cs else 0,
        }
    if bl or container_no:
        container_query_log_service.write_log(
            operator=current.get("usercode") or "",
            operator_name=current.get("accountname") or "",
            ip=_client_ip(request),
            user_agent=request.headers.get("user-agent", ""),
            bl=bl, container_no=container_no, pol=pol, ship_co=ship_co,
            mode=mode or "", success=bool(result), message=message,
            result_summary=summary_brief,
        )

    if not (bl or container_no):
        raise HTTPException(status_code=400, detail="请输入提单号或集装箱号")
    if not result:
        return {"success": False, "mode": mode, "message": message, "data": None}
    return {"success": True, "mode": mode, "message": "查询成功", "data": data}


@router.get("/air-track")
def air_track(
    business_number: str = "",
    _: dict = Depends(get_current_user),
):
    """只读：空运运单查询（飞驼「空运订阅 + 查询」两步式接口），**不写业务数据表**。

    对应「空运查询」页面：输入航司运单号（AWB），实时取飞驼空运轨迹并整理为展示结构。
    流程：POST /air/subscribe 取订阅ID -> GET /air/observer/{订阅ID} 取跟踪数据。
    """
    bn = (business_number or "").strip()
    if not bn:
        raise HTTPException(status_code=400, detail="请输入运单号")
    try:
        view, _sub_id = freightower_service.query_air(bn)
    except Exception as e:  # noqa: BLE001
        return {"success": False, "message": f"查询失败：{e}", "data": None}
    if not view:
        return {"success": False, "message": "未查询到空运轨迹数据，请核对运单号", "data": None}
    return {"success": True, "message": "查询成功", "data": view}


@router.get("/query-logs")
def query_logs(
    operator: str = "",
    bl: str = "",
    container_no: str = "",
    success: str = "",
    date_from: str = "",
    date_to: str = "",
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=200),
    _: dict = Depends(get_current_user),
):
    """只读：查询「集装箱查询」检索日志（谁在什么时候用什么条件查询、是否有结果）。"""
    try:
        return container_query_log_service.list_logs(
            operator=operator, bl=bl, container_no=container_no, success=success,
            date_from=date_from, date_to=date_to, page=page, page_size=page_size,
        )
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))


@router.get("/{id}", response_model=ContainerOut)
def get_container(id: int, _: dict = Depends(get_current_user)):
    row = container_service.get_container(id)
    if not row:
        raise HTTPException(status_code=404, detail="记录不存在")
    return row


@router.post("", response_model=ContainerOut)
def create_container(payload: ContainerIn, current: dict = Depends(get_current_user)):
    if container_service.exists_duplicate(
        payload.brand, payload.bl, payload.container_no
    ):
        raise HTTPException(status_code=409, detail="记录已存在（品牌+提单号+集装箱号重复）")
    return container_service.create_container(payload.model_dump(), current["usercode"])


@router.put("/{id}", response_model=ContainerOut)
def update_container(id: int, payload: ContainerIn, current: dict = Depends(get_current_user)):
    if not container_service.get_container(id):
        raise HTTPException(status_code=404, detail="记录不存在")
    return container_service.update_container(payload.model_dump(), id, current["usercode"])


@router.delete("/{id}")
def delete_container(id: int, _: dict = Depends(get_current_user)):
    if not container_service.delete_container(id):
        raise HTTPException(status_code=404, detail="记录不存在")
    return {"ok": True}


@router.post("/{id}/reset-flag")
def reset_flag(id: int, _: dict = Depends(get_current_user)):
    """把状态从100重置为0，使记录恢复自动同步"""
    if not container_service.get_container(id):
        raise HTTPException(status_code=404, detail="记录不存在")
    changed = container_service.reset_flag(id)
    return {"ok": True, "changed": changed, "flag": 0 if changed else None}


@router.post("/import", response_model=ImportResult)
async def import_excel(
    file: UploadFile = File(...),
    current: dict = Depends(get_current_user),
):
    if not file.filename or not file.filename.lower().endswith((".xlsx", ".xls")):
        raise HTTPException(status_code=400, detail="请上传 .xlsx 或 .xls 文件")
    content = await file.read()
    records, errors, sheets = import_service.parse_excel(content)
    result = import_service.import_records(records, current["usercode"], sheets)
    # 合并解析阶段错误
    result["errors"] = errors + result["errors"]
    result["skipped_invalid"] += len(errors)
    return result
