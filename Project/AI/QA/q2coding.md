# 手撕代码：Agent 特色题 + 通用高频题（Python）

> 对应 JD：A4（Coding & Agent 评测）/A5/A7（手写工具调度器）/B1/B16 ｜ 面经来源：2026 面经新增高频手撕——「脱离框架手写 ReAct Agent」「手写上下文压缩/滑动窗口摘要」「工具调用完整链路」「多 Agent 消息路由器」「死循环检测器」「带依赖与并发配额的工具调度器」+ 经典算法题 ｜ 仓库口径：[agent.md](../agent.md)、[eval.md](../eval.md)、[mcp.md](../mcp.md)

> 答题习惯：先讲输入输出与边界，再写主逻辑，最后补复杂度与异常；Agent 类手撕一定要**主动提到终止条件、异常处理、幂等/去重**——面试官就是看这个。

---

## 1. 手写一个最小 ReAct Agent（不依赖任何框架）

**题目**：给定工具注册表和一个 `llm(messages) -> str`，手写 ReAct 循环：工具注册、循环控制、终止条件、异常处理。

```python
import json


class Tool:
    def __init__(self, name, description, schema, func):
        self.name, self.description, self.schema, self.func = name, description, schema, func

    def run(self, args: dict):
        if not isinstance(args, dict):
            raise ValueError("arguments must be a JSON object")
        for key in self.schema.get("required", []):
            if key not in args:
                raise ValueError(f"missing required argument: {key}")
        return self.func(**args)


class ReActAgent:
    def __init__(self, llm, tools, max_steps=10, max_repeat=3):
        self.llm = llm
        self.tools = {t.name: t for t in tools}      # 工具注册
        self.max_steps = max_steps
        self.max_repeat = max_repeat
        self._seen = {}                               # 入参指纹 -> 次数（防重复调用）

    def _system_prompt(self):
        lines = ["你是一个会使用工具的助手。每一步只输出一个 JSON：",
                 '调工具：{"thought": "...", "action": {"name": "工具名", "args": {...}}}',
                 '或结束：{"thought": "...", "final": "最终回答"}',
                 "可用工具："]
        for t in self.tools.values():
            lines.append(f"- {t.name}: {t.description}; schema={json.dumps(t.schema, ensure_ascii=False)}")
        return "\n".join(lines)

    @staticmethod
    def _parse(raw: str):
        # 容错：去掉 markdown code fence，截取第一个 {...}
        s = raw.strip().strip("`")
        if s.startswith("json"):
            s = s[4:].strip()
        if not s.startswith("{"):
            s = s[s.find("{"):]
        if not s.endswith("}"):
            s = s[: s.rfind("}") + 1]
        return json.loads(s)

    def run(self, user_input: str):
        messages = [
            {"role": "system", "content": self._system_prompt()},
            {"role": "user", "content": user_input},
        ]
        trace = []
        for step in range(self.max_steps):
            try:
                raw = self.llm(messages)
                msg = self._parse(raw)
            except Exception as e:
                # 模型输出无法解析：把错误回给模型让它重试（不抛给用户）
                messages.append({"role": "assistant", "content": raw if 'raw' in locals() else ""})
                messages.append({"role": "user", "content": f"上一步输出无法解析为 JSON：{e}。请重新输出合法 JSON。"})
                trace.append({"step": step, "error": f"parse_error: {e}"})
                continue

            if "final" in msg:                        # 终止条件 1：模型给出最终答案
                trace.append({"step": step, "final": msg["final"]})
                return {"final": msg["final"], "steps": step + 1, "trace": trace}

            action = msg.get("action") or {}
            name, args = action.get("name"), action.get("args", {})
            if name not in self.tools:                # 工具不存在：回给模型，不执行
                observation = f"错误：工具 {name!r} 不存在，可用工具：{list(self.tools)}"
            else:
                fp = name + ":" + json.dumps(args, sort_keys=True, ensure_ascii=False)
                self._seen[fp] = self._seen.get(fp, 0) + 1
                if self._seen[fp] > self.max_repeat:   # 终止条件 2：重复调用检测
                    observation = f"错误：重复调用 {name} 相同参数超过 {self.max_repeat} 次，请换方法或直接回答。"
                else:
                    try:
                        observation = json.dumps(self.tools[name].run(args), ensure_ascii=False)
                    except Exception as e:            # 工具异常：归一化为 observation
                        observation = f"工具执行失败：{type(e).__name__}: {e}"

            messages.append({"role": "assistant", "content": json.dumps(msg, ensure_ascii=False)})
            messages.append({"role": "user", "content": f"Observation: {observation}"})
            trace.append({"step": step, "tool": name, "args": args, "observation": observation})

        # 终止条件 3：步数上限
        return {"final": None, "error": "max_steps_exceeded", "steps": self.max_steps, "trace": trace}
