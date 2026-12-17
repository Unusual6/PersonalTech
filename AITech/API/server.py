"""标准 REST 接口示例（FastAPI）：GET 查询 + POST 创建，可直接运行。

配套文件：
- server.py         本文件，服务端：路由 + Pydantic 校验 + 自动 OpenAPI 文档
- client.py         客户端：httpx 调用 GET / POST，演示超时、重试与错误处理
- index.html        最小前端页面：原生 fetch 调 GET / POST，由本服务在 / 直接下发
- requirements.txt  依赖清单

运行（Python 3.9+）：
    cd AITech/API
    pip install -r requirements.txt
    python server.py                         # 等价于 uvicorn server:app --host 127.0.0.1 --port 8000
    python client.py                         # 另开一个终端，串联调用下面全部接口
    open http://127.0.0.1:8000/              # 最小前端页面（index.html），点按钮即可联调
    open http://127.0.0.1:8000/docs          # Swagger UI，可直接 Try it out 发请求

接口一览（REST 语义）：
    GET  /healthz                  存活探针
    GET  /api/v1/tasks             列表：query 参数过滤 + 分页，幂等、无副作用
    GET  /api/v1/tasks/{task_id}   详情：path 参数定位资源，不存在返回 404
    POST /api/v1/tasks             创建：JSON body，成功返回 201 + Location 头

状态码约定：
    200 查询成功           201 创建成功（带 Location 头）      404 资源不存在
    422 参数校验失败（Pydantic 自动拦截，进不到业务函数）      500 未捕获异常（不要手写，交给框架/网关）

选型理由：FastAPI 把"校验（Pydantic）—路由—文档（OpenAPI）"收敛到同一份类型注解里，
非法请求在入口就被挡掉，是当前 Python 服务端的事实标准；
客户端用 httpx（requests 的现代替代，同一套 API 同时支持同步/异步）。
"""

import os
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional

import uvicorn
from fastapi import FastAPI, HTTPException, Query, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

_API_DIR = Path(__file__).resolve().parent

# ---------------------------------------------------------------------------
# 存储：示例用内存字典模拟数据库，进程重启即清空；生产换成 DB / 任务队列
# ---------------------------------------------------------------------------
_TASKS: Dict[str, "Task"] = {}


class TaskStatus(str, Enum):
    """枚举值会出现在 OpenAPI 文档里，客户端可据此生成下拉选项 / SDK。"""

    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class TaskCreate(BaseModel):
    """POST /api/v1/tasks 的请求体。

    Field(...) 同时承担两件事：入口校验（不满足直接 422）+ OpenAPI 文档描述。
    """

    device_id: str = Field(
        min_length=1,
        max_length=64,
        description="目标设备 ID",
        examples=["liquid-handler-01"],
    )
    command: str = Field(
        min_length=1,
        max_length=200,
        description="要执行的指令名",
        examples=["transfer_liquid"],
    )
    params: Dict[str, Any] = Field(
        default_factory=dict,
        description="指令参数，透传给设备",
        examples=[{"wells": ["A1", "A2"], "volume_ul": 50}],
    )


class Task(BaseModel):
    """响应模型：约束返回结构，FastAPI 返回前按它序列化与校验，保证契约不漂移。"""

    id: str = Field(description="任务 ID")
    device_id: str = Field(description="目标设备 ID")
    command: str = Field(description="要执行的指令名")
    params: Dict[str, Any] = Field(description="指令参数")
    status: TaskStatus = Field(description="任务状态")
    created_at: datetime = Field(description="创建时间（UTC，ISO 8601）")


class TaskList(BaseModel):
    """列表响应统一包一层：total 给总数、items 给当前页，避免"裸数组"日后无法扩展。"""

    total: int = Field(description="过滤后的总条数")
    items: List[Task] = Field(description="当前页任务")


@asynccontextmanager
async def lifespan(_: FastAPI):
    # 启动钩子：塞两条种子数据，服务一起来就能 GET 到东西
    if not _TASKS:
        for device_id, command in (
            ("liquid-handler-01", "transfer_liquid"),
            ("centrifuge-01", "centrifuge_run"),
        ):
            seed = Task(
                id=uuid.uuid4().hex[:12],
                device_id=device_id,
                command=command,
                params={},
                status=TaskStatus.PENDING,
                created_at=datetime.now(timezone.utc),
            )
            _TASKS[seed.id] = seed
    yield
    # 关闭钩子：真实服务在这里关闭连接池、刷缓冲等；示例只需清空内存
    _TASKS.clear()


