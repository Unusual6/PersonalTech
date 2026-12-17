# Trace：让 Agent 的每一步可回放、可归因、可回归

> 分层说明：事件 schema、埋点位置与上下文传播属**设计规范**，与 [eval.md](eval.md) §3 配套阅读（本文讲技术实现，eval.md 讲指标口径）；观测平台与评测框架选型为**业界经验建议**。

## 1. 一句话定位

Trace 不是日志，是任务的**黑匣子**：一次任务的全部决策、调用、确认，落在同一条 `trace_id` 下的结构化时间线里，能回放、能聚合、能归因。

没有 Trace，"成功率 95%"只是一个感受；有了 Trace，它才是**可回放、可归因、可回归**的事实。

在本项目里，Trace 是三个系统的共同底座：

| 消费方 | 用 Trace 做什么 |
|---|---|
| 评测体系（[eval.md](eval.md)） | 算口径：无需返工率、四类归因分布 |
| 状态编排（[agent.md](agent.md)） | 审计与恢复：断点恢复时校验外部状态、确认记录可追溯 |
| Badcase 闭环 | 入口：从"一个失败"回放到"具体哪一步、哪个版本出的错" |

## 2. Trace vs 日志 vs Metrics

| 维度 | 日志 Log | 指标 Metrics | Trace |
|---|---|---|---|
| 形态 | 散点文本 | 聚合数值 | 按 `trace_id` 串起来的树状时间线 |
| 关联 | 靠时间戳猜 | 无个体 | span 有父子关系 + 因果顺序 |
| 回答的问题 | 发生了什么 | 整体怎么样 | **这一次任务在哪一步、为什么失败** |
| 在 Agent 场景的短板 | 跨进程 / 异步 / 恢复后拼不回一条链 | 只能看总量不能定位 | — |

Agent 场景对 Trace 的三个特殊要求，普通 APM 默认不覆盖：

1. **跨组件**：LLM 调用、MCP 工具、HTTP（LIMS/ELN）、MQTT 异步设备（AGV、传感器）、人工确认服务，都要挂到同一条 trace；
2. **长时且可暂停**：一次实验任务 20-60 分钟，中间在 `confirm` 节点落盘暂停，进程重启后从快照恢复——恢复后必须**续上原来那条 trace**，不能新开；
3. **异步关联**：MQTT 设备"发出指令"和"状态回传"是两个时间点，回执要靠 correlation id 挂回原调用。

## 3. 数据模型：Trace / Span / Event

三层结构（与 [eval.md](eval.md) §3.1 一致）：

```
trace_id（贯穿一次任务）
 ├─ span: node（每个图节点：intent → plan → validate → confirm → execute → observe）
 │   └─ span: tool_call / tool_result（每次 MCP / HTTP / MQTT 调用）
 │   └─ span: llm_generation（prompt → 模型返回，带 token 数）
 └─ event: confirm_shown / confirm_action（人工确认，瞬时事实）
```

**Span 与 Event 的划分原则**：有耗时、有结果 → span（能算 duration、能嵌套）；瞬时发生的事实 → event。

核心字段（一条事件的最小 schema）：

```json
{
  "trace_id": "T-7f3a...",
  "span_id": "s-04",
  "parent_span_id": "s-01",
  "task_id": "task-1201",
  "org_id": "org-01",
  "type": "tool_result",
  "ts": 1763000000.123,
  "duration_ms": 1200,
  "status": "error",
  "attributes": {
    "tool": "centrifuge",
    "error_type": "device_error",
    "error_code": "NEEDLE_BLOCKED",
    "params_hash": "sha256:9c1e...",
    "idempotency_key": "task-1201-s02",
    "skill_version": "sample_prep@1.3",
    "prompt_version": "plan@v7"
  }
}
```

两个容易忽略的字段：

- **版本字段**（`prompt_version / skill_version / tool_version / model`）：按版本归因的前提。没有它，改了 prompt 之后新旧数据混在一起，指标掉了都不知道是不是自己改的。
- **`parent_span_id`**：节点 → 工具调用的父子关系靠它。失败发生在哪个节点、哪次调用，一查即得。

一次任务在 Trace 里长这样（对应 planning.md 的示例任务）：

```
trace T-7f3a  "把 A1-A3 样本转到新板，然后离心"
├─ [node] intent        0.8s   missing_slots=[rpm, minutes]
├─ [node] clarify       6.2s   2 个问题 → 用户补全
├─ [node] plan          2.1s   step_count=2, workflow=null
├─ [node] select_skill  0.3s   sample_prep@1.3（摘要→全文两段加载）
├─ [node] risk_gate     0.1s   risk=high → confirm
├─ [node] confirm       14.0s  必停点，state 落盘
│   ├─ [event] confirm_shown   risk_level=L2
│   └─ [event] confirm_action  approve, latency_ms=14000
├─ [node] execute
│   ├─ [span] tool_call   liquid_transfer  params_hash=…  ok  1.2s
│   └─ [span] tool_call   centrifuge       params_hash=…  error NEEDLE_BLOCKED
├─ [node] observe       断言失败 → 归因：设备故障 → 不改计划，转人工
└─ [event] task_finished status=failed, steps_done=1, duration=58s

（任务结束 2 小时后）
└─ [event] task_reworked rework_type=manual_fix  ← 第五种口径的关键埋点
```