```

**要点口述**：终止条件有四个（final / 步数上限 / 重复调用检测 / 解析失败重试上限）；工具不存在、参数错误、执行异常都转成 observation 让模型自纠；**不信任模型输出**，工具名要查注册表、参数要 schema 校验。

---

## 2. 手写简易上下文压缩 / 滑动窗口摘要

**题目**：给定消息列表和 token 上限，决定哪些保留、哪些摘要、哪些卸载。

```python
def compress_messages(messages, token_limit, count_tokens, summarize_fn,
                      keep_last=4, big_tool_chars=800):
    """
    messages: [{"role": "system|user|assistant|tool", "content": str, ...}]
    count_tokens(text) -> int
    策略：1) system 永不压缩；2) 大工具结果原地卸载（只留摘要+引用）；
          3) 超预算时保留最近 keep_last 条，更老的合并成一条摘要。
    """
    system = [m for m in messages if m["role"] == "system"]
    dialog = [m for m in messages if m["role"] != "system"]

    def total(ms):
        return sum(count_tokens(str(m.get("content", ""))) for m in ms)

    # 1) 大结果卸载（原文应在外部落盘，这里只留引用）
    for i, m in enumerate(dialog):
        content = str(m.get("content", ""))
        if m["role"] == "tool" and len(content) > big_tool_chars:
            dialog[i] = {**m, "content": f"[结果已卸载，原文见 artifact:{m.get('id', i)}，长度 {len(content)}]"}
    if total(system + dialog) <= token_limit:
        return system + dialog

    # 2) 滑动窗口：保留最近 keep_last 条原文
    if len(dialog) <= keep_last:
        return system + dialog
    old, keep = dialog[:-keep_last], dialog[-keep_last:]

    # 3) 更老的消息做滚动摘要（摘要也应限长）
    summary_text = summarize_fn(old)                 # 小模型/规则，输入 = 旧消息
    remaining = max(1, token_limit - total(system + keep))
    if count_tokens(summary_text) > remaining:       # 摘要仍超预算则截断（或再压缩）
        summary_text = summary_text[: max(0, remaining * 2)]
    summary_msg = {"role": "assistant", "content": f"[历史摘要] {summary_text}"}
    return system + [summary_msg] + keep
```

**要点口述**：按 token 预算触发而非固定轮数；**渐进压缩**——一次只压最老的一段，不要一次性大段压缩打断体验；关键消息（用户原始目标、确认记录、最后一次错误）不丢；摘要是带 schema 的摘要（目标/约束/结论/未完成事项）。

---

## 3. 手写一次完整的工具调用链路（解析 → 校验 → 执行 → 回传）

```python
def handle_tool_call(text, tools, validate_fn=None, max_retry=2):
    """
    text: 模型输出的 JSON 字符串
    tools: {name: callable}
    返回统一归一化结构：{status, data/error, retryable}
    """
    # 1) 解析
    try:
        payload = json.loads(text)
        name = payload["name"]
        args = payload.get("arguments") or payload.get("args") or {}
    except Exception as e:
        return {"status": "error", "error": {"type": "parse_error", "message": str(e), "retryable": True}}

    # 2) 工具白名单
    if name not in tools:
        return {"status": "error", "error": {"type": "unknown_tool", "message": name, "retryable": False}}

    # 3) schema/业务校验（失败不执行；retryable 表示可让模型重生成）
    try:
        validate_fn = validate_fn or (lambda n, a: None)
        validate_fn(name, args)
    except Exception as e:
        return {"status": "error", "error": {"type": "validation_error", "message": str(e), "retryable": True}}

    # 4) 执行（异常 → 归为工具错误）
    try:
        data = tools[name](**args)
        return {"status": "ok", "data": data}
    except Exception as e:
        return {"status": "error", "error": {"type": "tool_error", "message": str(e), "retryable": False}}
