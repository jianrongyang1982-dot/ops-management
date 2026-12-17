"""
供应链控制塔 - FastAPI 主程序
"""
import json
import builtins
import logging
import time
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from urllib.parse import urlencode, parse_qsl

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, Response
from apscheduler.schedulers.background import BackgroundScheduler

from app.core.config import settings
from app.core.method_override import PostBodyAsGetMiddleware
from app.routers import (
    auth, dict, containers, sync, dashboard, performance, otb, bu, system, issue,
    menu, operation_log, request_log,     announcement, api_manage, notice, report,
    master_data, order, app_version, otb_planning, otb_product_shipment, data_permission,
    air_shipments, attachment, delivery_check, ration_diff, otb_price_band,
    otb_category_rule, whperf,
)
from app.services.logistics import freightower_service, logistics_service
from app.services.system import operation_log_service, request_log_service
from app.services.order import notice_service
from app.core.auth import decode_token

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

scheduler = BackgroundScheduler(timezone="Asia/Shanghai")


def job_sync_freightower():
    """定时同步[飞驼]：每 SYNC_INTERVAL_MINUTES 分钟一次（默认 30 分钟）

    只处理未完成记录（flag<>100 且未「到港+还柜」），同一提单只调一次接口。
    """
    logger.info("定时[飞驼]开始")
    try:
        result = freightower_service.sync_all()
        logger.info(
            "定时[飞驼]完成：扫描%s 回写%s 失败%s",
            result.get("scanned"), result.get("synced"), result.get("failed"),
        )
    except Exception as e:
        logger.exception("定时[飞驼]同步异常：%s", e)


def job_sync_logistics():
    """定时同步[物流]：每 SYNC_INTERVAL_MINUTES 分钟一次（默认 30 分钟）

    只处理商品(cargotype<>0)且未完成(flag<>100)的记录，与飞驼任务相互独立，
    飞驼接口慢/超时不会拖住物流同步。
    """
    logger.info("定时[物流]开始")
    try:
        result = logistics_service.sync_all_for_product()
        logger.info(
            "定时[物流]完成：扫描%s 同步%s 失败%s",
            result.get("scanned"), result.get("synced"), result.get("failed"),
        )
    except Exception as e:
        logger.exception("定时[物流]同步异常：%s", e)


def job_publish_notice():
    """定时通知：到点自动发布（每 5 分钟扫一次，比原来 30 分钟更贴近设定时间）"""
    try:
        n = notice_service.publish_scheduled()
        if n:
            logger.info("定时通知发布：%s 条", n)
    except Exception as e:
        logger.exception("定时通知发布异常：%s", e)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时注册定时任务：飞驼与物流各自独立，都是每 SYNC_INTERVAL_MINUTES 分钟一次。
    # 首跑不等到一个周期后：飞驼启动 90 秒后先跑一次，物流错开 3 分钟，避免同时压接口。
    interval = max(1, settings.SYNC_INTERVAL_MINUTES)
    now = datetime.now(scheduler.timezone)
    scheduler.add_job(
        job_sync_freightower,
        "interval",
        minutes=interval,
        id="sync_freightower",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
        next_run_time=now + timedelta(seconds=90),
    )
    scheduler.add_job(
        job_sync_logistics,
        "interval",
        minutes=interval,
        id="sync_logistics",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
        next_run_time=now + timedelta(minutes=3),
    )
    scheduler.add_job(
        job_publish_notice,
        "interval",
        minutes=5,
        id="publish_notice",
        replace_existing=True,
        next_run_time=now + timedelta(minutes=1),
    )
    scheduler.start()
    logger.info(
        "定时任务已启动：飞驼/物流每 %s 分钟（飞驼 90s 后首跑、物流 3min 后首跑），定时通知每 5 分钟",
        interval,
    )
    yield
    scheduler.shutdown(wait=False)
    logger.info("定时任务已关闭")