app = FastAPI(
    title="Lab Task API",
    version="1.0.0",
    description="GET / POST 标准写法示例：查询、分页、创建、校验与错误约定。",
    lifespan=lifespan,
)

# CORS：页面由本服务同源下发时其实用不到；给 "index.html 单独部署 / 直接双击打开"
# 这类跨域场景兜底。生产环境应收紧为具体域名并配合鉴权。
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    """下发同目录的 index.html：页面与接口同源，浏览器直接访问 / 即可联调。"""
    return FileResponse(_API_DIR / "index.html")


# ---------------------------------------------------------------------------
# GET：读操作，幂等、无副作用，参数走 path / query
# ---------------------------------------------------------------------------
@app.get("/healthz", tags=["ops"], summary="存活探针")
def healthz() -> Dict[str, str]:
    """K8s liveness / readiness 探针用；只证明进程活着，不去检查下游依赖。"""
    return {"status": "ok"}


@app.get(
    "/api/v1/tasks",
    response_model=TaskList,
    tags=["tasks"],
    summary="分页查询任务列表",
)
def list_tasks(
    status: Optional[TaskStatus] = Query(default=None, description="按状态过滤，不传导出全部"),
    device_id: Optional[str] = Query(default=None, description="按设备过滤"),
    limit: int = Query(default=20, ge=1, le=100, description="每页条数，范围 [1, 100]"),
    offset: int = Query(default=0, ge=0, description="偏移量，从 0 开始"),
) -> TaskList:
    """query 参数由 FastAPI 自动解析与校验：limit 超出范围直接 422，不用手写判断。"""
    items = sorted(_TASKS.values(), key=lambda t: t.created_at, reverse=True)
    if status is not None:
        items = [t for t in items if t.status == status]
    if device_id is not None:
        items = [t for t in items if t.device_id == device_id]
    return TaskList(total=len(items), items=items[offset : offset + limit])


@app.get(
    "/api/v1/tasks/{task_id}",
    response_model=Task,
    tags=["tasks"],
    summary="查询任务详情",
)
def get_task(task_id: str) -> Task:
    """path 参数定位单个资源；不存在必须返回 404，不要用 200 + 空对象糊弄调用方。"""
    task = _TASKS.get(task_id)
    if task is None:
        # HTTPException 的响应体固定为 {"detail": "..."}，客户端据此读错误信息
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"task {task_id!r} not found")
    return task


# ---------------------------------------------------------------------------
# POST：写操作，请求体走 JSON body，成功返回 201
# ---------------------------------------------------------------------------
@app.post(
    "/api/v1/tasks",
    response_model=Task,
    status_code=status.HTTP_201_CREATED,
    tags=["tasks"],
    summary="创建设备任务",
)
def create_task(payload: TaskCreate, response: Response) -> Task:
    """请求体必须是 JSON（Content-Type: application/json）。

    缺字段 / 类型错 / 越界会被 Pydantic 拦在函数之外，自动返回 422 和逐字段错误列表，
    业务函数拿到的 payload 一定是合法的。
    """
    task = Task(
        id=uuid.uuid4().hex[:12],
        device_id=payload.device_id,
        command=payload.command,
        params=payload.params,
        status=TaskStatus.PENDING,
        created_at=datetime.now(timezone.utc),
    )
    _TASKS[task.id] = task
    # 201 Created 的两个标准约定：
    # 1) Location 头指向新资源的 URL，客户端可以直接 GET 它
    # 2) 响应体返回创建后的完整资源（带服务端生成的 id / status / created_at）
    response.headers["Location"] = f"/api/v1/tasks/{task.id}"
    return task


if __name__ == "__main__":
    # 直接传 app 对象便于单文件运行；需要 --reload / --workers 时用命令行：
    #   uvicorn server:app --host 127.0.0.1 --port 8000 --reload
    uvicorn.run(
        app,
        host=os.environ.get("API_HOST", "127.0.0.1"),
        port=int(os.environ.get("API_PORT", "8000")),
    )
