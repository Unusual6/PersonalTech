"""MCP Server 示例：Streamable HTTP 远端接入形态（对照 server.py 的本地 stdio 形态）。

- 传输：streamable-http，单端点（默认 /mcp）：
    POST 发送客户端消息，服务端回 application/json 或 text/event-stream；
    GET  可选，打开 SSE 流接收服务端主动消息；
    会话由 initialize 响应头 Mcp-Session-Id 标识，客户端后续请求自动携带。
- 能力定义完全复用 server.py（工具 / 资源 / 提示词），差异只在传输层：
    stdio = 一个客户端独占一个子进程，进程即会话；
    HTTP  = 一个常驻服务进程服务 N 个客户端，会话隔离在服务端。
- 运行（需要已安装 mcp 与 uvicorn）：
    python server_http.py                                  # 默认 127.0.0.1:8000，路径 /mcp
    MCP_HOST=0.0.0.0 MCP_PORT=8000 python server_http.py
    uvicorn server_http:app --host 0.0.0.0 --port 8000     # 等效，便于用 --workers 等参数

生产化清单（示例之外必须补的）：
1. 鉴权：远端一律 OAuth 2.1 / Bearer + TLS；下面用 MCP_AUTH_TOKEN 演示最小中间件，
   真实场景由网关或 OAuth 资源服务器（RFC 9728）完成。
2. 会话粘性：Mcp-Session-Id 绑定在单副本内存里，多副本部署需要网关粘性路由，
   或配置共享 event_store，否则会话落到另一副本会 404。
3. 反向代理：SSE 必须关闭响应缓冲（如 nginx proxy_buffering off），
   读超时大于客户端的 sse_read_timeout。
4. 安全：DNS rebinding 防护默认只放行 localhost，浏览器跨域需显式配置
   mcp.settings.transport_security.allowed_origins。
5. 无状态部署：设 mcp.settings.stateless_http = True 可跑在 serverless 上，
   每次请求独立、不维持会话（代价是丢掉服务端主动通知与续传能力）。
"""

from __future__ import annotations

import os

import uvicorn
from starlette.types import ASGIApp, Receive, Scope, Send

# 复用 stdio 示例里的 FastMCP 实例与全部能力定义，避免两份 schema 漂移
from server import mcp


class RequireBearer:
    """最小 ASGI 鉴权中间件：只拦 HTTP 请求，lifespan 等其它 scope 原样透传。"""

    def __init__(self, app: ASGIApp, token: str) -> None:
        self.app = app
        self.token = token

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http":
            headers = {k.decode().lower(): v.decode() for k, v in scope["headers"]}
            if headers.get("authorization") != f"Bearer {self.token}":
                body = b'{"error":"unauthorized"}'
                await send(
                    {
                        "type": "http.response.start",
                        "status": 401,
                        "headers": [
                            (b"content-type", b"application/json"),
                            (b"content-length", str(len(body)).encode()),
                            (b"www-authenticate", b'Bearer realm="mcp"'),
                        ],
                    }
                )
                await send({"type": "http.response.body", "body": body})
                return
        await self.app(scope, receive, send)


def build_app() -> ASGIApp:
    # Starlette 应用，路由即 settings.streamable_http_path（默认 /mcp），
    # lifespan 里负责启动/停止 SessionManager，uvicorn 会自动驱动。
    app: ASGIApp = mcp.streamable_http_app()
    token = os.environ.get("MCP_AUTH_TOKEN")
    return RequireBearer(app, token) if token else app


app = build_app()


if __name__ == "__main__":
    uvicorn.run(
        app,
        host=os.environ.get("MCP_HOST", "127.0.0.1"),
        port=int(os.environ.get("MCP_PORT", "8000")),
    )
