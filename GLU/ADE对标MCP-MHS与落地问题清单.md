# ADE 对标 MCP/MHS 与代码落地问题清单

> 用途：记录「ADE 是否符合 MCP / MHS」的评审结论，以及 ADE 设计承诺与 `laga_agent` 代码现实之间的差距，作为下一版设计（v1.4）与技术改造的输入。
>
> 版本：v0.1　日期：2026-12-07　状态：待评审
>
> 关联文档：[新设备接入平台设计方案1.3.md](./新设备接入平台设计方案1.3.md)
>
> 关联代码：`/home/pfjial/AI4S/laga_agent/src/DeepMain`（调用入口）、`/home/pfjial/AI4S/laga_agent/src/O_devices`（设备侧）

---

## 1. 结论摘要

1. **ADE 不符合 MCP**：ADE 的「契约」是 MQTT 物模型 + 自定义握手/指令/心跳，不具备 MCP 的 `initialize`/`tools/list`/`tools/call`、JSON-RPC 2.0、`inputSchema`、`tools` 注解等任何要素。
2. **ADE 不符合 MHS**：MHS 的核心是「driver 自描述设备能力 + 状态 + 设备级限值，且限值在模型之外被确定性强制执行」。ADE 只对齐了「规划层与执行层分离」这一句，缺少 state model、limits、interlocks 三件套。
3. **但思想是同构的**：MCP 管「怎么被发现和调用」，MHS 管「设备能做什么、当前什么状态、什么不许做」，ADE 管「型号怎么配置、连接怎么建、谁拥有谁能用」。三者是互补关系，不是替代关系。
4. **代码现状：执行层对、调用层缺**。设备以「子智能体 / LangGraph 工作流」接入（`procedure` 层），方向与 MHS 的 deterministic procedure 一致；但缺少 MHS driver 的 `operations` 层——原子能力对上层不可见，参数靠自然语言传递。
5. **共记录 10 个落地问题**：4 个 P0（重复下发、参数无约束、无幂等键、跨会话并发串台）、5 个 P1、1 个 P2，需优先处理；另有 6 处设计文档表述需修订，并建议新增 1 节「MCP / MHS 对齐说明」（见第 8 节）。

---

## 2. 三个标准各标准化什么

| 维度 | MCP | MHS | ADE（本文档） |
|---|---|---|---|
| 标准化对象 | Agent ↔ 工具/数据源的**调用契约** | Agent ↔ 物理设备的**驱动与安全契约** | 平台 ↔ 设备实例的**接入/适配契约** |
| 规范状态 | 开放规范，多语言 SDK | 研究预览，仅合作方接入，计划开源 | 无公开规范文本，以平台实现为基准 |
| 角色模型 | Host / Client / Server | Model / Driver / Equipment | 平台侧（laga+iot）/ 边缘组件 / 实物设备 |
| 能力发现 | `tools/list` + `inputSchema` 自描述 | driver 自描述能力、状态、限值，生成 reference file | 型号模板（人工维护） |
| 调用语义 | JSON-RPC `tools/call` + annotations + 进度/取消 | 经 MCP / CLI / 代码调用；重复流程固化为确定性脚本 | 自定义：`commandId` + 超时 + 回执 |
| 安全边界 | 工具注解 + Host 侧确认 | **设备级限值、状态校验、急停、多机协同，拦截在模型之外** | 高危指令清单 + schema 范围 |
| 多租户/共享 | 无 | 无 | 有（owner / 共享 / trust_level / 凭据轮换） |

**一句话**：MCP 没有物理设备概念，MHS 没有多租户和上云概念，ADE 两者都没有——既没有北向调用契约，也没有设备级安全语义。

---

## 3. 现状映射：设计文档 ↔ 代码实体

ADE 文档描述的其实就是 `laga_agent` 的当前实现，对应关系完整：

