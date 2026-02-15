# nanobot 面试快速参考

> 快速回顾核心概念

---

## 核心架构

```
Channel → MessageBus → AgentLoop → ToolRegistry → Tools
                      ↓
                 ContextBuilder
                      ↓
              (History + Memory + Skills)
```

## Agent Loop (ReAct)

```python
while iteration < max_iterations:
    response = await llm.chat(messages, tools)
    if response.has_tool_calls:
        for tool_call in response.tool_calls:
            result = await tools.execute(tool_call.name, args)
            messages.add_tool_result(result)
        messages.add("Reflect on the results...")
    else:
        return response.content
```

## 工具系统

- **基类**: `Tool` (ABC)
- **注册表**: `ToolRegistry`
- **验证**: JSON Schema
- **安全**: 黑名单 + 工作目录限制

## 记忆系统

- **MEMORY.md**: 长期记忆 (用户偏好)
- **HISTORY.md**: 可搜索历史
- **整合触发**: 消息数 > memory_window (50)

## Provider 检测优先级

1. 配置名 (`provider_name`)
2. API key 前缀 (`sk-or-` → OpenRouter)
3. URL 关键字 (`aihubmix` → AiHubMix)
4. 模型名关键字 (`claude` → Anthropic)

## Subagent

- 迭代次数: 15 (vs 主 Agent 20)
- 无 message/spawn tool
- 结果通过 message bus 回调

## 代码统计

- 核心代码: ~3,500 行
- 相比 AutoGPT: 缩小 99%

## 面试亮点

1. **轻量级**: 3,500 行 vs 430,000+
2. **可扩展**: Provider/Tool 注册表模式
3. **安全**: 多层防护机制
4. **异步**: asyncio 高效并发

---

## 常见问题速答

| 问题 | 核心答案 |
|------|----------|
| nanobot 是什么? | 超轻量级 AI Agent 框架，~3,500 行代码 |
| Agent Loop 流程? | Build Context → Call LLM → Execute Tools → Loop |
| 记忆如何工作? | 两层存储: MEMORY.md + HISTORY.md |
| 如何支持新 LLM? | 添加 ProviderSpec + 配置字段 (2 步) |
| 安全如何保证? | 黑名单 + 目录限制 + 参数验证 |
| 为什么不用向量数据库? | 轻量级定位，grep 足够 |
