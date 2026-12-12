"""
系统管理路由：登录日志、在线人员、个人密码修改
"""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from app.core.auth import get_current_user, stage1_hash
from app.core.config import settings
from app.schemas import MessageOut
from app.services.system import system_service as svc
from app.services.system import personnel_service as personnel_svc
from app.services.system import menu_service as menu_svc
from pydantic import BaseModel, Field

router = APIRouter(prefix=f"{settings.API_PREFIX}/system", tags=["系统管理"])


def _require_admin(current_user: dict) -> None:
    """仅管理员可访问（未分配角色 = 全量权限，视为管理员）。"""
    uc = (current_user.get("usercode") or "").strip()
    roles = menu_svc.user_role_codes(uc)
    if not roles:
        return
    admins = [r["role_code"] for r in menu_svc.roles() if r["is_admin"]]
    if not any(r in admins for r in roles):
        raise HTTPException(status_code=403, detail="只有管理员可以访问人员查询")


class KickIn(BaseModel):
    usercode: str = Field(..., min_length=1, description="要退出的账号")
    remark: str = ""


class ChangePasswordIn(BaseModel):
    old_password: str = Field(..., description="原密码明文（前端计算第一层 SHA-256 后传入）")
    new_password: str = Field(..., description="新密码明文（前端计算第一层 SHA-256 后传入）")
    confirm_password: str = Field(..., description="确认新密码（前端计算第一层 SHA-256 后传入）")


@router.get("/login-logs")
def api_login_logs(
    usercode: str = "",
    username: str = "",
    date_from: str = "",
    date_to: str = "",
    success: Optional[int] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=500),
    current_user: dict = Depends(get_current_user),
):
    """登录日志（ERP 原生 logdb.loginlog）"""
    return svc.login_logs(usercode, username, date_from, date_to, success, page, page_size)


@router.get("/online-users")
def api_online_users(
    usercode: str = "",
    username: str = "",
    minutes: int = svc.ONLINE_WINDOW_MINUTES,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=500),
    current_user: dict = Depends(get_current_user),
):
    """在线人员：最近 N 分钟登录成功且未后台退出的用户"""
    return svc.online_users(usercode, username, minutes, page, page_size)


@router.post("/online-users/kick", response_model=MessageOut)
def api_kick_out(payload: KickIn, current_user: dict = Depends(get_current_user)):
    """后台退出：将指定账号标记为下线"""
    try:
        svc.kick_out(payload.usercode, current_user.get("usercode", ""), payload.remark)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return MessageOut(message=f"已将 {payload.usercode} 退出")


@router.post("/change-password", response_model=MessageOut)
def api_change_password(payload: ChangePasswordIn, current_user: dict = Depends(get_current_user)):
    """
    修改个人密码：usercode 与 account_id 均取自 JWT，不接受前端指定，无法修改他人密码。
    前端传入的密码为第一层 SHA-256 哈希（64 位），后端按登录链路校验。
    """
    if payload.new_password != payload.confirm_password:
        raise HTTPException(status_code=400, detail="两次输入的新密码不一致")

    usercode = current_user.get("usercode", "")
    account_id = current_user.get("account_id")

    # 兼容前端传明文（非 64 位 hex）的情况，统一转成第一层哈希
    def to_l1(v: str) -> str:
        v = (v or "").strip()
        if len(v) == 64 and all(c in "0123456789abcdefABCDEF" for c in v):
            return v.lower()
        return stage1_hash(usercode, v)

    try:
        svc.change_password(
            usercode=usercode,
            old_password_l1=to_l1(payload.old_password),
            new_password_l1=to_l1(payload.new_password),
            account_id=account_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc))

    return MessageOut(message="密码已修改，请使用新密码重新登录")


# ---------------------------------------------------------------------------
# 人员查询（系统管理 → 人员查询，仅管理员）
# ---------------------------------------------------------------------------

class ResetPasswordIn(BaseModel):
    usercode: str = Field(..., min_length=1, description="要重置密码的员工账号")


@router.get("/personnel")
def api_personnel(
    keyword: str = "",
    accounttype: Optional[str] = None,
    status: Optional[str] = None,
    postcodes: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=500),
    current_user: dict = Depends(get_current_user),
):
    """人员列表：账号 / 姓名 / 账号类型 / 状态 / 岗位过滤，按账号分页。

    accounttype / status 用 str 接收（前端清空时会传空串），由服务层安全转 int。
    postcodes 为逗号分隔的岗位编码集合（左树选中的岗位含子树）。
    """
    _require_admin(current_user)
    codes = [c.strip() for c in (postcodes or "").split(",") if c.strip()]
    return personnel_svc.list_personnel(keyword, accounttype, status, page, page_size, codes)


@router.post("/personnel/reset-password")
def api_personnel_reset_password(
    payload: ResetPasswordIn,
    current_user: dict = Depends(get_current_user),
):
    """重置指定账号密码为统一初始密码（写入 ucsdb.account），仅管理员。"""
    _require_admin(current_user)
    try:
        return personnel_svc.reset_password(payload.usercode, current_user.get("usercode", ""))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/positions")
def api_positions(
    keyword: str = "",
    current_user: dict = Depends(get_current_user),
):
    """岗位查询（只读，不能删除/修改）。"""
    _require_admin(current_user)
    return personnel_svc.list_positions(keyword)
