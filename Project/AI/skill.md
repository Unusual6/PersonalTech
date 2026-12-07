# Skill：设备与算法能力如何被动态加载

> Skill 的核心价值，就是把一套经常重复使用、相对稳定、具有明确规则和执行步骤的专业能力封装起来，让 Agent 在合适的场景下复用，而不是每次都从零开始理解和执行。

需要 Skill 场景的特点：
1. 高频重复	经常执行相似任务	
2. 流程相对稳定	有明确的步骤、规范和判断标准	 
3. 专业知识密集	需要遵循特定领域知识、规范或经验	 
4. 需要多个工具协作	有固定的工具调用方式和执行顺序

SKILL.md 主要沉淀任务规范和执行方法。
references 保存模板、知识和参考文档。
scripts 可以提供确定性的程序化操作。
外部工具仍然可以通过 Tool 或 MCP 调用。

## 1. 一句话定位

**MCP 解决"怎么连"，Skill 解决"会不会做"。**

MCP 把一个设备接口变成可调用的原子工具；Skill 把"完成一类任务所需的判断、步骤、校验、回滚"打包成一个能力单元，内部可以调用一个或多个 MCP 工具。Agent 不需要知道离心机怎么发指令，只需要知道"有个叫 `sample_prep` 的能力能处理这批样本"。

这个分层带来一个直接好处：**设备换了，Skill 的实现跟着换，Agent 的规划和 prompt 不用动**。

## 2. 三者关系

```
┌─────────────────────────────────────────────┐
│  Skill（任务级能力）                         │
│  ├─ SKILL.md      知识与适用条件（也是 RAG 源）│
│  ├─ schema.json   输入/输出契约              │
│  ├─ handler.py    编排逻辑（可含多个工具调用）│
│  └─ assets/       协议文档、模板、参考数据    │
└──────────────────┬──────────────────────────┘
                   │ 调用
      ┌────────────┴────────────┐
      ▼                         ▼
┌──────────────┐        ┌──────────────┐
│ MCP Tool     │        │ Python 函数  │
│ (原子设备能力)│        │ (平台内计算)  │
└──────────────┘        └──────────────┘
```

| 维度 | MCP Tool | Skill |
|---|---|---|
| 粒度 | 单次物理/系统动作（移液、离心） | 一类任务的完整解法（样本前处理） |
| 是否含判断 | 不含，纯执行 | 含，有条件判断与分支 |
| 上下文成本 | schema 必须精确，且不能全量注入 | 摘要可批量注入，正文按需加载 |
| 面向对象 | 研发 / 设备厂商 | 产品 / 算法，也用自然语言描述 |
| 失败处理 | 返回错误码 | 决定重试、降级还是中止 |

## 3. Skill 包结构

```
skills/
└── sample_prep/                    # 一个 Skill 一个目录
    ├── SKILL.md                    # 唯一事实源：适用条件 + 流程 + 约束
    ├── schema.json                 # 输入/输出契约
    ├── handler.py                  # 执行逻辑
    └── assets/
        ├── protocols.md            # 该流程涉及的设备协议摘录
        └── checklist.md            # 人工核对清单
```

### 3.1 SKILL.md：一份文档，三处消费

这是本项目里最省事也最容易被忽略的设计——**同一份 SKILL.md 被三个地方读**：

| 消费方 | 读什么 | 用途 |
|---|---|---|
| Agent 加载器 | frontmatter（名称、标签、适用条件） | 能力发现与匹配，控制上下文成本 |
| RAG 索引 | 正文（切分后入向量库） | 参数填写、约束查询的事实来源 |
| 研发 / 客户 | 全文 | 唯一事实源，改一处三处同步 |

对应到代码，`rag_demo.py` 直接遍历 `.qoder/skills/` 下所有 `.md` 建索引：

```python
skills_dir = os.path.join(PROJECT_ROOT, ".qoder", "skills")
docs = load_documents(skills_dir)      # SKILL.md、protocols.md 都会被索引
```