## 4. 埋点在哪：三个"必经之路"，而不是散落业务代码

埋点最怕"想起来才埋、想起来在哪埋"。原则：**统一埋点位置，让漏埋不可能**。

| 埋点位置 | 埋什么 | 技术手段 |
|---|---|---|
| **图节点包装器**（LangGraph 节点统一包装） | `node_enter / node_exit`、输入输出摘要、状态变更 | 装饰器 / callback handler，每个节点自动产生 span |
| **工具网关**（MCP / HTTP / MQTT 统一出口） | `tool_call / tool_result`、错误码、耗时、幂等键、重试次数 | 在网关 middleware 埋，不在每个工具实现里埋 |
| **确认服务**（confirm 节点 + 弹窗服务） | `confirm_shown / confirm_action`、decision、latency_ms | 弹窗曝光与按钮事件由前端 / 服务端统一上报 |

再加上两类由任务生命周期决定的埋点：`task_created / intent_parsed / plan_ready`（编排层入口）和 `task_finished / task_reworked`（终态 + 返工检测的定时任务）。

**三原则**（同 [eval.md](eval.md) §3.3）：埋行为不埋结论；参数存 hash 不存明文；每条事件可独立解释。

## 5. 上下文传播：trace_id 怎么穿透全链路

这是 Trace 工程上最容易断的地方。本项目一条 trace 的 `trace_id` 要走完六跳：

```
HTTP 入口（W3C traceparent / header）
  → TaskState.trace_id（状态图持久化字段，agent.md §4.2）
    → 工具网关（每次调用生成 child span）
      → MCP（_meta 字段）/ HTTP（header）/ MQTT（消息 envelope 的 correlation_id）
        → 异步回执 / 人工确认（按 correlation_id 或 task_id 找回原 trace）
          → 断点恢复（读 state 快照，续同一条 trace）
```

三个要点：

1. **暂停恢复不裂 trace**：`confirm` 暂停时 `trace_id` 随 TaskState 一起序列化落盘；10 分钟后由另一个进程唤醒恢复，读回同一个 `trace_id` 继续写 span。若恢复时新开 trace，一条任务裂成两条，`task_reworked` 统计直接失效。
2. **异步只能靠 id 关联**：MQTT 设备"指令发出"和"状态回传"是两个时间点，回执消息带 `correlation_id`（= 发起调用的 `span_id` 或 `idempotency_key`），消费端据此挂回原 span。
3. **遵循业界规范**：W3C Trace Context（`traceparent` header）+ OpenTelemetry context propagation 就是干这件事的——自研时照它的字段语义设计，将来换平台零迁移。

## 6. 存储、采样与查询

| 项 | 方案 |
|---|---|
| 明细存储 | ClickHouse 一张事件表（`trace_id`, `type`, `ts`, `attributes` JSON），按天分区；量级：单任务 20-50 个事件 × 月均 3000+ 任务 ≈ 10^5 事件/月，单表足够 |
| 指标聚合 | 关键指标（成功率、归因占比、工具耗时 P95）预聚合到 Prometheus → Grafana |
| 保留策略 | **错误 / 人工介入 / 返工相关 100% 保留；成功任务抽样**（如 10%） |
| 采样原则 | **整条 trace 采或丢**，不能拆半条（缺了父 span 的时间线无法解释）；失败样本永不采样掉 |

查询的两个主要模式：

- **by trace_id 单任务回放**：排障、Badcase 分析的第一步——打开一条 trace 从 intent 看到 task_finished；
- **by 属性切片聚合**：按 `skill_version` / `prompt_version` / `error_type` / 归因分类切片，定位"哪个版本、哪类任务、哪一步"在退化。

## 7. Trace 的下游：归因、评测与回归

Trace 本身不产生价值，被消费才产生价值——三条消费链：

1. **四类归因（规则化，不靠人逐条看）**：错误码规则 → 工具失败 / 设备故障；失败发生在第几步 → 规划错误（早期失败）vs 执行问题（后期失败）；状态机非法迁移 → 状态异常；抽样人工校准规则（[eval.md](eval.md) §4.1）。
2. **线上指标与口径**：`task_finished` 出分子分母、`task_reworked` 算无需返工率——第五种口径的原始事实全部来自 Trace，口径公式变了可以**从原始事件重算**（这就是"埋行为不埋结论"的回报）。
3. **离线评测同构**：跑评测集时也用同一套 trace schema（离线 harness 复用线上埋点），线上线下归因分类可比；每个 Badcase 从 Trace 定位到节点 / 工具 / 版本，修完把 case 补进评测集回归（[eval.md](eval.md) §7）。