| ADE 文档概念 | 代码实体 | 备注 |
|---|---|---|
| 一台设备 = 一个 ADE Server | 一个 `SubagentSpec` + 一个 `O_devices` 图 + 一组 MQTT 身份 | 概念成立 |
| ADE 模板库（型号级元数据） | `src/DeepMain/subagents/adapters/*.py` 的模块级 `SPEC` | **模板在代码里，不在库里** |
| `schema`（连接配置） | `o_device_registry` 行（product_key / dev_code / server_ip / port / service_name） | 连接字段是**实例**数据 |
| `provision_profile` | 拆散在 `gatewaySDKV2`（鉴权）、`base_device`（online）、各图节点（指令） | 无单一事实来源 |
| laga 工作流（每实例一条） | `O_devices/<厂商>/<型号>.py` 的 `StateGraph` | 实为**型号级图 + 实例参数** |
| iot 网关（每实例一个） | `gatewaySDKV2`（进程级 MQTT 单例） | **与「每实例一个」不符** |
| 边缘组件（驱动/exe） | 不在本仓库 | — |
| 注册表 / 动态注册 | `SUBAGENT_SPECS` 在 import 期冻结 | **不是动态注册** |

设备子智能体当前清单（`domain="O"`，O = Operate·实验与管控）：corning_reactor、dls、flowcytometer、hitachi、plate_reader、washer、zuofei 共 7 个，其中 `enabled=True` 的为 corning_reactor、hitachi、plate_reader。

---

## 4. 与 MCP 的差距矩阵

| MCP 要素 | 代码现状 | 差距后果 |
|---|---|---|
| `tools/list` + `inputSchema` | `SubagentSpec.description` 自由文本 | 主智能体只能从文字里「猜」参数域，无枚举、无范围 |
| `tools/call(name, arguments)` | `task(subagent_type, description)` | 结构化参数退化为自然语言句子 |
| 入参 schema 校验 | 子图 `Agent_node` 再调一次 LLM 解析出 `ware_length` | **两次概率解析串联**：用户 NL → 主 LLM → 任务描述 → 子 LLM → JSON |
| `annotations`（readOnly / destructive / idempotent） | `risk_class="H"` 整机粒度 | 只读查询也按高风险串行，粒度太粗 |
| 幂等键 | `"id": "dev_" + time.time()` | 无法去重、无法判定「是否已执行」 |
| `resources`（设备状态） | 只有 `getOnline` 布尔 + 物模型 property 查询 | 状态不可发现、不可订阅 |
| 进度通知 / 取消 | `forward_subgraph_stream` + run 级取消监护 | **优于裸 MCP**，是现有亮点 |
| elicitation（人机输入） | `interrupt()` → 冒泡父级 → 同 thread resume | **优于裸 MCP**，是现有亮点 |
| 动态加载 | `SUBAGENT_SPECS` 在 import 期求值 | 新增型号需改代码 + 重启 |
| 跨进程 / 跨 Host 复用 | 进程内 `import graph` | 其他 Agent 无法复用设备能力 |

**一个值得注意的反差**：平台同时存在两套扩展机制。MCP 侧（`src/DeepMain/mcps/`）是配置驱动、运行期加载、schema 化；subagent 侧是代码驱动、导入期冻结、自然语言化。设备选择了后者。

---

## 5. 与 MHS 的差距矩阵

MHS 的 driver 同时暴露两类东西：**operations**（有边界的原子操作，如读温度、设温度）与 **procedures**（多步流程，可固化为确定性脚本）。当前实现只暴露了 procedures，operations 被封在 procedures 内部。

| MHS 要素 | 代码现状 | 差距后果 |
|---|---|---|
| 能力描述（capability） | `description` 自然语言 | 模型可读、机器不可读；无法生成表单/校验 |
| 状态模型（state model） | 仅 `online` 布尔 | 「板是否在位、reader 是否忙、上一轮是否在跑」均无表达 |
| 设备级限值（limits） | 无 | 参数可越界进入设备 |
| 联锁（interlocks） | 无 | 不满足前置条件也能下发 |
| 参考文件（物理特性） | 无 | 缺耗材、量程、精度等安全上下文 |
| 确定性脚本（procedure） | LangGraph 图 | **方向正确**，但资产在代码里，无版本/灰度/回放 |
| 人审（approval） | `interrupt()` | **已有且规范** |
| 限值强制执行点 | 无 | 未定义在边缘、网关还是编排层拦截 |

**结论**：现有实现已经具备 MHS 的「procedure + 人审」两块，缺的是「capability + state + limits」这一整层。补齐后即可声称「实现了 MHS 所描述的驱动与访问模型」，但在 MHS 开源规范文本落地前，**仍不可声称「符合 MHS」**。