也就是说：**维护好 SKILL.md，Agent 的"知道"和"会做"就同时成立**。这是把知识管理和能力注册合并成一件事的关键。

```markdown
---
name: sample_prep
title: 样本前处理（移液 + 离心）
tags: [liquid_handling, centrifuge, sample_prep]
applies_when:
  - 任务涉及孔板间的液体转移
  - 需要按 SOP 顺序完成多步样本处理
not_applies_when:
  - 涉及活细胞（需无菌环境，走 cell_culture）
risk_level: high
requires_confirm: true
version: 1.3.0
owner: lab-automation
---

# 样本前处理

## 执行顺序
1. 校验源板 / 目标板条码，确认板型一致
2. 液体转移：按 wells 列表逐孔执行，体积上限 1000 µL，超过 200 µL 分次
3. 离心前检查配平（两侧孔位质量差 < 0.1 g）
4. 离心参数必须显式指定，不允许沿用上次参数
5. 记录每步实际参数到 trace

## 强制约束
- 未提供 volume_ul → 必须追问，禁止推断
- tip_reuse > 1 时必须提示耗材风险
- 离心未配平 → 直接中止，不允许"先跑起来再说"

## 常见失败
- 液面检测失败：多为吸头未装到位，重试前需人工确认
- 板位冲突：目标板已有样本，需用户决策覆盖或换板
```

`not_applies_when` 比 `applies_when` 更重要：**负例是防止误加载的唯一手段**。只写"什么时候用"，模型就会在不该用的场景硬套。

### 3.2 schema.json：契约

```json
{
  "input": {
    "type": "object",
    "properties": {
      "source_plate": { "type": "string" },
      "target_plate": { "type": "string" },
      "wells":        { "type": "array", "items": { "type": "string" } },
      "volume_ul":    { "type": "number", "minimum": 1, "maximum": 1000 },
      "centrifuge": {
        "type": "object",
        "properties": {
          "rpm":      { "type": "number", "minimum": 100, "maximum": 20000 },
          "minutes":  { "type": "number", "minimum": 1 },
          "temp_c":   { "type": "number" }
        },
        "required": ["rpm", "minutes"]
      }
    },
    "required": ["source_plate", "target_plate", "wells", "volume_ul"]
  },
  "output": {
    "type": "object",
    "properties": {
      "status":    { "enum": ["success", "partial", "failed"] },
      "artifacts": { "type": "array" },
      "metrics":   { "type": "object" }
    }
  }
}
```

### 3.3 handler.py：执行逻辑（骨架）

```python
class SamplePrepSkill:
    """样本前处理 Skill。

    约定：
    - 所有对外部设备的调用都走 MCP client，不直连设备
    - 每一步写 trace，便于失败归因
    - 非幂等动作失败后不自动重试，转人工
    """

    name = "sample_prep"
    version = "1.3.0"

    def __init__(self, mcp_client, trace, confirm):
        self.mcp = mcp_client      # 工具调用入口
        self.trace = trace         # 埋点 / 链路追踪
        self.confirm = confirm     # 人工确认闸门

    def run(self, params: dict) -> dict:
        steps = []

        # 1. 前置校验：schema 之外的业务规则
        self._assert_plate_compatible(params["source_plate"], params["target_plate"])
        self._assert_volume(params["volume_ul"], params["wells"])

        # 2. 高风险动作必须人工确认（PRD 3.3）
        if not self.confirm.ask(
            action="液体转移",
            detail=f"{len(params['wells'])} 孔 × {params['volume_ul']} µL",
            irreversible=True,
        ):
            return {"status": "aborted", "reason": "user_rejected"}

        # 3. 分次移液（业务策略：单次上限 200 µL）
        for chunk in self._split_volume(params["volume_ul"]):
            res = self.mcp.call(
                "liquid_handler.transfer",
                {
                    "source_plate": params["source_plate"],
                    "target_plate": params["target_plate"],
                    "wells": params["wells"],
                    "volume_ul": chunk,
                },
                idempotency_key=f"transfer:{params['target_plate']}:{chunk}",
            )
            steps.append(res)
            self.trace.emit("tool_call", tool="transfer", volume=chunk, ok=res.ok)
            if not res.ok:
                # 非幂等动作：不重试，交人工
                return self._fail("transfer_failed", steps, res)

        # 4. 离心（前置检查配平）
        if params.get("centrifuge"):
            if not self._balanced(params["wells"]):
                return self._fail("not_balanced", steps, None)
            res = self.mcp.call("centrifuge.run", params["centrifuge"])
            steps.append(res)
            if not res.ok:
                return self._fail("centrifuge_failed", steps, res)

        # 5. 结果归一化 + 业务断言
        return {
            "status": "success",
            "artifacts": [s.output for s in steps if s.output],
            "metrics": {"wells": len(params["wells"]), "steps": len(steps)},
        }

    def _fail(self, reason, steps, res):
        self.trace.emit("task_failed", reason=reason, error=getattr(res, "error", None))
        return {"status": "failed", "reason": reason, "completed_steps": len(steps)}
```

