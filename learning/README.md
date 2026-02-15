# nanobot 面试准备学习资料

> 基于 nanobot 项目的 AI Agent 框架面试准备指南

## 📁 目录结构

```
learning/
├── interview_preparation.md   # 完整的面试准备文档
├── quick_reference.md         # 快速参考 Cheat Sheet
├── debug_agent_loop.py        # Agent Loop 追踪演示
├── debug_memory.py            # 记忆系统演示
├── debug_tools.py             # 工具系统演示
└── debug_providers.py         # Provider 系统演示
```

## 🚀 快速开始

### 1. 阅读核心文档

建议按顺序阅读：

1. **interview_preparation.md** - 完整的面试准备文档（推荐先读）
2. **quick_reference.md** - 面试前快速回顾

### 2. 运行演示脚本

```bash
# Agent Loop 流程演示
cd /home/jil/code/nanobot
python learning/debug_agent_loop.py

# 记忆系统演示
python learning/debug_memory.py

# 工具系统演示
python learning/debug_tools.py

# Provider 系统演示
python learning/debug_providers.py
```

## 📚 核心概念

| 概念 | 文件位置 | 面试重点 |
|------|----------|----------|
| Agent Loop | `agent/loop.py` | ReAct 模式、迭代流程 |
| 工具系统 | `agent/tools/` | Tool ABC、Registry、安全 |
| 记忆系统 | `agent/memory.py` | 两层存储、整合流程 |
| Provider | `providers/registry.py` | 注册表模式、自动检测 |
| Subagent | `agent/subagent.py` | 后台任务、生命周期 |

## 🎯 面试问题分类

### 基础概念 (必问)
- nanobot 是什么？和 LangChain/AutoGPT 有什么区别？
- 描述 Agent Loop 的工作流程
- 工具是如何注册和执行的？

### 进阶深度 (加分项)
- 记忆整合是如何工作的？为什么选择文件而非向量数据库？
- Subagent 和主 Agent 有什么区别？
- 如何支持多个 LLM Provider？

### 系统设计 (高阶)
- 如果要添加新的 Chat Channel，需要修改哪些代码？
- 如何保证工具执行的安全性？
- 系统的并发模型是什么？

## 💡 面试亮点

在面试中可以强调：

1. **代码量**: 3,500 行 vs AutoGPT 430,000+ (99% 缩小)
2. **设计模式**: Provider 注册表、Tool 注册表、Message Bus
3. **安全性**: 多层防护 (黑名单、目录限制、参数验证)
4. **异步架构**: asyncio 高效处理并发

## 🔗 相关资源

- 项目仓库: https://github.com/HKUDS/nanobot
- 核心文件:
  - `agent/loop.py` - Agent 主循环
  - `agent/memory.py` - 记忆系统
  - `agent/tools/` - 工具系统
  - `providers/registry.py` - Provider 注册表

---

**提示**: 面试前建议运行所有演示脚本，确保理解每个核心模块的工作原理。