## 8. 技术选型：业界方案与本项目取舍

| 层 | 开源 / 业界选项 | 说明 |
|---|---|---|
| 底座规范 | **OpenTelemetry** + GenAI Semantic Conventions | span / context propagation 的标准；埋点一次，后端可换 |
| 观测与评测平台 | **Langfuse**（开源可自托管：trace + dataset + LLM-as-judge + 看板）、Arize Phoenix、Opik、LangSmith（商业） | 解决采集 / 存储 / 回放 / 数据集；国内私有化场景优先自托管（Langfuse / Phoenix） |
| 评测回归框架 | **DeepEval**（pytest 风格，接 CI 门禁）、Ragas（RAG 指标）、promptfoo、Inspect AI | 每次改 prompt / Skill / 模型先跑评测集，掉了就拦 |
| 人工标注 | Argilla / Label Studio | 抽样校准归因规则 |

**选型边界**：平台能替你做采集、存储、回放、数据集；**不能替你定义业务口径**——`task_reworked`、四类归因、无需返工率这些字段和规则必须自研（自定义事件 + metadata 挂在 span 上）。

**最小可行版本**（不依赖任何平台也能起步）：一张事件表 + `trace_id` 六跳透传 + 三个必经之路埋点，几十行代码；跑顺了再考虑上平台。

## 9. 常见坑

| 坑 | 后果 | 对策 |
|---|---|---|
| 断点恢复 / 异步回调新开 trace | 一条任务裂两条，返工统计失真 | `trace_id` 随 TaskState 落盘；异步靠 `correlation_id` 回挂 |
| 埋结论不埋行为（埋 `success=true`） | 口径一改公式全废，只能重埋 | 只埋原始事件，指标从事件重算 |
| 明文参数入库 | 样本信息泄漏 | `params_hash` + 幂等键，明文不进埋点 |
| 采样把失败采没 | 最该看的样本看不到 | 错误 100% 保留，整条 trace 采或丢 |
| 缺版本字段 | 改了 prompt 新旧指标混一起 | 所有 span 带 `prompt / skill / tool / model` 版本 |
| 埋点散落在业务代码 | 漏埋、口径不一 | 只在节点包装器 / 工具网关 / 确认服务三个必经之路埋 |

## 10. 面试怎么讲（三句话版本）

1. **定位**：Trace 是任务的黑匣子，也是评测体系的事实底座——`trace_id` 贯穿任务 → 节点 → 工具调用 → 人工确认，没有它"成功率 95%"根本无法验证和定位。
2. **关键设计**：三层结构（task / node / tool+confirm），`trace_id` 要穿透两件难事——`confirm` 落盘暂停后恢复要续同一条 trace，MQTT 异步设备回执要靠 correlation_id 挂回原调用；埋点只在节点包装器、工具网关、确认服务三个必经之路，原则是埋行为不埋结论、参数存 hash。
3. **最关键的一个埋点**：`task_reworked`——任务结束后 N 小时内检测是否被返工，没有它最严的"无需返工率"口径算不出来；有了它和四类归因，每个失败都能落到具体节点、工具和版本。

**可能被追问**

- *Q：Trace 和普通日志什么区别？*
  A：日志是散点，Trace 是按 `trace_id` 串起来、有父子关系的时间线；能按 span 聚合耗时、能回放单任务、能按版本切片。Agent 的 trace 还要覆盖 LLM 调用、工具、人工确认三类行为。
- *Q：埋点怎么保证不漏？*
  A：不靠自觉，靠结构性保证——只在三个必经之路埋（LangGraph 节点包装器、工具网关 middleware、确认服务），新增节点 / 工具自动带埋点。
- *Q：20-60 分钟的任务，进程重启 trace 怎么办？*
  A：`trace_id` 是 TaskState 的持久化字段，暂停 / 恢复都带着它；恢复读快照续原 trace，异步回执按 correlation_id 回挂。
- *Q：用什么工具搭？*
  A：标准是 OpenTelemetry + W3C Trace Context，平台可用 Langfuse 自托管做回放与看板，评测回归用 DeepEval 接 CI；但业务口径（`task_reworked`、四类归因）是自研事件 schema，平台替代不了。
- *Q：数据量撑得住吗？怎么采样？*
  A：单任务 20-50 事件、月均 3000+ 任务约 10^5 事件/月，ClickHouse 单表足够；错误 / 介入 100% 保留，成功抽样但整条 trace 采或丢。