两个细节值得注意：

1. `idempotency_key` 由 Skill 生成而不是调用方随手拼，因为只有 Skill 知道这次动作的业务唯一性是什么（同一目标板 + 同一体积）
2. `_fail` 返回已完成的步骤数——失败不是二元的，**"做到第几步"决定了恢复策略**

## 4. 动态加载：为什么必须动态

项目里 20+ 台设备、50 种标准化工作流。假设每个 Skill 的完整描述平均 400 token，全量注入就是 2 万 token 以上，后果是三重崩溃：成本、首响延迟、模型选择准确率。

所以采用**两段式加载**：

```
第一段：能力发现（轻）
  ┌──────────────────────────────────────────┐
  │ 注入全部 Skill 的摘要：name + title + tags │
  │ 20 个 × ~20 token ≈ 400 token             │
  └──────────────────────────────────────────┘
                    ↓ 命中 2-3 个
第二段：按需加载（重）
  ┌──────────────────────────────────────────┐
  │ 只注入命中 Skill 的完整 SKILL.md + schema │
  │ 必要时经 RAG 取设备协议细节               │
  └──────────────────────────────────────────┘
```

### 4.1 完整加载流程

| 阶段 | 动作 | 失败处理 |
|---|---|---|
| **注册** | 扫描 `skills/` 目录 → 解析 frontmatter → 校验 schema → 写入 Skill 注册表 | 解析失败不进注册表，记告警，不影响其他 Skill |
| **准入** | 检查版本、权限、灰度标记、是否已校准 | 未校准 → 标记为不可用，Agent 无法加载 |
| **匹配** | 用户任务意图 + tags + `applies_when` → 粗筛候选 | 无候选 → 降级为通用工具调用或转人工 |
| **负例过滤** | 命中 `not_applies_when` 直接排除 | 冲突时以负例为准（安全优先） |
| **注入** | 把选中 Skill 的全文与 schema 注入当前节点上下文 | token 超限 → 只注入 schema + 摘要，正文走 RAG 按需检索 |
| **执行** | 参数校验 → 人工确认 → handler.run() | 见 §6 |
| **卸载** | 执行结束从上下文移除，只保留结果摘要 | 不卸载会污染后续节点 |

**"卸载"这一步最容易被漏掉**：多步任务里，如果上一步加载的 Skill 描述一直留在上下文中，模型会倾向于继续用那个能力干活，哪怕当前步骤该换一个。这是长链路任务里"用错工具"的常见根因。

### 4.2 一次完整执行（时序）