```

**要点口述**：解析失败与校验失败"打回模型重生成"，最多 2 轮、禁止原样重试；业务校验失败走澄清而不是让模型改参数；执行结果要归一化，`retryable` 交给上层决定重试/重规划/转人工。

---

## 4. 手写死循环检测器（给定调用轨迹判断是否重复）

**题目**：最近 window 次调用里，同一个工具带同样参数出现 k 次及以上即判定死循环（入参要归一化：`["A2","A1"]` 与 `["A1","A2"]` 等价、`100` 与 `100.0` 等价）。

```python
import hashlib
import json
from collections import Counter, deque


def normalize(value):
    """递归归一化：dict 按 key 排序、list 排序（元素为基本类型时）、数值 int/float 统一、字符串去空白。"""
    if isinstance(value, dict):
        return {k: normalize(v) for k, v in sorted(value.items())}
    if isinstance(value, list):
        items = [normalize(v) for v in value]
        if all(isinstance(v, (str, int, float, bool)) for v in items):
            return sorted(items, key=lambda x: (str(type(x)), str(x)))
        return items
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, str):
        return value.strip()
    return value


def fingerprint(tool: str, args: dict) -> str:
    raw = tool + "|" + json.dumps(normalize(args or {}), sort_keys=True, ensure_ascii=False)
    return hashlib.md5(raw.encode()).hexdigest()


def is_looping(calls, window=5, k=3):
    recent = calls[-window:]
    counts = Counter(fingerprint(c.get("tool", ""), c.get("args", {})) for c in recent)
    return any(n >= k for n in counts.values())


class LoopDetector:
    """流式版本：每来一次调用 O(1) 更新，维护最近 window 的指纹计数。"""
    def __init__(self, window=5, k=3):
        self.window, self.k = window, k
        self.q = deque()
        self.counter = Counter()

    def add(self, tool: str, args: dict) -> bool:
        fp = fingerprint(tool, args)
        self.q.append(fp)
        self.counter[fp] += 1
        if len(self.q) > self.window:
            old = self.q.popleft()
            self.counter[old] -= 1
            if self.counter[old] <= 0:
                del self.counter[old]
        return self.counter[fp] >= self.k
```

**要点口述**：除了"同工具同参数重复"，工程上还会检测"同 thought 反复出现""每次重试结果完全相同"；检测到循环不是硬失败，而是返回上次结果/提示模型换方式/转人工。

---

## 5. 手写多 Agent 消息路由器（按能力分发 + 超时 + 失败重试）

```python
import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout


class MessageRouter:
    def __init__(self, agents: dict, max_retry=1):
        """
        agents: {"能力名": callable(payload: dict) -> dict}
        """
        self.agents = agents
        self.max_retry = max_retry
        self.pool = ThreadPoolExecutor(max_workers=len(agents) or 1)

    def call(self, agent_name: str, payload: dict, timeout: float = 10.0, task_id: str = ""):
        if agent_name not in self.agents:
            return {"task_id": task_id, "status": "error",
                    "error": {"type": "unknown_agent", "message": agent_name, "retryable": False}}
        last_err = None
        for attempt in range(self.max_retry + 1):
            start = time.time()
            try:
                fut = self.pool.submit(self.agents[agent_name], payload)
                result = fut.result(timeout=timeout)
                return {"task_id": task_id, "status": "ok", "data": result,
                        "attempt": attempt + 1, "elapsed_ms": int((time.time() - start) * 1000)}
            except FutureTimeout:
                last_err = {"type": "timeout", "message": f"{agent_name} timeout>{timeout}s", "retryable": False}
                # 超时不盲目重试：应先查该任务的外部状态（幂等 task_id），这里选择直接返回
                break
            except Exception as e:
                last_err = {"type": "agent_error", "message": f"{type(e).__name__}: {e}",
                            "retryable": True}
        return {"task_id": task_id, "status": "error", "error": last_err,
                "attempt": self.max_retry + 1}

    def broadcast(self, targets: list, payload: dict, timeout: float = 10.0):
        """并行分发 + 聚合：哪个成功收哪个，失败的单独返回。"""
        futs = {name: self.pool.submit(self.call, name, payload, timeout) for name in targets}
        ok, failed = {}, {}
        for name, fut in futs.items():
            res = fut.result()
            (ok if res["status"] == "ok" else failed)[name] = res
        return {"ok": ok, "failed": failed}
