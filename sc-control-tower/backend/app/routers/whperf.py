"""仓库计效管理（物流绩效）路由 —— /api/whperf/*

覆盖：主体 k0、BU-仓库对照、岗位级别、岗位系数（只读）、月度绩效池、工资测算预览。
所有写操作仅操作既有/新建业务表，不执行任何 DDL；建表脚本由用户/DBA 执行。
"""
from io import BytesIO
from typing import Any, Dict, Optional

from fastapi import APIRouter, Body, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.core.auth import get_current_user
from app.core.config import settings
from app.services.whperf import (
    bu_k0_service,
    bu_warehouse_service,
    coefficient_service,
    detail_service,
    month_pool_service,
    payroll_service,
    position_grade_service,
)

router = APIRouter(prefix=f"{settings.API_PREFIX}/whperf", tags=["仓库计效"])


# ---------------- 请求模型 ----------------
class K0In(BaseModel):
    bu_code: str
    k0: float


class BuWarehouseIn(BaseModel):
    bu_code: str
    warehouse_code: str
    warehouse_name: Optional[str] = None
    status: int = 1
    sort_no: int = 0
    remark: Optional[str] = None


class PositionGradeIn(BaseModel):
    grade_code: str
    grade_name: str
    grade_name_en: Optional[str] = None
    position_wage_std: float = 0
    salary_min: float = 0
    salary_max: float = 0
    is_skill: int = 1
    sort_no: int = 0
    enabled: int = 1
    remark: Optional[str] = None


class MonthPoolIn(BaseModel):
    bu_code: str
    period: str
    delivery_amount: float = 0
    k0: Optional[float] = None


# ---------------- 主体（BU）k0 ----------------
@router.get("/bu/options")
def bu_options(enabled_only: bool = True, _: dict = Depends(get_current_user)):
    return bu_k0_service.options(enabled_only)


@router.put("/bu/k0")
def set_bu_k0(payload: K0In, user: dict = Depends(get_current_user)):
    try:
        return bu_k0_service.set_k0(payload.bu_code, payload.k0, user.get("usercode", "sys"))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ---------------- BU-仓库对照 ----------------
@router.get("/bu-warehouse/list")
def list_bu_warehouse(keyword: Optional[str] = None, bu_code: Optional[str] = None,
                      status: Optional[int] = None, _: dict = Depends(get_current_user)):
    return bu_warehouse_service.list_items(keyword, bu_code, status)


@router.post("/bu-warehouse")
def create_bu_warehouse(payload: BuWarehouseIn, user: dict = Depends(get_current_user)):
    try:
        return bu_warehouse_service.create(payload.model_dump(), user.get("usercode", "sys"))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/bu-warehouse/{row_id}")
def update_bu_warehouse(row_id: int, payload: BuWarehouseIn, user: dict = Depends(get_current_user)):
    try:
        row = bu_warehouse_service.update(row_id, payload.model_dump(), user.get("usercode", "sys"))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if not row:
        raise HTTPException(status_code=404, detail="记录不存在")
    return row


@router.delete("/bu-warehouse/{row_id}")
def delete_bu_warehouse(row_id: int, _: dict = Depends(get_current_user)):
    return bu_warehouse_service.delete(row_id)


# ---------------- 岗位级别 ----------------
@router.get("/grade/list")
def list_grade(enabled_only: bool = False, _: dict = Depends(get_current_user)):
    return position_grade_service.list_items(enabled_only)


@router.post("/grade")
def create_grade(payload: PositionGradeIn, user: dict = Depends(get_current_user)):
    try:
        return position_grade_service.create(payload.model_dump(), user.get("usercode", "sys"))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/grade/{row_id}")
def update_grade(row_id: int, payload: PositionGradeIn, user: dict = Depends(get_current_user)):
    try:
        row = position_grade_service.update(row_id, payload.model_dump(), user.get("usercode", "sys"))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if not row:
        raise HTTPException(status_code=404, detail="记录不存在")
    return row


