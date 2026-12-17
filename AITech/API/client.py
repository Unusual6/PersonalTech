"""标准 API 客户端示例（httpx）：演示 GET / POST 的正确调用姿势。

用法（先在另一个终端执行 `python server.py` 启动服务）：
    python client.py

覆盖的调用姿势：
1. 一个 Client 复用连接 + 统一超时；不要每次请求都新建连接
2. GET：query 参数用 params= 传字典，不要手动拼 URL 字符串
3. POST：请求体用 json= 传字典（自动设 Content-Type 并序列化）
4. 创建成功是 201，从 Location 头拿到新资源地址，再 GET 一次形成闭环
5. 非 2xx 统一用 raise_for_status() 抛出 HTTPStatusError；404 / 422 的错误体怎么读

生产环境再加两点（注释里给出写法）：
- 重试：httpx.HTTPTransport(retries=2) 只重试建连类错误；POST 非幂等，
  业务层要做失败重试必须配幂等键（Idempotency-Key 头 / 业务唯一号），否则会重复创建
- 鉴权：headers={"Authorization": f"Bearer {token}"}，token 不要硬编码进代码
"""

import json
import os
import sys
from typing import Any

import httpx

BASE_URL = os.environ.get("API_BASE_URL", "http://127.0.0.1:8000")


def dump(title: str, resp: httpx.Response) -> None:
    """统一打印：方法 路径 -> 状态码，以及格式化后的 JSON 响应体。"""
    print(f"\n=== {title} ===")
    print(f"{resp.request.method} {resp.request.url.path} -> {resp.status_code}")
    try:
        print(json.dumps(resp.json(), ensure_ascii=False, indent=2))
    except ValueError:
        print(resp.text)


def main() -> int:
    with httpx.Client(
        base_url=BASE_URL,
        timeout=10.0,  # 必须有超时：没有超时的 HTTP 调用在生产上迟早把线程拖死
        headers={"User-Agent": "lab-task-client/1.0"},
        # transport=httpx.HTTPTransport(retries=2),  # 需要建连重试时打开
    ) as client:
        # 1) GET：先探活，确认服务可达
        resp = client.get("/healthz")
        resp.raise_for_status()
        dump("GET /healthz 健康检查", resp)

        # 2) POST：创建任务，成功状态码是 201 Created（不是 200）
        payload: dict[str, Any] = {
            "device_id": "liquid-handler-01",
            "command": "transfer_liquid",
            "params": {
                "source_plate": "P1",
                "target_plate": "P2",
                "wells": ["A1", "A2"],
                "volume_ul": 50,
            },
        }
        resp = client.post("/api/v1/tasks", json=payload)
        resp.raise_for_status()
        dump("POST /api/v1/tasks 创建任务", resp)
        location = resp.headers["location"]
        print(f"Location: {location}")

        # 3) GET：按 Location 回查刚创建的资源（标准 REST 创建闭环）
        resp = client.get(location)
        resp.raise_for_status()
        dump("GET <Location> 回查新任务", resp)

        # 4) GET：列表 + 过滤 + 分页，query 参数一律走 params=
        resp = client.get(
            "/api/v1/tasks",
            params={"status": "pending", "limit": 5, "offset": 0},
        )
        resp.raise_for_status()
        data = resp.json()
        print("\n=== GET /api/v1/tasks?status=pending&limit=5 列表 ===")
        print(f"200，total={data['total']}，本页 {len(data['items'])} 条")

        # 5) 404：资源不存在，raise_for_status 抛出 HTTPStatusError，错误体在 response.json()
        try:
            client.get("/api/v1/tasks/not-exist").raise_for_status()
        except httpx.HTTPStatusError as exc:
            print("\n=== GET 不存在的任务 ===")
            print(f"{exc.response.status_code} -> {exc.response.json()}")

        # 6) 422：请求体不合法，服务端逐字段返回校验错误
        bad_payload = {"device_id": "", "command": "transfer_liquid"}  # device_id 为空串
        resp = client.post("/api/v1/tasks", json=bad_payload)
        print("\n=== POST 非法请求体 ===")
        print(f"{resp.status_code}，校验失败字段：")
        for err in resp.json()["detail"]:
            print(f"  - {'.'.join(str(p) for p in err['loc'])}: {err['msg']}")

    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except httpx.ConnectError:
        print(f"连接失败：请先在另一个终端运行 `python server.py`（预期地址 {BASE_URL}）")
        sys.exit(1)