```

**要点口述**：路由靠能力注册表（name/description/tags）；结果统一信封带 task_id 便于幂等去重；**超时不盲目重试**（可能已执行），先查状态；失败有限重试后上报主 Agent；并行聚合保留失败项，不整体失败。

---

## 6. 手写带依赖与并发配额的工具调度器（淘天一面原题）

```python
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED


def run_dag(steps, max_concurrency=2):
    """
    steps: [{"id": "s1", "action": "transfer", "deps": [], "fn": callable(inputs: dict)},
            {"id": "s2", "action": "centrifuge", "deps": ["s1"], "fn": ...}]
    返回 (results, errors)。按依赖拓扑调度；并发不超过 max_concurrency；
    依赖失败/循环依赖的步骤不执行并记录错误。
    """
    by_id = {s["id"]: s for s in steps}
    results, errors = {}, {}
    pending = set(by_id)
    running = {}   # future -> step_id

    with ThreadPoolExecutor(max_workers=max_concurrency) as pool:
        while pending or running:
            # 提交所有依赖已完成的就绪步骤
            for sid in list(pending):
                s = by_id[sid]
                deps = s.get("deps", [])
                if all(d in results for d in deps):
                    pending.remove(sid)
                    inputs = {d: results[d] for d in deps}
                    running[pool.submit(s["fn"], inputs)] = sid

            if not running:
                # 没有可运行的任务：剩余步骤是循环依赖或依赖失败
                for sid in list(pending):
                    errors[sid] = "unresolved_dependency"
                pending.clear()
                break

            done, _ = wait(list(running), return_when=FIRST_COMPLETED)
            for fut in done:
                sid = running.pop(fut)
                try:
                    results[sid] = fut.result()
                except Exception as e:
                    errors[sid] = f"{type(e).__name__}: {e}"

    return results, errors
```

**要点口述**：这是状态图执行器的极简版；生产版还要加：每个工具的并发/速率配额（Semaphore）、资源锁（同一设备互斥）、幂等键、失败重试策略与局部重规划、每步 checkpoint。

---

## 7. 合并嵌套 JSON / 扁平化

```python
def deep_merge(a: dict, b: dict) -> dict:
    """b 覆盖 a；两边都是 dict 时递归合并；不修改入参。"""
    out = dict(a)
    for k, v in b.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def flatten(d: dict, parent: str = "", sep: str = ".") -> dict:
    out = {}
    for k, v in d.items():
        key = f"{parent}{sep}{k}" if parent else k
        if isinstance(v, dict) and v:
            out.update(flatten(v, key, sep))
        else:
            out[key] = v
    return out


def unflatten(d: dict, sep: str = ".") -> dict:
    out = {}
    for k, v in d.items():
        cur = out
        parts = k.split(sep)
        for p in parts[:-1]:
            cur = cur.setdefault(p, {})
        cur[parts[-1]] = v
    return out
```

---

## 8. LRU Cache（字典 + 双向链表 / OrderedDict）

```python
from collections import OrderedDict