@router.delete("/grade/{row_id}")
def delete_grade(row_id: int, _: dict = Depends(get_current_user)):
    return position_grade_service.delete(row_id)


# ---------------- 岗位系数（只读） ----------------
@router.get("/coefficient/list")
def list_coefficient(keyword: Optional[str] = None, prefix: str = "P06",
                     include_children: bool = True, _: dict = Depends(get_current_user)):
    return coefficient_service.list_items(keyword, prefix, include_children)


# ---------------- 月度绩效池 ----------------
@router.get("/pool/list")
def list_month_pool(period: Optional[str] = None, bu_code: Optional[str] = None,
                    year: Optional[int] = None, _: dict = Depends(get_current_user)):
    return month_pool_service.list_items(period, bu_code, year)


@router.post("/pool/preview")
def preview_month_pool(payload: MonthPoolIn, _: dict = Depends(get_current_user)):
    try:
        return month_pool_service.preview(payload.bu_code, payload.delivery_amount, payload.k0)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/pool")
def upsert_month_pool(payload: MonthPoolIn, user: dict = Depends(get_current_user)):
    try:
        return month_pool_service.upsert_manual(payload.model_dump(), user.get("usercode", "sys"))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/pool/sync")
def sync_month_pool(payload: MonthPoolIn, user: dict = Depends(get_current_user)):
    return month_pool_service.sync_from_wms(payload.period, user.get("usercode", "sys"))


# ---------------- 工资测算（预览） ----------------
@router.get("/payroll/preview")
def payroll_preview(bu_code: str, period: str, delivery_amount: Optional[float] = None,
                    _: dict = Depends(get_current_user)):
    try:
        return payroll_service.preview(bu_code, period, delivery_amount)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/pending")
def pending_items(_: dict = Depends(get_current_user)):
    """开发阶段待确认项清单（供前端「待确认」提示展示）。"""
    return {
        "items": [
            "岗位工资五档金额（现 200/300/500/600/800 为演示值）",
            "岗位工资发放对象（全部职级 / 仅技能岗）",
            "岗位系数 kᵢ 真实值及是否归一化",
            "WMS 配送额取数 SQL / 连接 / BU 字段",
            "各岗位作业量采集口径（个人量 / 组参与量）",
            "考勤 CSV 字段与月度积分来源",
            "Delivery 计费主体、Receving/Putaway 计费维度",
        ]
    }


# =============================================================================
# 第二阶段：明细数据层（员工定级 / 小组与成员 / 考勤 / 作业量）
# =============================================================================

@router.get("/meta/post-options")
def meta_post_options(_: dict = Depends(get_current_user)):
    return {"items": detail_service.post_options()}


# ---------------- 员工定级 ----------------
@router.get("/employee/list")
def employee_list(keyword: Optional[str] = None, bu_code: Optional[str] = None,
                  grade_code: Optional[str] = None, status: Optional[int] = None,
                  _: dict = Depends(get_current_user)):
    return detail_service.employee_list(keyword, bu_code, grade_code, status)


@router.post("/employee")
def employee_create(payload: Dict[str, Any] = Body(...), user: dict = Depends(get_current_user)):
    try:
        return detail_service.employee_save(payload, None, user.get("usercode", "sys"))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/employee/{row_id}")
def employee_update(row_id: int, payload: Dict[str, Any] = Body(...), user: dict = Depends(get_current_user)):
    try:
        return detail_service.employee_save(payload, row_id, user.get("usercode", "sys"))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/employee/{row_id}")
def employee_delete(row_id: int, _: dict = Depends(get_current_user)):
    return detail_service.employee_delete(row_id)


# ---------------- 作业小组与成员 ----------------
@router.get("/team/list")
def team_list(keyword: Optional[str] = None, post_code: Optional[str] = None,
              bu_code: Optional[str] = None, _: dict = Depends(get_current_user)):
    return detail_service.team_list(keyword, post_code, bu_code)