---

## 6. 问题清单

### 6.1 汇总

| ID | 级别 | 问题 | 影响面 |
|---|---|---|---|
| ADE-P0-01 | P0 | 超时后报错但不查设备状态，上层重试导致重复下发 | 耗材/样本浪费、实验数据污染 |
| ADE-P0-02 | P0 | 设备参数无 schema、无范围校验，直传设备 | 非法参数进入物理设备 |
| ADE-P0-03 | P0 | 无幂等键，重试/重跑无法判定「是否已执行」 | 与 P0-01 叠加放大 |
| ADE-P0-04 | P0 | 实例级互斥缺失，跨会话并发会互相覆盖回调上下文 | 先发起的会话必然超时失败 |
| ADE-P1-01 | P1 | 型号 = 代码，与文档「新增模板即可开放」冲突 | 自助接入承诺不成立 |
| ADE-P1-02 | P1 | iot 网关是进程级单例 + 设备切换，与「每实例一个」冲突 | 横向扩展受限、并发互相干扰 |
| ADE-P1-03 | P1 | 无状态模型/联锁；420s 阻塞轮询等待 | 无法前置拦截，长任务占用线程 |
| ADE-P1-04 | P1 | 凭据与设备身份硬编码在源码 | 安全与轮换风险 |
| ADE-P1-05 | P1 | 只读查询也需走完整流程；调用面为自然语言 | 路由成本高、易误选 |
| ADE-P2-01 | P2 | 「符合 ADE 标准」措辞无规范文本支撑 | 对外表述风险 |

---

### 6.2 详述

#### ADE-P0-01　超时后报错但不查设备状态

- **现象**：`run_program_node` 下发服务后进入最长 420s 的轮询等待，超时即写 `error_message` 并结束本轮。
- **证据**：`src/O_devices/Bioteck/plate_reader_unstream.py:261`（`timeout = 420`）、`:288-301`（超时分支）、`:236`（`sendService` 下发）。
- **影响**：超时只代表「平台没收到结果」，不代表「设备没执行」。上层（主智能体或用户）重试会再下发一次，造成同一实验跑两遍，消耗耗材与样本——正是「没收到结果 ≠ 没执行」这一条被违反。
- **建议**：超时分支改为「查询该 `examId` 在设备侧是否仍在运行」，在跑则转「等待中/后台继续」，不再允许原描述重试；同时把「已下发未收敛」作为一种显式状态，而不是 error。

#### ADE-P0-02　设备参数无 schema、无范围校验

- **现象**：波长从子图 LLM 解析后直接 `int()` 转换并拼进下发参数，无上下限、无类型校验。
- **证据**：`plate_reader_unstream.py:215`（`int(state.ware_length or "0")`）、`:217`（`param={"examId":..., "warelength":ware_length}`）。
- **影响**：模型给出越界值（如 99999）会原样进入设备；转换失败则落入通用异常分支，用户看到「执行失败」，无法区分是参数错还是设备错。
- **建议**：在设备能力声明中定义 `wavelength_nm: int, 200..1000`，校验点放在 device 层（`run_program` 之前），越界直接拒绝并返回可读原因；LLM 只负责提议，不负责把关。

#### ADE-P0-03　无幂等键

- **现象**：MQTT 报文 id 使用时间戳；实验标识 `examId = thread_id + 毫秒时间戳`，每次 run 都新生成。
- **证据**：`src/O_devices/base_device.py:136`（`"id": "dev_" + str(time.time())`）、`plate_reader_unstream.py:76`（`state.thread_id = ... + str(int(time.time() * 1000))`）。
- **影响**：同一意图重试会产生完全不同的标识，平台侧无法判断「这条指令是否已执行过」，也无法做去重与补偿。
- **建议**：引入稳定幂等键 `hash(instance_id + 归一化参数 + 时间窗)`，落库登记；命中即返回上次 `examId` 与结果链接，不重新下发。

#### ADE-P0-04　实例级互斥缺失，跨会话并发互相覆盖回调上下文