class LRUCache:
    def __init__(self, capacity: int):
        self.cap = capacity
        self.data = OrderedDict()

    def get(self, key):
        if key not in self.data:
            return -1
        self.data.move_to_end(key)
        return self.data[key]

    def put(self, key, value):
        if key in self.data:
            self.data.move_to_end(key)
        self.data[key] = value
        if len(self.data) > self.cap:
            self.data.popitem(last=False)   # 淘汰最久未使用
```

**追问**：不用 `OrderedDict` 就手写双向链表 + dict（head/tail 哨兵节点，get/put O(1)）；并发场景要加锁或分段锁（类似工具缓存/幂等缓存）。

---

## 9. PyTorch 手写 MultiHeadAttention（可扩展 cross-attention）

```python
import torch
import torch.nn as nn


class MultiHeadAttention(nn.Module):
    def __init__(self, d_model: int, n_heads: int):
        super().__init__()
        assert d_model % n_heads == 0
        self.d_model, self.n_heads = d_model, n_heads
        self.d_k = d_model // n_heads
        self.q_proj = nn.Linear(d_model, d_model)
        self.k_proj = nn.Linear(d_model, d_model)
        self.v_proj = nn.Linear(d_model, d_model)
        self.out_proj = nn.Linear(d_model, d_model)

    def forward(self, x, context=None, mask=None):
        """
        x: [B, T, d_model]；context 为空做自注意力，否则做 cross-attention（K/V 来自 context）
        mask: 可广播到 [B, n_heads, T_q, T_k] 的 bool/0-1 掩码（1 保留，0 屏蔽）
        """
        B, T, _ = x.shape
        ctx = x if context is None else context
        S = ctx.shape[1]
        q = self.q_proj(x).view(B, T, self.n_heads, self.d_k).transpose(1, 2)      # [B,H,T,d]
        k = self.k_proj(ctx).view(B, S, self.n_heads, self.d_k).transpose(1, 2)    # [B,H,S,d]
        v = self.v_proj(ctx).view(B, S, self.n_heads, self.d_k).transpose(1, 2)    # [B,H,S,d]

        scores = torch.matmul(q, k.transpose(-2, -1)) / (self.d_k ** 0.5)          # [B,H,T,S]
        if mask is not None:
            scores = scores.masked_fill(mask == 0, float("-inf"))
        attn = torch.softmax(scores, dim=-1)
        out = torch.matmul(attn, v)                                                # [B,H,T,d]
        out = out.transpose(1, 2).contiguous().view(B, T, self.d_model)
        return self.out_proj(out)
```

**追问**：为什么要 `transpose(...).contiguous()`？（view 需要连续内存）；mask 的 shape 怎么构造（padding mask `[B,1,1,S]`，causal mask 上三角）；计算复杂度 O(B·H·T·S·d)。

---

## 10. Top-K（快速选择 vs 堆）

```python
import heapq
import random


def topk_heap(nums, k):
    """O(n log k)，适合海量数据/流式；k 相对 n 很小时最快。"""
    if k <= 0:
        return []
    heap = nums[:k]
    heapq.heapify(heap)                    # 小顶堆，堆顶是当前第 k 大
    for x in nums[k:]:
        if x > heap[0]:
            heapq.heapreplace(heap, x)
    return sorted(heap, reverse=True)


def _partition_desc(a, l, r):
    pivot = a[random.randint(l, r)]
    i, j = l, r
    while i <= j:
        while a[i] > pivot: i += 1
        while a[j] < pivot: j -= 1
        if i <= j:
            a[i], a[j] = a[j], a[i]
            i += 1
            j -= 1
    return i, j


def topk_quickselect(nums, k):
    """期望 O(n)，最坏 O(n^2)（随机 pivot 缓解）；会修改副本；无序数组也能用。"""
    a = nums[:]
    n = len(a)
    k = min(k, n)
    if k <= 0:
        return []
    l, r = 0, n - 1
    while l <= r:
        i, j = _partition_desc(a, l, r)
        if k - 1 <= j:          # 第 k 大在左半区
            r = j
        elif k - 1 >= i:        # 在右半区
            l = i
        else:                   # 分界在 [j+1, i-1]，前 k 个已确定
            break
    return sorted(a[:k], reverse=True)
