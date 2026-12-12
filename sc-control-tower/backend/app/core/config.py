"""
应用配置 - 所有敏感信息从环境变量/.env读取，不写入代码
"""
import base64
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # 应用
    APP_NAME: str = "供应链控制塔"
    APP_ENV: str = "dev"
    API_PREFIX: str = "/api"
    SECRET_KEY: str = "change-me-in-production-please-use-a-long-random-string"
    # 令牌有效期：12 小时（720 分钟）。超过有效期后前端会提示用户重新登录。
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 720

    # OceanBase (MySQL 模式)
    DB_HOST: str = "80.238.234.89"
    DB_PORT: int = 6883
    DB_USER: str = "roc@roc#rocob"
    # 密码含特殊字符(! #等)，用 base64 存储避免 dotenv 解析问题
    DB_PASSWORD_B64: str = ""
    DB_NAME: str = "ipcmdb"
    DB_CHARSET: str = "utf8mb4"
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20

    # WMS 数据库（绩效系数 westlake_WorkPrice 所在库）
    WMS_DB_HOST: str = "80.238.234.89"
    WMS_DB_PORT: int = 6883
    WMS_DB_USER: str = "wms@roc#rocob"
    WMS_DB_PASSWORD_B64: str = ""
    WMS_DB_NAME: str = "iscewmsdb"
    WMS_DB_CHARSET: str = "utf8mb4"

    @property
    def WMS_DB_PASSWORD(self) -> str:
        if self.WMS_DB_PASSWORD_B64:
            try:
                return base64.b64decode(self.WMS_DB_PASSWORD_B64).decode()
            except Exception:
                pass
        return ""

    @property
    def DB_PASSWORD(self) -> str:
        if self.DB_PASSWORD_B64:
            try:
                return base64.b64decode(self.DB_PASSWORD_B64).decode()
            except Exception:
                pass
        return ""

    # 飞驼开放平台
    FREIGHTOWER_TOKEN_URL: str = "http://openapi.freightower.com/auth/api/token"
    FREIGHTOWER_QUERY_URL: str = "http://openapi.freightower.com/application/v1/query"
    # 空运：先订阅（POST /air/subscribe 取订阅ID），再按订阅ID查询（GET /air/observer/{订阅ID}）
    FREIGHTOWER_AIR_SUBSCRIBE_URL: str = "http://openapi.freightower.com/air/subscribe"
    FREIGHTOWER_AIR_OBSERVER_URL: str = "http://openapi.freightower.com/air/observer"
    FREIGHTOWER_CLIENT_ID: str = "f19969576877957a1"
    FREIGHTOWER_SECRET: str = "123456"

    # 定时同步
    SYNC_INTERVAL_MINUTES: int = 30

    # 现场服务工单 / 运输管理附件存储（设计阶段配置，暂未启用业务代码）
    # bucket 名固定为 xc-attach / xc-public，不做环境变量覆盖
    XUANCHEN_STORAGE_TYPE: str = "minio"
    XUANCHEN_MINIO_ENDPOINT: str = "http://scct.westlakeerp.com:9000"
    XUANCHEN_MINIO_AK: str = ""
    XUANCHEN_MINIO_SK: str = ""
    XUANCHEN_MINIO_PRESIGN_EXPIRE: int = 600

    # CORS：公网禁止 "*" + allow_credentials 的危险组合（等价于任意站点带凭证访问）。
    # 本机开发用 Vite 5173；生产通过环境变量 CORS_ORIGINS='["https://your.domain"]' 覆盖。
    CORS_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:8001",
        "http://127.0.0.1:8001",
    ]


settings = Settings()