- **现象**：调度锁按 `thread_id` 分桶，只在**会话内**串行；两个会话可以同时对同一台设备下发指令。回调结果依赖进程级单例 `elisa_state.current_exam_id` 做归属判定，后发起的会话会覆盖该字段。
- **证据**：`src/DeepMain/middleware/tool_scheduling.py:1-30`（「按 thread_id 分桶」「跨会话不共享 thread 桶」）、`plate_reader_unstream.py:227`（`elisa_state.current_exam_id = thread_id`）、`src/O_devices/Bioteck/app.py:143-148`（examId 不匹配即丢弃回调）。
- **影响**：会话 A 下发后，会话 B 也下发并覆盖 `current_exam_id`，A 的回调被判为「非当前实验」直接丢弃 → A 必然等满 420s 超时失败，且设备上实际已经跑过两次。
- **建议**：把锁从「会话级」提升为「设备实例级」（`instance_id` 维度，跨进程用 Redis 锁），并在同一设备上强制串行；回调归属改为 `examId` 到会话的映射表，而不是单值全局变量。**这条直接对应设计文档 1.3 的「同一实例同一时刻仅一个任务占用（含 owner），全员共用一把锁」——文档写了，代码没做。**

#### ADE-P1-01　型号 = 代码，与「新增模板即可开放」冲突

- **现象**：新型号接入 = 新增 `O_devices/<厂商>/` 目录 + 新增一张 LangGraph + 新增一个 adapter 模块（含 `SPEC`）+ 修改 `enabled` 常量 + 发布重启。
- **证据**：`src/DeepMain/subagents/registry.py:279-319`（扫描 `adapters/` 目录聚合 `SPEC`）、`:385`（`SUBAGENT_SPECS = _collect_specs()` 在 import 期求值）。
- **影响**：设计文档 §2.2 承诺「人工适配完成新型号 → 新增模板 → 即对用户开放自助接入（存量用户立即可选）」；按代码现状，这一步是**发版**，不是配置，自助接入的产品承诺不成立。
- **建议**：把「型号」从代码常量迁移到 ADE 模板表（`schema` + `provision_profile` + `capability`），adapter 只保留一个通用适配器，按模板实例化；短期可先做到「图仍为代码，但型号元数据与启用状态进库」。

#### ADE-P1-02　iot 网关是进程级单例 + 设备切换

- **现象**：单个进程内一条 MQTT 长连接，通过 `ensure_device` 在会话之间切换订阅目标，切换前不做加锁。
- **证据**：`src/O_devices/gatewaySDKV2.py:1-40`（单连接动态管理多设备订阅）、`src/O_devices/Bioteck/app.py:113-133`（`ensure_device` 身份变化即重新 `init`）。
- **影响**：与设计文档 §2.5「每实例一个网关、动态注册」不符；同一进程内并发会话会在 SDK 层互相切换订阅，是 P0-04 的放大器；横向扩容只能靠「每设备固定路由到固定实例」。
- **建议**：明确 iot 的部署形态——要么承认「共享网关 + 实例级路由」，要么实现「每实例独立订阅与凭据」；无论哪种，都应在设计中写清，并给 `ensure_device` 加锁 + 连接心跳可观测。

#### ADE-P1-03　无状态模型与联锁；420s 阻塞等待

- **现象**：可用性判断只有「用户是否开通 → broker 是否连通 → 设备是否在线」三层，之后直接下发；等待用同步循环。
- **证据**：`plate_reader_unstream.py:327-362`（连接节点三类判断）、`:266-287`（轮询等待）。
- **影响**：设备忙、板未放、上一轮未结束等状态无法前置拦截；同步等待最长占用一个工作线程 7 分钟，取消也难以即时中断循环。
- **建议**：补 `state_model`（状态枚举 + 合法转移 + 各状态允许的指令）与 `interlocks`（板在位、急停、空闲）；等待改为事件驱动（回调 → 唤醒），循环仅作兜底。

#### ADE-P1-04　凭据与设备身份硬编码在源码

- **现象**：MQTT 应用凭据与设备身份以字面量写在源码中。
- **证据**：`gatewaySDKV2.py:23-24`（`LAGA_APP_KEY` / `LAGA_SECRET` 明文常量）、`src/O_devices/device_registry.py:50-69`（种子数据含 productKey / devCode）。
- **影响**：凭据无法轮换、随仓库扩散；与平台声称的「独立鉴权、凭据轮换」不一致。
- **建议**：凭据全部走配置中心/密钥管理；`device_registry` 只保留身份引用（secret_id），不保留明文；种子数据改为运维脚本写入。

