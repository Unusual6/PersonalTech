"""MCP Client 示例：Streamable HTTP 远端接入形态（对照 client.py 的本地 stdio 形态）。

先启动服务端（另一个终端）：
    python server_http.py
再运行本客户端：
    python client_http.py
    MCP_SERVER_URL=http://10.0.0.8:8000/mcp MCP_AUTH_TOKEN=xxx python client_http.py

与 stdio 示例的差异：
1. 传输层：不再拉起子进程，改为 URL + HTTP POST / SSE，可跨机器、跨网络；
2. 会话：initialize 响应头下发 Mcp-Session-Id，SDK 自动在后续请求携带；
   SSE 断线后按 Last-Event-ID 续传（SDK 内部处理，业务无感）；
3. 鉴权：HTTP 头（Bearer），TLS 由部署层保证；
4. 并发：一个 server 同时服务多个 client，会话隔离在服务端，见 concurrent_smoke()。
"""

from __future__ import annotations

import asyncio
import os

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client
from mcp.types import CallToolResult, TextContent
from pydantic import AnyUrl

SERVER_URL = os.environ.get("MCP_SERVER_URL", "http://127.0.0.1:8000/mcp")
_AUTH = os.environ.get("MCP_AUTH_TOKEN")
HEADERS = {"Authorization": f"Bearer {_AUTH}"} if _AUTH else None


def flatten(result: CallToolResult) -> str:
    """同 client.py：把 content 块拍平成文本，便于示例里直接打印。"""
    return "\n".join(
        block.text for block in result.content if isinstance(block, TextContent)
    )


async def main() -> None:
    # 传输层：用 URL 建连；返回值比 stdio 多一个 get_session_id
    async with streamablehttp_client(SERVER_URL, headers=HEADERS) as (
        read_stream,
        write_stream,
        get_session_id,
    ):
        # 协议层：仍是 ClientSession，编解码、请求/响应配对、能力协商完全一致
        async with ClientSession(read_stream, write_stream) as session:
            # ---------- 1. 握手：远端会话在此建立 ----------
            init = await session.initialize()
            print("== 1. initialize ==")
            print(f"endpoint        : {SERVER_URL}")
            print(f"protocolVersion : {init.protocolVersion}")
            print(f"serverInfo      : {init.serverInfo.name} {init.serverInfo.version}")
            # Mcp-Session-Id 由服务端在 initialize 响应头下发，后续请求 SDK 自动携带
            print(f"Mcp-Session-Id  : {get_session_id()}")

            # ---------- 2. 能力发现：远端场景建议把结果缓存到磁盘，断网也能降级 ----------
            tools = await session.list_tools()
            print("\n== 2. tools/list ==")
            for tool in tools.tools:
                first_line = (tool.description or "").splitlines()[0]
                print(f"- {tool.name}: {first_line}")

            # ---------- 3. 正常调用 ----------
            print("\n== 3. tools/call（正常）==")
            result = await session.call_tool(
                "transfer_liquid",
                {
                    "source_plate": "P-2026-001",
                    "target_plate": "P-2026-002",
                    "wells": ["A1", "A2", "A3"],
                    "volume_ul": 100,
                },
            )
            print(f"isError = {result.isError}")
            print(flatten(result))

            # ---------- 4. 失败调用：参数越界 → isError=True，打回模型重新生成 ----------
            print("\n== 4. tools/call（参数越界）==")
            bad = await session.call_tool(
                "transfer_liquid",
                {
                    "source_plate": "P-2026-001",
                    "target_plate": "P-2026-002",
                    "wells": ["A1"],
                    "volume_ul": 5000,
                },
            )
            print(f"isError = {bad.isError}")
            print(flatten(bad))

            # ---------- 5. 只读资源 ----------
            print("\n== 5. resources/read ==")
            content = await session.read_resource(
                AnyUrl("lab://devices/liquid-handler-01/status")
            )
            first = content.contents[0]
            print(getattr(first, "text", first))

            # ---------- 6. 提示词模板 ----------
            print("\n== 6. prompts/get ==")
            prompt = await session.get_prompt(
                "plan_transfer", {"goal": "把 A1 的样本转到新板并离心 10 分钟"}
            )
            for message in prompt.messages:
                print(message.content.text)

            print("\n== done ==")


async def concurrent_smoke(n: int = 3) -> None:
    """一个 server，N 个 client：各自独立握手、各自持有 Mcp-Session-Id。

    这是 HTTP 形态相对 stdio 的本质差异——stdio 下一个 server 进程只服务一个客户端。
    """
    token_suffix = {"Authorization": f"Bearer {_AUTH}"} if _AUTH else None

    async def one(i: int) -> None:
        async with streamablehttp_client(
            SERVER_URL, headers=token_suffix
        ) as (read_stream, write_stream, get_session_id):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                result = await session.call_tool(
                    "centrifuge_run", {"rpm": 12000, "minutes": 1}
                )
                sid = (get_session_id() or "")[:8]
                print(f"client-{i} session={sid}... -> {flatten(result)}")

    await asyncio.gather(*(one(i) for i in range(n)))


if __name__ == "__main__":
    asyncio.run(main())
    # 想验证"一个服务端并发服务多客户端"时，取消下面这行的注释：
    # asyncio.run(concurrent_smoke())
