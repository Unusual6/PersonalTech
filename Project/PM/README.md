# PM 知识库

## 基础知识 (basic/)

按优先级分类,建议按 p0 → p1 → p2 顺序学习

### 🔴 P0 - 核心基础(必读)

| 文档 | 内容 | 适用阶段 |
|------|------|----------|
| [p0-outline.md](basic/p0-outline.md) | 产品经理能力大纲(全局概览) | 入门先看 |
| [p0-basic.md](basic/p0-basic.md) | 产品基本功(需求分析、产品设计、优先级、指标) | 全周期 |
| [p0-user-research.md](basic/p0-user-research.md) | 用户研究方法与需求验证 | 探索与定义 |
| [p0-delivery.md](basic/p0-delivery.md) | 产品交付流程与跨团队协作 | 规划到上线 |

### 🟡 P1 - 进阶知识(推荐)

| 文档 | 内容 | 适用阶段 |
|------|------|----------|
| [p1-ai-product.md](basic/p1-ai-product.md) | AI 平台产品全生命周期与 PM 职责 | AI PM 专项 |
| [p1-data-analysis.md](basic/p1-data-analysis.md) | 数据分析能力体系与学习路径 | 全周期 |

### 🟢 P2 - 参考工具(按需查阅)

| 文档 | 内容 | 适用场景 |
|------|------|----------|
| [p2-terms.md](basic/p2-terms.md) | 产品经理必备术语手册 | 入门与查阅 |

---

## 面试问答 (QA/)

按优先级分类,建议按 q0 → q1 → q2 顺序准备

### 🔴 P0 - 最高优先级(面试必问核心)

| 文档 | 内容 | 适用场景 |
|------|------|----------|
| [q0common.md](QA/q0common.md) | 通用面试20题(自我介绍、职业规划、产品理解等) | 所有 PM 面试 |
| [q0requirement.md](QA/q0requirement.md) | 需求分析问答(真伪判断、优先级、冲突处理) | 需求分析面试 |
| [q0design.md](QA/q0design.md) | 产品设计问答(UI/UX、信息架构、原型) | 产品设计面试 |
| [q0question.md](QA/q0question.md) | AI 产品经理高频面试问答集(综合) | AI PM 面试 |

### 🟡 P1 - 高优先级(经常问到)

| 文档 | 内容 | 适用场景 |
|------|------|----------|
| [q1data.md](QA/q1data.md) | 数据分析问答(指标波动、漏斗、A/B测试) | 数据驱动面试 |
| [q1cooperation.md](QA/q1cooperation.md) | 项目管理与跨团队协作问答 | 协作能力面试 |
| [q1competitor.md](QA/q1competitor.md) | 竞品分析与用户研究问答 | 市场洞察面试 |
| [q1strategy.md](QA/q1strategy.md) | 产品战略与深度思考(0-1规划、生命周期、护城河) | 高级 PM 面试 |
| [q1ai.md](QA/q1ai.md) | AI/Agent 技术问答(模型选型、评估、成本) | AI PM 面试 |
| [q1business.md](QA/q1business.md) | 产品运营与增长 + 商业化问答 | 运营/商业化面试 |

### 🟢 P2 - 补充性内容

| 文档 | 内容 | 适用场景 |
|------|------|----------|
| [q2experience.md](QA/q2experience.md) | 个人经历深度问答(商业化场景实战) | 有经验的 PM |
| [q2prd.md](QA/q2prd.md) | PRD写作与技术协作(文档能力、研发沟通、验收) | 产品基本功面试 |
| [q2behavior.md](QA/q2behavior.md) | 行为面试与软技能(时间管理、压力应对、冲突处理) | 所有 PM 面试 |

---

## 项目文档 (Project/)

| 文档 | 内容 |
|------|------|
| [agent-platform-prd.md](basic/agent-platform-prd.md) | AI4S 黑灯实验室 Agent 平台 PRD(V1.3) |

---

## AI 技术文档 (Project/AI/)

按处理链路顺序阅读：从执行引擎到能力封装，再到验证与优化。

| 层 | 文档 | 核心内容 |
|----|------|----------|
| **主干** | [agent.md](../AI/agent.md) | Agent 架构、State 分层、状态图编排、中断恢复、模型选型与成本 |
| **理解** | [planning.md](../AI/planning.md) | 意图 schema、澄清策略、DAG 拆解、拆解粒度、重规划 |
| **编排** | [skill.md](../AI/skill.md) | Skill 包结构、两段式动态加载、算法类 Skill、治理与下线 |
| **接入** | [mcp.md](../AI/mcp.md) | MCP 握手与调用链路、工具 schema、入参去重、错误分级 |
| **知识** | [rag.md](../AI/rag.md) | 两类知识库、切分与选型、检索链路、实验报告检索与评测 |
| **风控** | [hitl.md](../AI/hitl.md) | 四档风险分级、确认界面设计、中断恢复、黑名单与信任授权 |
| **验证** | [eval.md](../AI/eval.md) | 成功率五种口径、Trace 埋点、四类归因、评测集与监控看板 |
| **优化** | [bo.md](../AI/bo.md) | 代理模型与采集函数、参数空间、产品化决策、数字口径 |

---

## 其他

| 文档 | 内容 |
|------|------|
| [resume/pm.md](../resume/pm.md) | 产品经理简历（主投版本） |
| [resume/al.md](../resume/al.md) | 算法方向简历（同一项目，算法视角） |
| [todo.md](todo.md) | 待办清单与学习规划 |
