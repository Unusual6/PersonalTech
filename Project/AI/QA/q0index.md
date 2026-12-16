# AI / Agent 工程师面试高频题库 · 总览与索引

> 生成依据：
> - **JD 描述**：[`Project/AI/JD.md`](../JD.md)（精选 34 条岗位，A 级核心匹配 11 条：字节 AI Platform / Agent 系统、阿里未来生活实验室 / agentic 评测、百度 agent、BOSS直聘 Agent、阿里淘宝 Agent、美团 MCP / 智能体等）
> - **最新面经**：2026 年公开面经题单与面经帖——面灵AI「AI Agent 155 道」九大主题、面灵AI「大模型与 AI Agent 265 道」九大主题，以及字节、阿里千问、阿里淘天、百度、美团、腾讯混元、蚂蚁、智谱、快手、小红书、蔚来等近期面经
> - **个人口径**：[`Project/resume/al.md`](../../resume/al.md) 及仓库技术文档 [agent.md](../agent.md)、[planning.md](../planning.md)、[mcp.md](../mcp.md)、[rag.md](../rag.md)、[eval.md](../eval.md)、[hitl.md](../hitl.md)、[bo.md](../bo.md)、[skill.md](../skill.md)
>
> 统计：11 个文件，136 道主题（含手撕代码 12 节），每题含「标准答案（可直接口述）+ 结合本项目 + 可能追问」，连同追问可展开为 230+ 个问答。

---

## 1. 文件索引

| 文件 | 覆盖主题 | 对应 JD 高频要求 | 对应项目文档 |
|---|---|---|---|
| [q1agent.md](./q1agent.md) | Agent 基础概念、架构模式、Harness 与运行时工程 | Agent 系统设计 · Agent Harness · LangGraph · 任务规划 · 模型路由 | agent.md / planning.md / skill.md |
| [q1tool.md](./q1tool.md) | Function Calling、MCP、Skill 与工具治理 | Tool Use · Function Calling · MCP 架构 · Skill 动态加载 | mcp.md / skill.md |
| [q1context.md](./q1context.md) | 记忆管理与上下文工程 | Memory · 上下文治理 · 长程任务 | agent.md（状态分层） / skill.md |
| [q1rag.md](./q1rag.md) | RAG 全链路与检索评测 | RAG · 知识库 · 检索增强 · Agentic RAG | rag.md |
| [q1eval.md](./q1eval.md) | 评测、可观测、幻觉、安全与 HITL | Eval · Trace · Badcase 归因 · HITL · 越权与注入 | eval.md / hitl.md |
| [q1multiagent.md](./q1multiagent.md) | 多智能体协作与系统设计题 | 多智能体 · 任务编排 · 平台架构 | agent.md / planning.md |
| [q1device.md](./q1device.md) | Agent 控制物理设备：设备接入、机械臂、AGV 与执行安全 | 设备调度 · MCP / MQTT 接入 · 具身智能 · 安全围栏 | mcp.md / agent.md / hitl.md / skill.md / eval.md |
| [q1training.md](./q1training.md) | 训练对齐与模型基础（算法岗加分项） | SFT/RLHF/DPO/GRPO · Agentic RL · LoRA · 推理优化 | bo.md / al.md（实习段） |
| [q2project.md](./q2project.md) | 简历项目深挖与量化口径追问 | 「结合项目讲」「怎么量化」「失败怎么办」 | 全部项目文档 + al.md |
| [q2coding.md](./q2coding.md) | Agent 特色手撕代码 + 通用高频题 | 手撕 ReAct / 上下文压缩 / 死循环检测 / 路由 | agent.md / eval.md |
| [q0index.md](./q0index.md) | 本文件：总览与使用方法 | — | — |

---

## 2. 题目优先级

### P0 · 必须脱口而出（几乎每轮都被问）
- 什么是 Agent，Agent 和 Workflow 的边界与选型（q1agent Q1-Q3）
- ReAct 工作流程、优缺点；ReAct vs Plan-Execute-Replan（q1agent Q4-Q5）
- 为什么用状态图编排而不是 while/ReAct；LangGraph 状态快照（q1agent Q7）
- Prompt / Context / Harness Engineering 三者区别（q1agent Q8）
- Function Calling 原理；参数格式错误怎么处理（q1tool Q1-Q2）
- MCP 是什么、和 Function Calling 的区别；MCP 和 Skill 的区别（q1tool Q3、Q6）
- 上下文压缩放在哪一步；长对话窗口受限怎么办（q1context Q5-Q6）
- 工具调用报错/超时/连续失败怎么处理（q1tool Q11）
- 评测体系怎么建、成功率怎么定义、幻觉率怎么算（q1eval Q1-Q4）
- 死循环怎么防；四类典型故障（q1eval Q6-Q7）
- HITL 触发确认时 Loop 状态怎么暂停与恢复（q1eval Q11）
- 用 3 分钟讲清你的项目 + 95% / 20→10 / +5% 的口径（q2project Q1-Q2、Q9、Q10）

