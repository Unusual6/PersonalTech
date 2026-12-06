"""MCP Client 标准示例：用 stdio 拉起 server.py，走完 握手 → 发现 → 调用 全流程。

运行（需要 Python >= 3.10，且已安装 mcp 包）：
    pip install "mcp>=1.10"
    python client.py

对应 Project/AI/mcp.md §3 的时序：
    initialize → tools/list → tools/call → （可选）resources/read、prompts/get
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.types import CallToolResult, TextContent
from pydantic import AnyUrl

# 同一个解释器启动 server，保证能 import 到已安装的 mcp 包
SERVER_PATH = Path(__file__).resolve().with_name("server.py")


def flatten(result: CallToolResult) -> str:
    """把 CallToolResult.content 拍平成文本，便于示例里直接打印。

    真实平台在这里做的是"结果归一化"：{status, data, artifacts, metrics}。
    """
    return "\n".join(
        block.text for block in result.content if isinstance(block, TextContent)
    )


async def main() -> None:
    # 传输层：client 以子进程方式拉起 server，用 stdin/stdout 传 JSON-RPC 2.0
    params = StdioServerParameters(command=sys.executable, args=[str(SERVER_PATH)])

    async with stdio_client(params) as (read_stream, write_stream):
        # 协议层：ClientSession 负责编解码、请求/响应配对、能力协商
        async with ClientSession(read_stream, write_stream) as session:
            # ---------- 1. 握手：版本 + capabilities，决定后续降级路径 ----------
            init = await session.initialize()
            print("== 1. initialize ==")
            print(f"protocolVersion : {init.protocolVersion}")
            print(f"serverInfo      : {init.serverInfo.name} {init.serverInfo.version}")
            print(f"capabilities    : {init.capabilities.model_dump(exclude_none=True)}")

            # ---------- 2. 能力发现：tools/list（结果应缓存，重连才失效） ----------
            tools = await session.list_tools()
            print("\n== 2. tools/list ==")
            for tool in tools.tools:
                first_line = (tool.description or "").splitlines()[0]
                print(f"- {tool.name}: {first_line}")
                print(f"  required: {tool.inputSchema.get('required', [])}")
                print(f"  annotations: {tool.annotations.model_dump(exclude_none=True)}")

            # ---------- 3. 正常调用：name + arguments ----------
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

            # ---------- 4. 失败调用：server 抛异常 → isError=True ----------
            # 参数越界属于业务校验失败：打回模型重新生成，不能原样重试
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

            # ---------- 5. 只读资源：用 URI 定位，不占设备 ----------
            print("\n== 5. resources/read ==")
            content = await session.read_resource(
                AnyUrl("lab://devices/liquid-handler-01/status")
            )
            first = content.contents[0]
            print(getattr(first, "text", first))

            # ---------- 6. 提示词模板：带参数取回，由 Host 拼进上下文 ----------
            print("\n== 6. prompts/get ==")
            prompt = await session.get_prompt(
                "plan_transfer", {"goal": "把 A1 的样本转到新板并离心 10 分钟"}
            )
            for message in prompt.messages:
                print(message.content.text)

            print("\n== done ==")


if __name__ == "__main__":
    # 会话里所有请求都带 request id，异步并发；示例按顺序 await 只为逐步展示
    asyncio.run(main())