#### ADE-P1-05　只读查询也需走完整流程；调用面为自然语言

- **现象**：设备只有「子智能体」一个入口，主智能体想知道「设备在不在线」「上次结果是什么」也必须委托整条工作流。
- **证据**：`src/DeepMain/tools/agent_route.py:63-101`（按名称路由）、`plate_reader.py:150-155`（能力以自然语言描述）。
- **影响**：路由成本高、易误选；只读操作被当作高风险动作串行处理；两次 LLM 解析串联，参数正确率下降。
- **建议**：见第 7 节的「两级暴露」：operation 层给结构化工具（schema + annotations），procedure 层保留现有子智能体。

#### ADE-P2-01　「符合 ADE 标准」措辞无规范文本支撑

- **现象**：设计文档 §1.1 写「已对接型号 = 符合 ADE 标准」，而 §0.4-2 又承认「当前没有公开的 ADE 规范文本」。
- **影响**：对外表述与自身定义冲突；在 MHS 尚未开源的情况下类比「对标 MHS」也容易被误读为「符合 MHS」。
- **建议**：统一改为「符合 ADE 接入契约 v1」；「对标 MHS」限定为「沿用其在规划/执行分离上的思路」。

---

## 7. 改造建议：两级暴露

保留设备子智能体作为 **procedure 层**，在其之上补一层 **operation 层**：

```
主智能体
 ├─ operation 层（结构化，schema 化）→ 直接落到 MQTT 服务
 │    device.status(instance_id)                              readonly
 │    device.run_plate_reader(instrument_id, wavelength_nm)     destructive
 │    device.last_result(instance_id)                          readonly
 └─ procedure 层（现有子智能体）→ 完整流程：确认参数、执行、等回调、出图
```

三个最小动作：

1. **给 `SubagentSpec` 增加 `capabilities`**：每项含 `name` / `params`（JSON Schema）/ `limits` / `readonly` / `idempotent`，由注册表派生为结构化工具；图中 `Agent_node` 的 LLM 意图解析**降级为兜底**（参数缺失时才启用）。
2. **限值校验落在 device 层**：新增设备能力表（或并入模板），下发前做范围与联锁校验；配合幂等键，重复指令返回首次结果。
3. **超时改为「查状态」而非「报错」**：沿用已有 `examId` 匹配机制（`app.py:143-148`），确认设备侧状态后再决定是继续等待、补偿还是失败。

---

## 8. 设计方案 1.3 需同步修订的表述

| 章节 | 现有表述 | 建议 |
|---|---|---|
| §0.1 术语表 | ADE 是「自有设备接入/适配标准」 | 补一句：ADE 是**南向接入契约**，不是 MCP/MHS 的实现或子集；MCP 是北向调用面，MHS 是驱动与安全边界规范 |
| §1.1 需求范围 | 「已对接型号 = 符合 ADE 标准」 | 改为「符合 ADE 接入契约 v1」 |
| §1.3 归属与共享 | 「同一实例同一时刻仅一个任务占用，全员共用一把锁」 | 与代码对齐前，标注为**待实现**；P0-04 即此项 |
| §2.2 模板库 | 「新增模板 → 即对用户开放」 | 当前为发版制，需标注现状与目标态差异（P1-01） |
| §2.5 iot | 「每实例一个，动态注册」 | 与代码（进程级单例）不符，需明确部署形态（P1-02） |
| §2.6 laga | 「每实例一条工作流」 | 实际为型号级图 + 实例参数，表述需修正 |
| 新增 §2.8 | — | 增加「MCP / MHS 对齐说明」：北向 MCP 映射表、MHS driver 概念映射、以及明确豁免项（多租户/共享/可信度不在 MHS 范围） |

---

## 9. 待确认

1. iot 的部署形态最终选哪个：共享网关 + 实例路由，还是每实例独立网关？（影响 P1-02 与横向扩展方案）
2. 型号元数据是否允许「先库里、后代码化」的两段式演进？（影响 P1-01 的改造排期）
3. operation 层是否采用 MCP 协议承载？短期用 `StructuredTool` 即可满足调用需求，MCP 的额外收益只在跨进程复用与配置化加载。
4. 幂等键的时间窗与重试策略需与产品侧确认（同一实验多久内视为重复）。