```

**追问**：时间复杂度、空间复杂度；为什么无序数组不能二分（需要有序才能按值域二分）？Top-K 的并行化（分片各取 top-k 再归并）。

---

## 11. 通用高频算法题速通

### 11.1 反转链表（迭代）

```python
def reverse_list(head):
    prev, cur = None, head
    while cur:
        nxt = cur.next
        cur.next = prev
        prev, cur = cur, nxt
    return prev
```

### 11.2 二叉树层序遍历（BFS）

```python
from collections import deque

def level_order(root):
    if not root:
        return []
    res, q = [], deque([root])
    while q:
        level = []
        for _ in range(len(q)):
            node = q.popleft()
            level.append(node.val)
            if node.left: q.append(node.left)
            if node.right: q.append(node.right)
        res.append(level)
    return res
```

### 11.3 无重复字符的最长子串（滑动窗口）

```python
def length_of_longest_substring(s: str) -> int:
    last, left, ans = {}, 0, 0
    for i, ch in enumerate(s):
        if ch in last and last[ch] >= left:
            left = last[ch] + 1
        last[ch] = i
        ans = max(ans, i - left + 1)
    return ans
```

### 11.4 接雨水（双指针，O(n)/O(1)）

```python
def trap(height) -> int:
    l, r = 0, len(height) - 1
    left_max = right_max = ans = 0
    while l < r:
        left_max = max(left_max, height[l])
        right_max = max(right_max, height[r])
        if left_max < right_max:
            ans += left_max - height[l]
            l += 1
        else:
            ans += right_max - height[r]
            r -= 1
    return ans
```

### 11.5 字符串解码（栈）

```python
def decode_string(s: str) -> str:
    stack, cur, num = [], "", 0
    for ch in s:
        if ch.isdigit():
            num = num * 10 + int(ch)
        elif ch == "[":
            stack.append((cur, num))
            cur, num = "", 0
        elif ch == "]":
            prev, cnt = stack.pop()
            cur = prev + cur * cnt
        else:
            cur += ch
    return cur
```

### 11.6 最大正方形（DP）

```python
def maximal_square(matrix) -> int:
    if not matrix or not matrix[0]:
        return 0
    m, n = len(matrix), len(matrix[0])
    dp = [0] * (n + 1)
    ans = 0
    for i in range(m):
        prev_diag = 0
        for j in range(1, n + 1):
            old = dp[j]
            if matrix[i][j - 1] == "1":
                dp[j] = 1 + min(dp[j], dp[j - 1], prev_diag)
                ans = max(ans, dp[j])
            else:
                dp[j] = 0
            prev_diag = old
    return ans * ans
```

### 11.7 路径总和 III（前缀和 + DFS）

```python
from collections import defaultdict

def path_sum(root, target: int) -> int:
    prefix = defaultdict(int)
    prefix[0] = 1
    def dfs(node, cur):
        if not node:
            return 0
        cur += node.val
        res = prefix[cur - target]
        prefix[cur] += 1
        res += dfs(node.left, cur) + dfs(node.right, cur)
        prefix[cur] -= 1
        return res
    return dfs(root, 0)
```

---

## 12. Agent 手撕题的通用答题模板

1. **先定义数据结构**：工具注册表（name/description/schema/func）、消息结构、统一返回 `{status, data, error{type, retryable}}`。
2. **写出循环骨架**：`for step in range(max_steps)` + 终止条件（final / 步数 / 重复调用 / 预算）。
3. **异常路径一定要写**：解析失败、工具不存在、参数校验失败、执行异常、超时——每种都要有去向（回给模型/重试/转人工），不能 `raise` 直接挂。
4. **主动加分点**：入参归一化指纹去重、幂等键、schema 校验、事件 trace 记录（每步记录 tool/args/observation/耗时）。
5. **说完复杂度与边界**：被问到就补"时间复杂度/内存/并发安全/可恢复性"（例如状态快照、checkpoint、资源锁）。