### P1 · 要能结合项目讲出细节
- Skill 两段式加载、上百 Skill 怎么管（q1tool Q6、Q8-Q9）
- 重试、幂等与「没收到结果≠没执行」（q1tool Q11）
- 长短期记忆、记忆 vs RAG、防污染（q1context Q1-Q3）
- 混合检索、Rerank、RRF、RAG 评测（q1rag Q5-Q9）
- Prompt Injection、越权控制、沙箱（q1eval Q8-Q10）
- 多智能体协作模式、隔离与失败回退（q1multiagent Q1-Q6）
- 手写 ReAct Agent / 上下文压缩 / 死循环检测（q2coding Q1-Q4）
- Agent 控制物理设备：设备抽象、异步接入、机械臂 / AGV、幂等与安全护栏（q1device Q1-Q12）

### P2 · 加分项（冲刺算法岗 / 差异化）
- SFT / RLHF / DPO / GRPO / Agentic RL（q1training Q1-Q6）
- LoRA、SFT 数据、推理加速、Transformer 基础（q1training Q7-Q10）
- 多模态 VLM / function call / UI 操作（q1training Q11，对应 B8/B20 与长城实习）
- 贝叶斯优化细节与口径（q2project Q10）
- 手撕 MHA / LRU / Top-K（q2coding Q7-Q9）

---

## 3. 使用方法（面试前怎么背）

1. **先过口径，再记例子**：每题的「标准答案」是 generic 版本，任何公司都能用；「结合本项目」才是让面试官相信你真的做过的部分。2026 面经的普遍规律是：概念题只是敲门砖，后面一定跟一句「你们项目里具体怎么做的」。
2. **每个回答用「三句话结构」**：定位（这东西解决什么问题）→ 关键设计（我们的做法 + 为什么）→ 取舍/最容易出事的一条。仓库每篇技术文档末尾的「面试怎么讲（三句话版本）」可直接背。
3. **所有数字必须带口径**：说 95% 要能立刻答出「结果符合预期且无需人工返工、分母是所有进入执行阶段的任务、人工兜底单列、平台故障不算效果」；说 20→10 要同时说「预算减半 + 产率相对经验基线 +5%」。只报数字不报口径，会被一路追到底。
4. **概念题准备一层追问**：每个答案后面都写了「可能追问」，至少准备到第二层（例如：为什么 → 你们怎么落 → 效果怎么量化 → 失败了怎么办）。
5. **诚实原则**：简历没有的（SFT/RL 生产经验、显式长期记忆、后端服务化）不要虚构。q2project Q13、Q15 给了「承认短板 + 讲迁移思路」的答法。

---

## 4. 2026 面经的四个新增重灾区（JD 也高度重合）

| 重灾区 | 典型问法 | 本仓库对应 |
|---|---|---|
| **Harness 与运行时工程** | Harness 和 LangChain 区别？Runtime 怎么统一适配多厂商？失败怎么降级？ | q1agent Q7-Q11 |
| **Context Engineering** | 压缩放链路哪一步？工具结果怎么压？上下文污染 vs 工具污染？ | q1context Q4-Q9 |
| **Skill / MCP / 工具治理** | 上百 Skill 怎么管？渐进式披露？越权怎么监控？MCP 过时了吗？ | q1tool Q3-Q14 |
| **评测与安全闭环** | Trace 怎么设计？归因怎么做？幻觉率怎么定义？HITL 状态怎么恢复？ | q1eval 全篇、q2project Q9 |

---

## 5. 与 JD 的对应速查（投递前按岗位挑题）

| 岗位（JD.md 编号） | 重点题库 |
|---|---|
| A1 字节 AI Platform（评测→归因→优化→再评测自进化） | q1eval 全篇、q2project Q9/Q16、q1context |
| A2 字节 Agent 系统核心建设 | q1agent、q1tool、q1context、q2project |
| A3 阿里未来生活实验室（电商 Agent 框架） | q1agent、q1multiagent、q1rag、q2project |
| A4 阿里 agentic 评测专家（Coding & Agent 评测） | q1eval、q2coding、q1agent Q7、q1training Q6 |
| A5 百度 agent 算法（含多模态/Prompt） | q1agent、q1context、q1training Q11 |
| A6 BOSS直聘 Agent（多轮对话完成任务） | q1agent、q1context、q1multiagent、q2project |
| A7 阿里淘天 Agent（规划/工具/端到端闭环） | q1agent、q1tool、q1multiagent Q7、q2coding Q4/Q10 |
| A8 美团 MCP 架构师 | q1tool 全篇、q1device Q11、q1eval Q8-Q10 |
| A9 / A10 美团智能体（Harness/上下文治理/后训练） | q1agent、q1context、q1training |
| B3 / B4 / B11 / B17 / B19 / B21 偏后训练与 Agent 结合 | q1training 全篇、q1agent Q12 |
| B2 Memory 基础设施 | q1context 全篇 |
| B8 / B15 / B20 多模态 / 汽车座舱 | q1training Q11、q2project Q14、q1device Q15 |
| B14 蚂蚁 ASystem（具身智能）/ 机器人设备方向 | q1device 全篇、q2project Q8 |