@router.post("/team")
def team_create(payload: Dict[str, Any] = Body(...), user: dict = Depends(get_current_user)):
    try:
        return detail_service.team_save(payload, None, user.get("usercode", "sys"))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/team/{row_id}")
def team_update(row_id: int, payload: Dict[str, Any] = Body(...), user: dict = Depends(get_current_user)):
    try:
        return detail_service.team_save(payload, row_id, user.get("usercode", "sys"))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/team/{row_id}")
def team_delete(row_id: int, _: dict = Depends(get_current_user)):
    return detail_service.team_delete(row_id)


@router.get("/team/{team_id}/members")
def team_members(team_id: int, _: dict = Depends(get_current_user)):
    return detail_service.team_members(team_id)


@router.post("/team/{team_id}/members")
def team_member_save(team_id: int, payload: Dict[str, Any] = Body(...), user: dict = Depends(get_current_user)):
    try:
        return detail_service.team_member_save(team_id, payload.get("items") or [], user.get("usercode", "sys"))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ---------------- 考勤与月度系数 ----------------
@router.get("/attendance/list")
def attendance_list(period: Optional[str] = None, keyword: Optional[str] = None,
                    _: dict = Depends(get_current_user)):
    return detail_service.attendance_list(period, keyword)


@router.post("/attendance")
def attendance_save(payload: Dict[str, Any] = Body(...), user: dict = Depends(get_current_user)):
    try:
        return detail_service.attendance_save(payload, user.get("usercode", "sys"))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/attendance/{row_id}")
def attendance_delete(row_id: int, _: dict = Depends(get_current_user)):
    return detail_service.attendance_delete(row_id)


@router.post("/attendance/factor-preview")
def attendance_factor_preview(payload: Dict[str, Any] = Body(...), _: dict = Depends(get_current_user)):
    return detail_service.attendance_factor_preview(payload)


@router.get("/attendance/template")
def attendance_template(_: dict = Depends(get_current_user)):
    content = detail_service.attendance_template()
    return StreamingResponse(BytesIO(content),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="attendance_template.xlsx"'})


@router.post("/attendance/import")
async def attendance_import(file: UploadFile = File(...), user: dict = Depends(get_current_user)):
    if not file.filename or not file.filename.lower().endswith((".xlsx", ".xlsm")):
        raise HTTPException(status_code=400, detail="请上传 .xlsx 文件")
    try:
        return detail_service.attendance_import(await file.read(), user.get("usercode", "sys"))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ---------------- 作业量 ----------------
@router.get("/workload/list")
def workload_list(period: Optional[str] = None, post_code: Optional[str] = None,
                  scope: Optional[str] = None, bu_code: Optional[str] = None,
                  keyword: Optional[str] = None, _: dict = Depends(get_current_user)):
    return detail_service.workload_list(period, post_code, scope, bu_code, keyword)


@router.post("/workload")
def workload_create(payload: Dict[str, Any] = Body(...), user: dict = Depends(get_current_user)):
    try:
        return detail_service.workload_save(payload, None, user.get("usercode", "sys"))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/workload/{row_id}")
def workload_update(row_id: int, payload: Dict[str, Any] = Body(...), user: dict = Depends(get_current_user)):
    try:
        return detail_service.workload_save(payload, row_id, user.get("usercode", "sys"))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/workload/{row_id}")
def workload_delete(row_id: int, _: dict = Depends(get_current_user)):
    return detail_service.workload_delete(row_id)


@router.get("/workload/template")
def workload_template(_: dict = Depends(get_current_user)):
    content = detail_service.workload_template()
    return StreamingResponse(BytesIO(content),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="workload_template.xlsx"'})


@router.post("/workload/import")
async def workload_import(file: UploadFile = File(...), user: dict = Depends(get_current_user)):
    if not file.filename or not file.filename.lower().endswith((".xlsx", ".xlsm")):
        raise HTTPException(status_code=400, detail="请上传 .xlsx 文件")
    try:
        return detail_service.workload_import(await file.read(), user.get("usercode", "sys"))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