# 公网安全：生产环境关闭自动 API 文档，避免暴露全部接口结构。
# 通过 .env 的 APP_ENV=production 开启；开发环境保留便于调试。
_is_prod = settings.APP_ENV.lower() in ("prod", "production")
app = FastAPI(
    title=settings.APP_NAME,
    lifespan=lifespan,
    docs_url=None if _is_prod else "/docs",
    redoc_url=None if _is_prod else "/redoc",
    openapi_url=None if _is_prod else "/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def expand_json_to_pairs(raw_query: bytes):
    """解析原始 query string，把其中的 q=<JSON> 展开为普通键值对。

    - 无 q 或 q 非合法 JSON 对象时返回 None（保持原样，向后兼容）
    - 返回展开后的 pairs 列表（已丢弃 q 本身，保留其他参数）
    """
    pairs = parse_qsl(raw_query.decode("utf-8"), keep_blank_values=True)
    q_values = [v for k, v in pairs if k == "q"]
    if not q_values:
        return None
    try:
        payload = json.loads(q_values[-1])
    except (ValueError, TypeError):
        return None
    if not isinstance(payload, builtins.dict):
        return None
    out = [(k, v) for k, v in pairs if k != "q"]
    for k, v in payload.items():
        if v is None:
            continue
        if isinstance(v, bool):
            v = "true" if v else "false"
        elif isinstance(v, (builtins.dict, list)):
            v = json.dumps(v, ensure_ascii=False)
        out.append((k, str(v)))
    return out


@app.middleware("http")
async def expand_json_query(request: Request, call_next):
    """把 GET 的 ?q={"a":1,"b":"x"} 打包参数展开为标准 query 参数。

    前端统一把 GET 参数序列化到 q 中；此处在路由匹配前还原，
    使所有既有 GET 接口签名零改动，同时兼容传统 ?a=1&b=x 调用。

    注意：浏览器 GET 请求无法携带 body，因此以 query 中的 JSON 字符串
    作为载体，语义上等同于 JSON 传参。
    """
    if request.method in ("GET", "DELETE"):
        expanded = expand_json_to_pairs(request.scope.get("query_string", b""))
        if expanded is not None:
            request.scope["query_string"] = urlencode(expanded).encode("utf-8")
            # 清除 Starlette 缓存的 query_params，确保下游读到新值
            request.scope.pop("query_params", None)
            request.__dict__.pop("_query_params", None)
    return await call_next(request)


# 操作日志：这些路径不记录（登录有独立日志；日志查询接口自身避免污染）
_OPLOG_SKIP_PATHS = (
    "/api/auth/login",
    "/api/operation-log/",
)


@app.middleware("http")
async def audit_operation(request: Request, call_next):
    """全局记录所有写操作（POST/PUT/DELETE）到 bidb.ops_operation_log。

    读取 body 后重建 receive，保证下游路由仍能正常解析请求体。
    日志写入在响应返回后执行，且异常被 service 吞掉，绝不影响业务请求。
    """
    if request.method not in ("POST", "PUT", "DELETE"):
        return await call_next(request)

    path = request.url.path
    if any(path.startswith(s) for s in _OPLOG_SKIP_PATHS):
        return await call_next(request)

    started = time.perf_counter()
    body_bytes = await request.body()
    if body_bytes:
        # Starlette 缓存 body 后，下游需要重新注入 receive
        async def _replay_receive():
            return {"type": "http.request", "body": body_bytes, "more_body": False}
        request._receive = _replay_receive

    # 解析 token（仅取账号信息，不做强制鉴权；未登录也能记录为 anonymous）
    operator = ""
    operator_name = ""
    auth_header = request.headers.get("Authorization", "")
    if auth_header.lower().startswith("bearer "):
        payload = decode_token(auth_header[7:].strip()) or {}
        operator = payload.get("sub") or ""
        operator_name = payload.get("accountname") or ""

    query = request.url.query or ""
    full_url = path + ("?" + query if query else "")
    ip = (request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
          or request.headers.get("X-Real-IP", "")
          or (request.client.host if request.client else ""))
    ua = request.headers.get("User-Agent", "")
    lang = request.headers.get("Accept-Language", "zh-CN")
    if lang.startswith("en"):
        lang = "enUS"
    else:
        lang = "zhCN"

    status_code = 500
    response: Response | None = None
    try:
        response = await call_next(request)
        status_code = response.status_code
        return response
    finally:
        duration_ms = int((time.perf_counter() - started) * 1000)
        success = 200 <= status_code < 400
        try:
            operation_log_service.write_log(
                operator=operator,
                operator_name=operator_name,
                method=request.method,
                url=full_url,
                params=body_bytes or query,
                ip=ip,
                user_agent=ua,
                status_code=status_code,
                success=success,
                error_msg="" if success else f"HTTP {status_code}",
                duration_ms=duration_ms,
                lang=lang,
            )
        except Exception as exc:
            logger.warning("操作日志中间件异常: %s", exc)


# 请求日志：这些前缀不记录（静态资源/文档，避免刷屏）
_REQLOG_SKIP_PREFIXES = (
    "/assets/", "/docs", "/redoc", "/openapi.json", "/favicon.ico", "/health",
    "/container-template.xlsx",
)


@app.middleware("http")
async def record_all_requests(request: Request, call_next):
    """全局记录所有 API 请求（含 GET）到 bidb.ops_request_log。

    处于中间件最外层（最后注册），能捕获最终状态码与耗时。
    不读取 body，避免与 audit_operation 中间件的 body 重放冲突。
    日志写入异常被 service 吞掉，绝不影响业务请求。
    """
    path = request.url.path
    if not path.startswith("/api/") or any(path.startswith(p) for p in _REQLOG_SKIP_PREFIXES):
        return await call_next(request)

    started = time.perf_counter()
    query = request.url.query or ""
    ip = (request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
          or request.headers.get("X-Real-IP", "")
          or (request.client.host if request.client else ""))
    ua = request.headers.get("User-Agent", "")

    operator = ""
    operator_name = ""
    auth_header = request.headers.get("Authorization", "")
    if auth_header.lower().startswith("bearer "):
        payload = decode_token(auth_header[7:].strip()) or {}
        operator = payload.get("sub") or ""
        operator_name = payload.get("accountname") or ""

    lang_raw = request.headers.get("Accept-Language", "zh-CN")
    lang = "enUS" if lang_raw.startswith("en") else "zhCN"

    status_code = 500
    error_msg = ""
    try:
        response = await call_next(request)
        status_code = response.status_code
        if status_code >= 400:
            error_msg = f"HTTP {status_code}"
        return response
    except Exception as exc:
        error_msg = str(exc)[:500]
        raise
    finally:
        duration_ms = int((time.perf_counter() - started) * 1000)
        try:
            request_log_service.write_log(
                operator=operator,
                operator_name=operator_name,
                method=request.method,
                path=path,
                query_string=query,
                ip=ip,
                user_agent=ua,
                status_code=status_code,
                success=200 <= status_code < 400,
                duration_ms=duration_ms,
                error_msg=error_msg,
                lang=lang,
            )
        except Exception as exc:
            logger.warning("请求日志中间件异常: %s", exc)


# 方法覆盖中间件（最外层，最先执行）：
# 前端只读查询改为 POST + JSON body + X-HTTP-Method-Override: GET|DELETE，
# 由此把请求在路由匹配前还原为 GET/DELETE + query 参数，既有路由签名零改动。
app.add_middleware(PostBodyAsGetMiddleware)


app.include_router(auth.router)
app.include_router(dict.router)
app.include_router(containers.router)
app.include_router(sync.router)
app.include_router(dashboard.router)
app.include_router(performance.router)
app.include_router(otb.router)
app.include_router(bu.router)
app.include_router(system.router)
app.include_router(issue.router)
app.include_router(menu.router)
app.include_router(operation_log.router)
app.include_router(request_log.router)
app.include_router(announcement.router)
app.include_router(api_manage.router)
app.include_router(notice.router)
app.include_router(report.router)
app.include_router(master_data.router)
app.include_router(order.router)
app.include_router(app_version.router)
app.include_router(otb_planning.router)
app.include_router(otb_product_shipment.router)
app.include_router(otb_price_band.router)
app.include_router(otb_category_rule.router)
app.include_router(data_permission.router)
app.include_router(air_shipments.router)
app.include_router(attachment.router)
app.include_router(delivery_check.router)
app.include_router(ration_diff.router)
app.include_router(whperf.router)


@app.get("/health")
def health():
    return {"status": "ok", "app": settings.APP_NAME}


@app.get("/container-template.xlsx", include_in_schema=False)
def download_template():
    path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static", "container-template.xlsx")
    if os.path.exists(path):
        return FileResponse(
            path,
            filename="container_template.xlsx",
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
    return {"detail": "模板文件不存在"}


# 静态文件托管（前端构建产物）
import os
STATIC_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static")
ASSETS_DIR = os.path.join(STATIC_DIR, "assets")
if os.path.isdir(ASSETS_DIR):
    app.mount("/assets", StaticFiles(directory=ASSETS_DIR), name="assets")

# App 版本包：必须挂在 SPA 兜底路由之前，否则 /app-releases/* 会被 index.html 吞掉
RELEASES_DIR = os.path.join(STATIC_DIR, "app", "releases")
if os.path.isdir(RELEASES_DIR):
    app.mount("/app-releases", StaticFiles(directory=RELEASES_DIR), name="app-releases")

if os.path.isfile(os.path.join(STATIC_DIR, "index.html")):
    @app.get("/{full_path:path}", include_in_schema=False)
    def spa(full_path: str):
        return FileResponse(os.path.join(STATIC_DIR, "index.html"))
