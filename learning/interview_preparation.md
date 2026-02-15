# nanobot 面试准备指南

> 基于 ~3,500 行代码的超轻量级 AI Agent 框架

---

## 📋 目录

1. [整体架构设计](#1-整体架构设计)
2. [核心算法与实现细节](#2-核心算法与实现细节)
3. [技术深度分析](#3-技术深度分析)
4. [设计思考与trade-offs](#4-设计思考与trade-offs)
5. [常见面试问题](#5-常见面试问题)
6. [项目特色亮点](#6-项目特色亮点)

---

## 1. 整体架构设计

### 1.1 系统架构图

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              nanobot Architecture                            │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐    ┌─────────────┐ │
│  │  Telegram   │    │   Discord   │    │  WhatsApp   │    │   Feishu    │ │
│  │   Channel   │    │   Channel   │    │   Channel   │    │   Channel   │ │
│  └──────┬──────┘    └──────┬──────┘    └──────┬──────┘    └──────┬──────┘ │
│         │                  │                  │                  │        │
│         └──────────────────┴────────┬─────────┴──────────────────┘        │
│                                      │                                      │
│                                      ▼                                      │
│                         ┌─────────────────────┐                           │
│                         │     Message Bus      │                           │
│                         │   (Async Queue)      │                           │
│                         └──────────┬──────────┘                           │
│                                    │                                       │
│                                    ▼                                       │
│  ┌──────────────────────────────────────────────────────────────────────┐  │
│  │                         Agent Loop                                   │  │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐              │  │
│  │  │   Context    │─▶│     LLM      │─▶│    Tool      │              │  │
│  │  │   Builder    │  │   Provider   │  │   Executor   │              │  │
│  │  └──────────────┘  └──────────────┘  └──────────────┘              │  │
│  │         │                                    │                     │  │
│  │         ▼                                    ▼                     │  │
│  │  ┌──────────────────────────────────────────────────────────┐      │  │
│  │  │                    Tool Registry                         │      │  │
│  │  │  exec | read_file | write_file | web_search | spawn    │      │  │
│  │  └──────────────────────────────────────────────────────────┘      │  │
│  └──────────────────────────────────────────────────────────────────────┘  │
│                                    │                                       │
│         ┌──────────────────────────┼──────────────────────────┐          │
│         ▼                          ▼                          ▼          │
│  ┌─────────────┐          ┌─────────────┐          ┌─────────────┐    │
│  │   Memory    │          │   Session    │          │  Subagent   │    │
│  │   Store     │          │   Manager    │          │  Manager    │    │
│  └─────────────┘          └─────────────┘          └─────────────┘    │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 1.2 核心设计模式

#### 1.2.1 消息总线模式 (Message Bus)

```python
# bus/queue.py - 核心实现
class MessageBus:
    """Async message bus that decouples chat channels from the agent core."""
    
    def __init__(self):
        self.inbound: asyncio.Queue[InboundMessage] = asyncio.Queue()
        self.outbound: asyncio.Queue[OutboundMessage] = asyncio.Queue()
        self._outbound_subscribers: dict[str, list[Callable]] = {}
```

**设计意图**:
- 解耦 channels（通信渠道）和 agent core（核心逻辑）
- Channels 只负责发送/接收消息，不需要了解 agent 内部实现
- 支持多 channel 并发，通过 subscriber 模式分发消息

#### 1.2.2 Provider 注册表模式 (Registry Pattern)

```python
# providers/registry.py - Provider 注册表
PROVIDERS: tuple[ProviderSpec, ...] = (
    ProviderSpec(name="openrouter", is_gateway=True, ...),
    ProviderSpec(name="anthropic", keywords=("claude",), ...),
    ProviderSpec(name="deepseek", keywords=("deepseek",), litellm_prefix="deepseek", ...),
    # ... 更多 providers
)

def find_by_model(model: str) -> ProviderSpec | None:
    """通过模型名关键字匹配标准 provider"""
    for spec in PROVIDERS:
        if spec.is_gateway or spec.is_local:
            continue
        if any(kw in model.lower() for kw in spec.keywords):
            return spec
```

**设计意图**:
- 添加新 provider 只需 2 步：添加 `ProviderSpec` + 配置 schema
- 无需修改 if-elif 链
- 支持自动检测（API key 前缀、URL 关键字）

#### 1.2.3 工具注册模式 (Tool Registry)

```python
# agent/tools/registry.py
class ToolRegistry:
    """Registry for agent tools - allows dynamic registration and execution."""
    
    def register(self, tool: Tool) -> None:
        self._tools[tool.name] = tool
    
    async def execute(self, name: str, params: dict) -> str:
        tool = self._tools.get(name)
        errors = tool.validate_params(params)
        return await tool.execute(**params)
```

---

## 2. 核心算法与实现细节

### 2.1 ReAct Agent Loop（推理-行动循环）

```python
# agent/loop.py - 核心循环
async def _run_agent_loop(self, initial_messages: list[dict]) -> tuple[str | None, list[str]]:
    messages = initial_messages
    iteration = 0
    
    while iteration < self.max_iterations:
        iteration += 1
        
        # 1. 调用 LLM
        response = await self.provider.chat(
            messages=messages,
            tools=self.tools.get_definitions(),
            model=self.model,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
        )
        
        # 2. 如果有 tool calls，执行工具
        if response.has_tool_calls:
            for tool_call in response.tool_calls:
                result = await self.tools.execute(tool_call.name, tool_call.arguments)
                messages = self.context.add_tool_result(messages, tool_call.id, tool_call.name, result)
            # 注入反思步骤
            messages.append({"role": "user", "content": "Reflect on the results and decide next steps."})
        else:
            # 3. 没有 tool calls，返回最终响应
            final_content = response.content
            break
    
    return final_content, tools_used
```

**算法流程**:
```
User Message
     │
     ▼
┌─────────────┐
│ Build Context│ ← History + Memory + Skills
└──────┬──────┘
       │
       ▼
┌─────────────┐
│  Call LLM   │ ◀─── Tools Definition
└──────┬──────┘
       │
       ▼
   Has Tools? ──No──▶ Return Response
       │
      Yes
       │
       ▼
┌─────────────────────┐
│ Execute Each Tool   │
│ + Add Results to    │
│   Message Context   │
└──────────┬──────────┘
           │
           ▼
      "Reflect on the 
       results and 
       decide next steps"
           │
           ▼
    (Loop back to LLM)
```

**关键设计点**:
- **反思步骤**: 每次工具执行后注入 "Reflect on the results" 提示
- **最大迭代次数**: 防止无限循环 (默认 20)
- **工具调用追踪**: 记录所有使用的工具

### 2.2 工具执行与验证

```python
# agent/tools/base.py - 工具基类
class Tool(ABC):
    @property
    @abstractmethod
    def name(self) -> str: pass
    
    @property
    @abstractmethod
    def description(self) -> str: pass
    
    @property
    @abstractmethod
    def parameters(self) -> dict: pass  # JSON Schema
    
    @abstractmethod
    async def execute(self, **kwargs) -> str: pass
    
    def validate_params(self, params: dict) -> list[str]:
        """验证参数是否符合 JSON Schema"""
        schema = self.parameters
        return self._validate(params, {**schema, "type": "object"}, "")
```

#### Shell 工具的安全防护

```python
# agent/tools/shell.py
class ExecTool(Tool):
    deny_patterns = [
        r"\brm\s+-[rf]{1,2}\b",      # rm -r, rm -rf
        r"\bdel\s+/[fq]\b",          # del /f
        r"\b(format|mkfs|diskpart)\b",  # 磁盘操作
        r"\b(shutdown|reboot|poweroff)\b",  # 系统电源
        r":\(\)\s*\{.*\};\s*:",      # fork bomb
    ]
    
    def _guard_command(self, command: str, cwd: str) -> str | None:
        # 1. 危险命令模式匹配
        for pattern in self.deny_patterns:
            if re.search(pattern, command.lower()):
                return "Error: Command blocked"
        
        # 2. 工作目录限制
        if self.restrict_to_workspace:
            if ".." in command:  # 路径穿越检测
                return "Error: Path traversal detected"
        
        # 3. 绝对路径检查
        cwd_path = Path(cwd).resolve()
        # ... 检查是否在允许目录内
```

### 2.3 记忆系统 - 两层存储

```python
# agent/memory.py
class MemoryStore:
    """Two-layer memory: MEMORY.md (long-term) + HISTORY.md (grep-searchable)"""
    
    def __init__(self, workspace: Path):
        self.memory_file = workspace / "memory" / "MEMORY.md"   # 长期记忆
        self.history_file = workspace / "memory" / "HISTORY.md" # 可搜索历史
```

#### 记忆整合过程

```python
# agent/loop.py - 记忆整合
async def _consolidate_memory(self, session, archive_all: bool = False):
    """将旧消息整合到 MEMORY.md + HISTORY.md"""
    
    # 1. 构建对话文本
    lines = []
    for m in old_messages:
        tools = f" [tools: {', '.join(m['tools_used'])}]" if m.get("tools_used") else ""
        lines.append(f"[{m.get('timestamp')[:16]}] {m['role'].upper()}{tools}: {m['content']}")
    conversation = "\n".join(lines)
    
    # 2. 调用 LLM 进行摘要
    prompt = f"""You are a memory consolidation agent. Process this conversation and 
return a JSON object with exactly two keys:
1. "history_entry": A paragraph summarizing key events/decisions/topics.
2. "memory_update": Updated long-term memory content.

Current Memory: {current_memory}
Conversation: {conversation}
"""
    
    response = await self.provider.chat(messages=[...], model=self.model)
    result = json.loads(response.content)
    
    # 3. 写入记忆文件
    if entry := result.get("history_entry"):
        memory.append_history(entry)
    if update := result.get("memory_update"):
        memory.write_long_term(update)
```

### 2.4 Subagent 后台任务

```python
# agent/subagent.py
class SubagentManager:
    async def spawn(self, task: str, label: str, origin_channel: str, origin_chat_id: str):
        """Spawn a subagent for background task execution"""
        
        task_id = str(uuid.uuid4())[:8]
        
        # 创建后台任务
        bg_task = asyncio.create_task(
            self._run_subagent(task_id, task, label, origin)
        )
        
        # 完成后通知主 agent
        await self._announce_result(task_id, label, task, result, origin, "ok")
```

**Subagent 与主 Agent 的区别**:
- 有限迭代次数 (15 vs 20)
- 无 message tool（不能直接发消息给用户）
- 无 spawn tool（不能嵌套 spawn）
- 专注于单一任务

### 2.5 渐进式技能加载

```python
# agent/skills.py
class SkillsLoader:
    def build_skills_summary(self) -> str:
        """构建技能摘要 - 只显示名称和描述"""
        
        lines = ["<skills>"]
        for s in self.list_skills():
            lines.append(f'  <skill available="{available}">')
            lines.append(f'    <name>{name}</name>')
            lines.append(f'    <description>{desc}</description>')
            lines.append(f'    <location>{path}</location>')
            lines.append(f'  </skill>')
        lines.append("</skills>')
        
        return "\n".join(lines)
```

**加载策略**:
1. `always=true` 的技能：直接加载完整内容
2. 其他技能：只加载摘要（XML 格式）
3. 实际使用时：agent 用 read_file 工具读取完整内容

---

## 3. 技术深度分析

### 3.1 异步架构

```python
# 核心异步模式
class AgentLoop:
    async def run(self) -> None:
        while self._running:
            try:
                msg = await asyncio.wait_for(
                    self.bus.consume_inbound(),
                    timeout=1.0  # 非阻塞等待
                )
                response = await self._process_message(msg)
                await self.bus.publish_outbound(response)
            except asyncio.TimeoutError:
                continue
```

**为什么用 asyncio**:
- 单线程事件循环处理多 channel 并发
- 避免阻塞：工具执行（subprocess）、网络请求都是 async
- 简洁的并发模型（vs 线程池）

### 3.2 LiteLLM 集成

```python
# providers/litellm_provider.py
class LiteLLMProvider(LLMProvider):
    async def chat(self, messages, tools=None, model=None, ...):
        # 统一接口调用不同 LLM
        response = await litellm.acompletion(
            model=model,
            messages=messages,
            tools=tools,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        
        # 统一响应格式
        return LLMResponse(
            content=response.choices[0].message.content,
            tool_calls=[...],  # 转换为统一格式
            usage=response.usage.__dict__,
        )
```

**LiteLLM 的作用**:
- 统一 API 接口（OpenAI 格式）
- 自动 model prefixing（`claude-3` → `anthropic/claude-3`）
- 重试机制、熔断、日志

### 3.3 会话管理

```python
# session/manager.py
@dataclass
class Session:
    key: str  # channel:chat_id
    messages: list[dict]  # 对话历史
    last_consolidated: int = 0  # 已整合的消息数
    
    def get_history(self, max_messages: int = 500) -> list[dict]:
        """获取最近 N 条消息（LLM 格式）"""
        return [{"role": m["role"], "content": m["content"]} 
                for m in self.messages[-max_messages:]]
```

**会话存储格式** (JSONL):
```json
{"_type": "metadata", "created_at": "2026-02-15T10:00:00", "last_consolidated": 0}
{"role": "user", "content": "Hello", "timestamp": "2026-02-15T10:00:01"}
{"role": "assistant", "content": "Hi!", "timestamp": "2026-02-15T10:00:02", "tools_used": ["web_search"]}
```

### 3.4 多 Channel 支持

| Channel | 协议 | 关键实现 |
|---------|------|----------|
| Telegram | Bot API (HTTP) | `aiogram` 库 |
| Discord | Gateway (WebSocket) | `discord.py` |
| WhatsApp | WebSocket Bridge | 外部 bridge 服务 |
| Feishu | WebSocket Long Connection | 自定义实现 |
| Slack | Socket Mode | `socketio` |
| Email | IMAP + SMTP | `imaplib` + `smtplib` |

---

## 4. 设计思考与 Trade-offs

### 4.1 为什么选择 ~3500 行代码？

**设计目标**: Research-Ready（可研究、易修改）

| 指标 | nanobot | AutoGPT | LangChain |
|------|---------|----------|-----------|
| 代码行数 | ~3,500 | 430,000+ | 200,000+ |
| 依赖数 | 少 | 多 | 多 |
| 学习曲线 | 陡峭 → 平缓 | 平坦但长 | 平坦但长 |

**Trade-off**:
- ✅ 易于理解整体架构
- ✅ 易于修改和扩展
- ❌ 功能相对有限
- ❌ 需要自行实现高级特性

### 4.2 记忆系统设计

**方案 A: 向量数据库** (Chroma, Pinecone)
- 优点:语义搜索、支持长文本
- 缺点:需要额外服务、复杂度高

**方案 B: 文件 + Grep** (nanobot 当前方案)
- 优点:简单、无额外依赖、精确匹配
- 缺点:不支持语义搜索

**选择 B 的理由**: 轻量级定位，简单可靠

### 4.3 Provider 检测策略

```python
# 优先级
1. provider_name (直接配置) → 最高优先级
2. api_key prefix (sk-or- → OpenRouter)
3. api_base keyword (aihubmix → AiHubMix)
4. model keywords (claude → Anthropic) → 最低
```

**Trade-off**:
- 显式配置优先于自动检测
- 但自动检测方便快速原型

### 4.4 安全设计

```python
# 工具执行安全
1. 危险命令黑名单
2. 工作目录限制 (restrict_to_workspace)
3. 超时控制 (默认 60s)
4. 输出截断 (最大 10000 字符)
5. 参数 JSON Schema 验证
```

---

## 5. 常见面试问题

### 5.1 基础概念类

**Q1: nanobot 是什么？和 LangChain/AutoGPT 有什么区别？**

> nanobot 是一个超轻量级（~3,500行）的个人 AI 助手框架。与 LangChain/AutoGPT 的区别：
> - **代码量**: 3,500 vs 200,000+ / 430,000+
> - **设计目标**: 可研究性 vs 功能丰富
> - **架构**: 简洁的单文件循环 vs 模块化复杂架构

**Q2: 描述一下 Agent Loop 的工作流程？**

> 1. 接收用户消息
> 2. 构建 Context：历史消息 + 记忆 + 技能
> 3. 调用 LLM（携带工具定义）
> 4. 如果 LLM 返回 tool calls，执行工具并返回结果
> 5. 重复步骤 3-4 直到没有 tool calls
> 6. 返回最终响应

**Q3: 工具是如何注册和执行的？**

> - 继承 `Tool` 抽象类，实现 `name`, `description`, `parameters`, `execute`
> - 注册到 `ToolRegistry`
> - 执行时通过 JSON Schema 验证参数
> - 异步执行并返回字符串结果

### 5.2 进阶深度类

**Q4: 记忆整合是如何工作的？为什么选择文件而非向量数据库？**

> 记忆整合流程：
> 1. 当会话消息超过 memory_window (50) 条时触发
> 2. 将旧消息格式化为文本
> 3. 调用 LLM 生成摘要（history_entry）和长期记忆更新（memory_update）
> 4. 写入 MEMORY.md 和 HISTORY.md
>
> 选择文件而非向量数据库的原因：
> - 轻量级定位：无需额外服务
> - 精确匹配：grep 支持精确搜索
> - 简单可靠：避免向量检索的复杂性

**Q5: Subagent 和主 Agent 有什么区别？为什么需要这个设计？**

> 区别：
> - 迭代次数：15 vs 20
> - 可用工具：无 message/spawn tool
> - 用途：后台任务处理
>
> 为什么需要：
> - 解耦耗时任务和主对话
> - 避免阻塞用户交互
> - 结果通过 message bus 回调

**Q6: 如何支持多个 LLM Provider？**

> 使用 Provider 注册表模式：
> 1. 定义 `ProviderSpec` 数据类，包含 provider 元信息
> 2. 在 `PROVIDERS` 元组中注册所有 provider
> 3. 通过 `find_by_model()` / `find_gateway()` 自动检测
> 4. 使用 LiteLLM 统一 API 调用

### 5.3 系统设计类

**Q7: 如果要添加一个新的 Chat Channel（如钉钉），需要修改哪些代码？**

> 1. 在 `channels/` 目录创建新 channel 文件（如 `dingtalk.py`）
> 2. 继承 `Channel` 基类，实现消息收发逻辑
> 3. 在 `config/schema.py` 添加 `DingTalkConfig`
> 4. 在 `channels/manager.py` 注册新 channel
> 5. 配置文件中启用

**Q8: 如何保证工具执行的安全性？**

> 多层防护：
> 1. **参数验证**: JSON Schema 验证
> 2. **危险命令检测**: 正则黑名单（rm -rf, fork bomb 等）
> 3. **目录限制**: `restrict_to_workspace` 防止路径穿越
> 4. **超时控制**: 默认 60 秒
> 5. **输出截断**: 最大 10000 字符

**Q9: 系统的并发模型是什么？**

> asyncio 单线程事件循环：
> - 消息队列：asyncio.Queue
> - 工具执行：async/await
> - Channel 通信：异步（WebSocket/HTTP）
> - 优势：避免 GIL 限制，无需线程同步

---

## 6. 项目特色亮点

### 6.1 可量化亮点

| 指标 | 数值 |
|------|------|
| 核心代码行数 | ~3,500 |
| 相比 AutoGPT 缩小比例 | 99% |
| 支持的 Channel 数 | 9+ |
| 支持的 LLM Provider 数 | 12+ |

### 6.2 技术亮点

1. **Provider 注册表**: 添加新 LLM 只需 2 步
2. **渐进式技能加载**: 避免上下文爆炸
3. **两层记忆系统**: MEMORY.md + HISTORY.md
4. **Subagent 后台任务**: 非阻塞任务执行
5. **异步架构**: 高效处理并发

### 6.3 代码亮点

```python
# 简洁的 Agent Loop（核心逻辑）
while iteration < self.max_iterations:
    response = await self.provider.chat(messages=messages, tools=self.tools.get_definitions(), ...)
    if response.has_tool_calls:
        for tool_call in response.tool_calls:
            result = await self.tools.execute(tool_call.name, tool_call.arguments)
            messages = self.context.add_tool_result(messages, ...)
    else:
        return response.content

# 优雅的 Provider 检测
def find_gateway(provider_name=None, api_key=None, api_base=None):
    # 1. Direct match by config key
    # 2. Auto-detect by api_key prefix
    # 3. Auto-detect by api_base keyword
```

---

## 📚 参考资料

- 项目仓库: https://github.com/HKUDS/nanobot
- 核心文件:
  - `agent/loop.py` - Agent 主循环
  - `agent/memory.py` - 记忆系统
  - `agent/tools/` - 工具系统
  - `providers/registry.py` - Provider 注册表

---

*本文档基于 nanobot v0.1.3 版本生成*