```
用户：把这批样本做前处理，然后离心 10 分钟
  │
  ├─ ① 意图理解 → 任务类型 = sample_prep + centrifuge
  ├─ ② 能力发现 → 从 20 个摘要中匹配到 sample_prep（tags 命中）
  ├─ ③ 负例检查 → 不含活细胞关键词，通过
  ├─ ④ 加载 → 注入 SKILL.md 全文 + schema
  ├─ ⑤ RAG 补充 → 检索到「离心参数必须显式指定，不允许沿用」的约束
  ├─ ⑥ 参数生成 → 发现缺 rpm → 追问用户
  ├─ ⑦ 用户补充 12000 rpm
  ├─ ⑧ 参数校验 → schema 通过；业务校验：体积 500 µL 超单次上限 → 拆成 3 次
  ├─ ⑨ 风险分级 → 涉及真实设备动作 → 强制人工确认
  ├─ ⑩ 确认通过 → handler.run() 执行
  ├─ ⑪ 每步写 trace → 工具调用埋点
  ├─ ⑫ 结果归一化 → 返回 artifacts + metrics
  └─ ⑬ 卸载 Skill 描述，只保留结果摘要进入下一节点
```

注意 ⑤ 和 ⑧ 是两个不同来源的约束：**Skill 提供流程与业务策略，RAG 提供设备侧的具体数字**。混在一起会让 Skill 变成设备文档的副本，设备更新时两边不同步。

## 5. 三类 Skill

| 类型 | 例子 | 核心内容 | 是否含物理动作 |
|---|---|---|---|
| **设备类** | sample_prep、plate_reading、cell_culture | 设备编排、前置检查、参数约束 | 是，必须确认 |
| **算法类** | bayesian_optimize、data_analysis | 算法契约、触发条件、收敛判定 | 否，可自动 |
| **流程类** | standard_workflow、report_export | 节点顺序、人工确认点、验收标准 | 视流程而定 |

### 5.1 算法类 Skill：以贝叶斯优化为例

BO 在本项目里是**可选 Skill**（PRD 5.5），这个定位很关键：它不是一个独立功能入口，而是执行链路中可被触发的一个能力。

#### 触发契约

```python
class BayesianOptimizeSkill:
    name = "bayesian_optimize"
    # 前置条件：可优化参数 + 历史数据（PRD 5.5）
    min_history = 5

    def can_apply(self, ctx) -> bool:
        return (
            ctx.params_space is not None          # 有可优化参数空间
            and ctx.history_size >= self.min_history
            and ctx.objective is not None         # 有明确目标指标
        )

    def run(self, ctx, mode="semi_auto") -> dict:
        """mode: auto（全自动）/ semi_auto（每轮展示结果供用户决策）"""
        history = ctx.history
        for round_no in range(1, ctx.max_rounds + 1):
            point = self._suggest(history)                   # 代理模型 + 采集函数
            result = ctx.execute(point)                      # 调设备跑一轮
            history.append((point, result))

            self.trace.emit("bo_round", round=round_no,
                            params=point, metric=result, mode=mode)

            if mode == "semi_auto":
                if not ctx.confirm.ask("继续下一轮？", detail=self._summary(history)):
                    break

            if self._converged(history):                     # 收敛判定
                break

        return {
            "best": max(history, key=lambda x: x[1]),
            "rounds": len(history),
            "vs_baseline": self._compare(history, ctx.baseline),
        }
```

#### 产品化的三个决策点

| 决策点 | 设计 | 为什么由 PM 定而不是算法定 |
|---|---|---|
| 触发时机 | 用户显式开启，不自动触发 | 自动触发会消耗设备机时，用户必须先知道成本 |
| 全自动 vs 半自动 | 两种模式并存，默认半自动 | 科研用户对"机器自己跑 10 轮"不信任，先给可控版本 |
| 收敛判定 | 连续 N 轮无提升 + 提升幅度阈值，可配置 | 这直接决定用户要等多久、花多少机时 |

这条 Skill 的产品价值不在算法本身，而在**把"专家逐轮试错"变成"Agent 自动寻优 + 人工仅在异常时介入"**，专家调参介入从每轮 1 次降到 0。

## 6. 治理：Skill 的准入与下线

