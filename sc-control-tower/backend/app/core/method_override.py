"""HTTP 方法覆盖中间件（集中式「GET→POST+body」改造的后端一半）。

背景 / 目的：
    前端把「只读查询类」的 GET/DELETE（原本带参数）统一改为
    `POST + application/json body + X-HTTP-Method-Override: GET|DELETE`
    发送，使 URL 不再出现 `?q={"...":...}`、请求体为标准 JSON（对齐企业接口风格）。

    为避免改动 156 个既有 GET 路由的函数签名，由本中间件在「路由匹配之前」
    把方法改回 GET/DELETE，并把 JSON body 展开为标准 query 参数，
    从而下游既有路由像收到普通 GET/DELETE 一样工作（签名零改动）。

与既有 `expand_json_query` 中间件的关系：
    - 旧约定 `GET ?q=<JSON>` 仍完整保留（向后兼容）；
    - 新约定走本中间件，二者互不影响。

注意：
    - 本中间件需注册在中间件栈的最外层（最后 add_middleware），保证最先执行；
    - 仅处理带 `X-HTTP-Method-Override` 头的 POST，其它请求原样透传；
    - body 被读取后，下游以「空 body 的 GET/DELETE」继续，不会阻塞。
"""
import json
import builtins
from urllib.parse import parse_qsl, urlencode

_OVERRIDE_HEADER = b"x-http-method-override"
# 允许被覆盖到的目标方法（前端只会用 GET / DELETE）
_ALLOWED_TARGETS = ("GET", "DELETE")


def _payload_to_pairs(payload, existing):
    """把 JSON body 的键值展开为 query pairs（与 expand_json_query 口径一致）。"""
    out = [(k, v) for k, v in existing if k != "q"]
    for k, v in payload.items():
        if v is None:
            continue
        if isinstance(v, bool):
            v = "true" if v else "false"
        elif isinstance(v, (builtins.dict, list)):
            v = json.dumps(v, ensure_ascii=False)
        out.append((k, str(v)))
    return out


class PostBodyAsGetMiddleware:
    """把 `POST + X-HTTP-Method-Override` 还原为目标方法 + query 参数。"""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope.get("type") != "http" or scope.get("method") != "POST":
            await self.app(scope, receive, send)
            return

        headers = dict((k.lower(), v) for k, v in (scope.get("headers") or []))
        override = headers.get(_OVERRIDE_HEADER, b"").decode("latin-1").upper().strip()
        if override not in _ALLOWED_TARGETS:
            await self.app(scope, receive, send)
            return

        # 读取完整 body（JSON）
        chunks = []
        while True:
            msg = await receive()
            if msg["type"] == "http.request":
                chunks.append(msg.get("body", b""))
                if not msg.get("more_body", False):
                    break
            elif msg["type"] == "http.disconnect":
                break
        raw = b"".join(chunks)
        try:
            payload = json.loads(raw) if raw else {}
        except (ValueError, TypeError):
            payload = {}

        new_scope = dict(scope)
        new_scope["method"] = override
        if isinstance(payload, builtins.dict) and payload:
            existing = parse_qsl(scope.get("query_string", b"").decode("utf-8"), keep_blank_values=True)
            new_scope["query_string"] = urlencode(_payload_to_pairs(payload, existing)).encode("utf-8")
        # 去掉与请求体相关的头，避免下游继续等待 body
        new_scope["headers"] = [
            (k, v) for k, v in (scope.get("headers") or [])
            if k.lower() not in (b"content-length", b"content-type", _OVERRIDE_HEADER)
        ]

        async def empty_receive():
            return {"type": "http.request", "body": b"", "more_body": False}

        await self.app(new_scope, empty_receive, send)
