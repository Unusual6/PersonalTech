"""MCP Server 标准示例：把"设备能力"暴露成 MCP 工具 / 资源 / 提示词。

- 传输：stdio（由 client.py 以子进程方式拉起；生产环境可换 streamable-http）
- 协议：JSON-RPC 2.0，握手、发现、调用三段时序见 Project/AI/mcp.md §3

工程上必须遵守的一条：stdio 传输下 stdout 是协议通道（一行一条 JSON-RPC 消息），
调试信息只能写 stderr 或走 logging，任何 print() 到 stdout 都会让客户端解析失败。
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

mcp = FastMCP("lab-device-server")

# ---------------------------------------------------------------------------
# 用内存字典模拟真实设备状态，示例不关心持久化与并发
# ---------------------------------------------------------------------------
_DEVICES: dict[str, dict[str, Any]] = {
    "liquid-handler-01": {"status": "idle", "consumable_ul": 8000},
    "centrifuge-01": {"status": "idle", "max_rpm": 14000},
}


# ---------------------------------------------------------------------------
# 工具（tools）：函数签名 + docstring 直接生成 name / description / inputSchema
# docstring 是写给"模型"看的，写清副作用、单位、边界，比写"执行某某操作"有用
# ---------------------------------------------------------------------------
@mcp.tool(
    title="孔板间液体转移",
    annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=True, idempotentHint=False),
)
def transfer_liquid(
    source_plate: str,
    target_plate: str,
    wells: list[str],
    volume_ul: float,
) -> dict[str, Any]:
    """在工作站上把源孔板指定孔位的液体转移到目标孔板。

    此操作会消耗吸头并改变样本状态，不可自动撤销。
    volume_ul 单位为微升，取值范围 [1, 1000]；单次调用最多 96 孔。
    """
    if not wells:
        raise ValueError("wells 不能为空")
    if len(wells) > 96:
        raise ValueError(f"单次最多 96 孔，收到 {len(wells)} 个")
    if not 1 <= volume_ul <= 1000:
        raise ValueError(f"volume_ul 超出范围 [1, 1000]，收到 {volume_ul}")

    device = _DEVICES["liquid-handler-01"]
    total_ul = volume_ul * len(wells)
    if total_ul > device["consumable_ul"]:
        raise RuntimeError(
            f"耗材不足：本次需要 {total_ul} µL，剩余 {device['consumable_ul']} µL"
        )

    device["consumable_ul"] -= total_ul
    device["status"] = "idle"  # 示例是同步执行，调用返回即结束

    return {
        "status": "succeeded",
        "source_plate": source_plate,
        "target_plate": target_plate,
        "wells": len(wells),
        "volume_ul": volume_ul,
        "consumable_left_ul": device["consumable_ul"],
        "finished_at": datetime.now(timezone.utc).isoformat(),
    }


@mcp.tool(
    title="离心机运行",
    annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=True),
)
def centrifuge_run(rpm: int, minutes: int) -> dict[str, Any]:
    """启动离心机并同步等待运行结束。

    rpm 取值范围 [1000, 14000]；minutes 取值范围 [1, 30]。
    相同参数重复调用结果一致（幂等），失败后可安全重试。
    """
    if not 1000 <= rpm <= 14000:
        raise ValueError(f"rpm 超出范围 [1000, 14000]，收到 {rpm}")
    if not 1 <= minutes <= 30:
        raise ValueError(f"minutes 超出范围 [1, 30]，收到 {minutes}")

    return {"status": "succeeded", "rpm": rpm, "minutes": minutes, "device": "centrifuge-01"}


# ---------------------------------------------------------------------------
# 资源（resources）：只读、可被客户端缓存的数据，用 URI 定位，不占设备
# ---------------------------------------------------------------------------
@mcp.resource("lab://devices")
def list_devices() -> str:
    """设备清单（只读）。"""
    return "\n".join(sorted(_DEVICES))


@mcp.resource("lab://devices/{device_id}/status")
def device_status(device_id: str) -> str:
    """查询单台设备的当前状态（只读、无副作用）。"""
    device = _DEVICES.get(device_id)
    if device is None:
        raise ValueError(f"未知设备 {device_id}，可选：{sorted(_DEVICES)}")
    return json.dumps({"device_id": device_id, **device}, ensure_ascii=False)


# ---------------------------------------------------------------------------
# 提示词（prompts）：可复用的模板，由客户端带参数取回后自己拼进上下文
# ---------------------------------------------------------------------------
@mcp.prompt(title="孔板转移计划")
def plan_transfer(goal: str) -> str:
    """把一句话目标拆成有序的 MCP 工具调用序列。"""
    return (
        "你是实验室设备调度助手，可用工具如下：\n"
        "- transfer_liquid(source_plate, target_plate, wells, volume_ul)\n"
        "- centrifuge_run(rpm, minutes)\n"
        f"目标：{goal}\n"
        "只输出 JSON 调用计划（数组，每项含 tool 与 arguments），不要解释。"
    )


if __name__ == "__main__":
    # 默认即 stdio；显式写出，便于以后改成 transport="streamable-http"
    mcp.run(transport="stdio")