PRD 3.3 要求"只开放已校准、可观测、可回滚的 Skill 与工具"，落到机制上是四条：

| 机制 | 做法 | 防的问题 |
|---|---|---|
| **校准准入** | 新 Skill 必须通过标准用例集验证才能标记为可用 | 未验证能力被模型调用到真实设备 |
| **版本管理** | 语义化版本 + 变更记录；大版本需重新走准入 | 改了 handler 但没重新验证 |
| **灰度** | 按机构 / 用户组放量，先 1 家再全量 | 出问题影响面失控 |
| **下架与回滚** | 一键置为不可用，进行中任务走兜底 | 线上事故无法快速止损 |

**"可回滚"在设备场景要特别小心**：液体转移这类动作没有撤销。所以这里的"回滚"实际是"状态补偿"——记录执行到哪一步，人工按 trace 恢复，而不是假装能撤销。

## 7. 失败模式清单

| 现象 | 根因 | 处理 |
|---|---|---|
| 该用 Skill 却直接调了底层工具 | 摘要不够区分，模型走了更短路径 | 摘要里加"适用于多步流程"；规划 prompt 约束优先用 Skill |
| 加载了不该用的 Skill | 只写了 `applies_when`，没有负例 | 强制要求 `not_applies_when`，冲突时以负例为准 |
| 后续节点被上一步 Skill 带偏 | 执行完没卸载上下文 | 节点结束清理，只留结果摘要 |
| Skill 描述与设备实际不符 | SKILL.md 与设备文档两处维护 | SKILL.md 为唯一事实源，设备细节只写"引用哪份协议" |
| 同一 Skill 两个版本行为不一致 | 灰度期间版本混用 | trace 里记录 skill 版本，按版本归因 |
| 上下文超限导致注入失败 | 选中的 Skill 太多 | 限制单任务同时加载数（建议 ≤2），超出走 RAG 按需取 |

## 8. 面试怎么讲（三句话版本）

1. **定位**：Skill 和 MCP 是两层——MCP 是"怎么连设备"，Skill 是"会不会做这件事"。Skill 内部可以调多个 MCP 工具，Agent 只需要发现能力，不需要知道设备细节，所以换设备不影响规划逻辑。
2. **关键设计**：20 多台设备、50 种工作流不可能全量注入上下文，所以做成两段式加载——先注入所有 Skill 的摘要（约 400 token）做能力发现，命中后再加载完整描述和 schema，执行完卸载，避免上一步的能力污染下一步的判断。
3. **一个省事的设计**：SKILL.md 一份文档三处用——加载器读 frontmatter 做发现，RAG 索引读正文做知识检索，人读全文做维护。这样"Agent 知道什么"和"Agent 会做什么"是同一个事实源，不会不同步。

**可能被追问**

- *Q：Skill 和 Workflow 有什么区别？*
  A：Workflow 是确定性的节点图，路径写死；Skill 是可被发现、可按条件分支的能力包，内部允许有判断。我们的 50 种标准化工作流是"流程类 Skill"，因为要复用同一套加载、确认、埋点机制，而不是另起一套引擎。
- *Q：Skill 描述写不好会怎样？*
  A：最典型的是误加载和漏加载。所以我们强制要求写 `not_applies_when`，负例冲突时以负例为准——安全优先于覆盖。另外 Skill 摘要要求一句话说清"适用于多步流程"还是"单步动作"，否则模型会绕过 Skill 直接调底层工具。
- *Q：设备换型号要改多少？*
  A：改 Skill 里的设备绑定和参数映射，SKILL.md 的流程与约束不变，Agent 的 prompt 和规划逻辑完全不动。这正是分层的目的——把变化收敛在 Skill 这一层。
- *Q：怎么知道 Skill 用得好不好？*
  A：trace 里记录 skill 名称 + 版本 + 每步耗时 + 失败原因，能算出各 Skill 的调用成功率、人工介入率、平均步数。某个 Skill 的介入率异常升高，通常意味着它的描述或校验规则需要改。