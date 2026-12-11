"""
同步路由：手动触发、查看状态
"""
from fastapi import APIRouter, Depends, HTTPException

from app.core.auth import get_current_user
from app.core.config import settings
from app.schemas import SyncResult
from app.services.logistics import freightower_service as ft
from app.services.logistics import logistics_service as logi

router = APIRouter(prefix=f"{settings.API_PREFIX}/sync", tags=["飞驼同步"])


@router.get("/log")
def get_freightower_log(lines: int = 200, _: dict = Depends(get_current_user)):
    """查看飞驼请求日志（末尾 N 行）"""
    from app.core.freightower_logger import read_log
    return {"lines": lines, "content": read_log(lines)}


@router.get("/status")
def sync_status(_: dict = Depends(get_current_user)):
    """定时任务状态：下次执行时间与间隔，用于确认自动同步是否在跑

    页面顶部「自动同步」提示读这个接口；如果 next_freightower 一直是同一个过去时间，
    说明调度线程被卡住（某个任务执行超过间隔），需要看后端日志。
    """
    from app.main import scheduler  # 延迟导入，避免与 main 循环引用

    jobs = []
    next_map = {}
    for job in scheduler.get_jobs():
        # 用带时区的 ISO 格式，前端 new Date() 会转成用户本地时间，避免时区误解
        next_time = job.next_run_time.isoformat() if job.next_run_time else None
        next_map[job.id] = next_time
        jobs.append({"id": job.id, "next_run_time": next_time, "trigger": str(job.trigger)})
    return {
        "running": scheduler.running,
        "interval_minutes": settings.SYNC_INTERVAL_MINUTES,
        "next_freightower": next_map.get("sync_freightower"),
        "next_logistics": next_map.get("sync_logistics"),
        "jobs": jobs,
    }


@router.post("/run", response_model=SyncResult)
def run_sync(_: dict = Depends(get_current_user)):
    try:
        return ft.sync_all()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"同步失败：{e}")


@router.post("/row/{id}")
def sync_row(id: int, current: dict = Depends(get_current_user)):
    """单行手动调用飞驼：成功后更新人员=当前登录账号；自动批量请求则由定时任务写 auto"""
    try:
        res = ft.sync_single_row(id, current["usercode"])
        if not res.get("success") and "不存在" in res.get("message", ""):
            raise HTTPException(status_code=404, detail=res.get("message"))
        return res
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"调用失败：{e}")


@router.post("/logistics/{id}")
def sync_logistics_row(id: int, _: dict = Depends(get_current_user)):
    """单行物流跟踪：按柜号+品牌查询 WMS 验收数据，回写三个物流时间字段"""
    try:
        res = logi.sync_single_row(id)
        if not res.get("success") and "不存在" in res.get("message", ""):
            raise HTTPException(status_code=404, detail=res.get("message"))
        return res
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"物流查询失败：{e}")


@router.post("/bl/{bl}")
def sync_single_bl(bl: str, _: dict = Depends(get_current_user)):
    """手动跟踪单个提单号（不改库，仅返回解析结果预览）"""
    try:
        result = ft.query_tracking(bl)
        if not result:
            return {"bl": bl, "found": False}
        fields = ft.parse_tracking(result)
        return {
            "bl": bl,
            "found": True,
            "fields": {k: str(v) for k, v in fields.items()},
            "statusCategory": result.get("statusCategory"),
            "description": result.get("statusDescription"),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
