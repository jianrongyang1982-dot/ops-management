"""
认证与主页面路由
"""
import time

from fastapi import APIRouter, Depends, HTTPException, Request

from app.core.auth import authenticate_user, create_access_token, get_current_user
from app.core.login_guard import account_locked, ip_rate_limited, reset_ip
from app.schemas import LoginIn, LoginOut, UserOut, ModuleOut
from app.core.config import settings
from app.services.system import system_service as system_svc

router = APIRouter(tags=["认证"])


@router.post(f"{settings.API_PREFIX}/auth/login", response_model=LoginOut)
def login(payload: LoginIn, request: Request):
    started = time.time()
    usercode = (payload.usercode or "").strip()
    if not usercode or not payload.password:
        raise HTTPException(status_code=400, detail="请输入用户名和密码")

    client_ip = _client_ip(request)

    # 公网防护 1：单 IP 频率限制（拦高频爆破/扫描）
    limited, retry = ip_rate_limited(client_ip)
    if limited:
        raise HTTPException(
            status_code=429,
            detail=f"尝试过于频繁，请 {retry} 秒后重试",
            headers={"Retry-After": str(retry)},
        )

    # 公网防护 2：账号连续失败锁定（拦针对单账号的慢速爆破）
    locked, remain = account_locked(usercode)
    if locked:
        minutes = max(1, (remain + 59) // 60)
        raise HTTPException(
            status_code=429,
            detail=f"该账号因多次登录失败已临时锁定，请 {minutes} 分钟后重试",
            headers={"Retry-After": str(remain)},
        )

    user = authenticate_user(usercode, payload.password)
    if not user:
        # 记录失败日志（含 IP、耗时、备注）
        system_svc.write_login_log(
            usercode=usercode,
            username="",
            success=False,
            client_ip=client_ip,
            cost_ms=int((time.time() - started) * 1000),
            remark="用户名或密码错误",
        )
        raise HTTPException(status_code=401, detail="用户名或密码错误")

    # 登录成功：释放该 IP 的限流计数，避免正常用户被自己之前的失败拖累
    reset_ip(client_ip)

    token = create_access_token({
        "sub": user["usercode"],
        "accountname": user["accountname"],
        "account_id": user.get("account_id"),
    })
    # 记录成功日志
    system_svc.write_login_log(
        usercode=usercode,
        username=user["accountname"] or "",
        success=True,
        client_ip=client_ip,
        cost_ms=int((time.time() - started) * 1000),
    )
    return LoginOut(
        access_token=token,
        usercode=user["usercode"],
        accountname=user["accountname"],
        display_name=f"{user['usercode']} {user['accountname']}".strip(),
    )


@router.post(f"{settings.API_PREFIX}/auth/refresh")
def refresh_token(current_user: dict = Depends(get_current_user)):
    """静默续期：用当前有效令牌换一个新的同身份令牌。

    前端在收到 401 时会先调本接口重试一次，避免用户操作中途被踢回登录页。
    注意本接口依赖 get_current_user，令牌已过期时仍会返回 401（由前端跳登录）。
    """
    token = create_access_token({
        "sub": current_user.get("usercode"),
        "accountname": current_user.get("accountname"),
        "account_id": current_user.get("account_id"),
    })
    return {
        "access_token": token,
        "token_type": "bearer",
        "usercode": current_user.get("usercode"),
        "accountname": current_user.get("accountname"),
    }


def _client_ip(request: Request) -> str:
    """取真实客户端 IP：优先 X-Forwarded-For（Nginx 反代场景）。"""
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    real = request.headers.get("x-real-ip", "")
    if real:
        return real.strip()
    return request.client.host if request.client else ""


@router.get(f"{settings.API_PREFIX}/auth/me", response_model=UserOut)
def me(current_user: dict = Depends(get_current_user)):
    return UserOut(
        usercode=current_user["usercode"],
        accountname=current_user.get("accountname", ""),
        display_name=f"{current_user['usercode']} {current_user.get('accountname', '')}".strip(),
    )


@router.get(f"{settings.API_PREFIX}/modules", response_model=list[ModuleOut])
def list_modules(current_user: dict = Depends(get_current_user)):
    """主页面模块按钮，模块化扩展：后续新增模块在此注册即可"""
    return [
        ModuleOut(key="container", name="集装箱跟踪", icon="box", path="/container"),
        # 后续扩展示例：ModuleOut(key="xxx", name="XXX", icon="xxx", path="/xxx"),
    ]
