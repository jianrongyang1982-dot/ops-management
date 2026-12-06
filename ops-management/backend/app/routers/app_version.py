"""
App 版本检查：免登录，只读发布清单 versions.json。

发布目录：backend/static/app/releases/
访问地址：/app-releases/{version}/{file}
"""
import json
import os
import re
from typing import Any, Dict

from fastapi import APIRouter, Query
from fastapi.responses import JSONResponse

from app.core.config import settings

router = APIRouter(prefix=f"{settings.API_PREFIX}/app", tags=["移动端"])

_BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RELEASES_DIR = os.path.join(_BACKEND_DIR, "static", "app", "releases")
VERSIONS_FILE = os.path.join(RELEASES_DIR, "versions.json")


def _version_tuple(value: Any) -> tuple:
    parts = re.findall(r"\d+", str(value or ""))
    nums = tuple(int(x) for x in parts[:3])
    while len(nums) < 3:
        nums += (0,)
    return nums


def _newer(latest: Any, current: Any) -> bool:
    return _version_tuple(latest) > _version_tuple(current)


def _load_manifest() -> Dict[str, Any]:
    if not os.path.isfile(VERSIONS_FILE):
        return {}
    try:
        with open(VERSIONS_FILE, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _no_update() -> Dict[str, Any]:
    return {
        "update": False,
        "latest": "",
        "versionCode": 0,
        "type": "",
        "url": "",
        "sha256": "",
        "force": False,
        "note": "",
    }


@router.get("/version")
def get_app_version(
    platform: str = Query("android", description="android / ios"),
    version: str = Query("", description="客户端原生包版本名 plus.runtime.version"),
    code: int = Query(0, ge=0, description="客户端原生包版本号 plus.runtime.versionCode"),
    wgt: str = Query("", description="当前资源包版本名 plus.runtime.getProperty().version"),
):
    """检查是否有新版本。接口免登录，只返回发布清单中登记的信息。"""
    plat = str(platform or "android").strip().lower()
    if plat not in ("android", "ios"):
        plat = "android"

    manifest = _load_manifest()
    item = manifest.get(plat)
    if not isinstance(item, dict) or not item.get("latest"):
        return JSONResponse(
            content=_no_update(),
            headers={"Cache-Control": "no-store"},
        )

    latest = str(item.get("latest", ""))
    latest_code = int(item.get("versionCode") or 0)
    update_type = str(item.get("type") or "full").lower()

    # 资源包热更新：比较资源包版本；整包/商店：比较原生包版本号。
    if update_type == "wgt":
        current = wgt or version
        need_update = _newer(latest, current)
    else:
        need_update = latest_code > code

    payload = {
        "update": need_update,
        "latest": latest,
        "versionCode": latest_code,
        "type": update_type,
        "url": str(item.get("url") or ""),
        "sha256": str(item.get("sha256") or ""),
        "force": bool(item.get("force")),
        "note": str(item.get("note") or ""),
    }
    return JSONResponse(content=payload, headers={"Cache-Control": "no-store"})
