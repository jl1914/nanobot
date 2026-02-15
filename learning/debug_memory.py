#!/usr/bin/env python3
"""
Memory System Visualizer - 记忆系统可视化

这个脚本演示了 nanobot 的两层记忆系统工作原理：
- MEMORY.md: 长期记忆（用户偏好、事实等）
- HISTORY.md: 可搜索历史（grep 友好）

运行方式:
    python learning/debug_memory.py
"""

import json
from datetime import datetime
from pathlib import Path
from dataclasses import dataclass, field


# ============================================================
# 模拟实现
# ============================================================


@dataclass
class Message:
    role: str
    content: str
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    tools_used: list = field(default_factory=list)


class MemoryStoreSimulator:
    """模拟记忆存储"""

    def __init__(self):
        self.memory_file = "memory/MEMORY.md"
        self.history_file = "memory/HISTORY.md"
        self._memory_content = """# User Preferences
- User is a software developer
- Prefers Python over JavaScript
- Located in Hong Kong

# Projects
- Working on an AI agent project called nanobot

# Tools
- Familiar with: git, docker, python, linux
"""
        self._history_content = """[2026-02-10 14:30] USER: Help me with the nanobot project
[2026-02-10 14:31] ASSISTANT: Sure, what do you need help with? [tools: read_file]
[2026-02-10 14:32] USER: I want to add a new feature
[2026-02-10 14:35] ASSISTANT: Let me check the current architecture first. [tools: exec, read_file]
"""

    def read_long_term(self) -> str:
        return self._memory_content

    def write_long_term(self, content: str) -> None:
        self._memory_content = content
        print(f"\n📝 更新长期记忆 (MEMORY.md):")
        print("-" * 40)
        print(content[:500] + "..." if len(content) > 500 else content)

    def append_history(self, entry: str) -> None:
        self._history_content += entry + "\n\n"
        print(f"\n📜 添加历史记录 (HISTORY.md):")
        print("-" * 40)
        print(entry)

    def display(self):
        print("\n" + "=" * 60)
        print("🧠 记忆系统当前状态")
        print("=" * 60)

        print("\n📄 MEMORY.md (长期记忆 - 用户偏好、事实):")
        print("-" * 40)
        print(self._memory_content)

        print("\n📜 HISTORY.md (可搜索历史):")
        print("-" * 40)
        print(self._history_content)


class MemoryConsolidator:
    """记忆整合器 - 演示整合过程"""

    def __init__(self, provider=None):
        self.provider = provider

    async def consolidate(self, messages: list[Message], memory: MemoryStoreSimulator):
        """执行记忆整合"""

        print("\n" + "=" * 60)
        print("🔄 记忆整合流程")
        print("=" * 60)

        # Step 1: 检查是否需要整合
        memory_window = 50
        if len(messages) <= memory_window:
            print(f"消息数量 ({len(messages)}) <= memory_window ({memory_window})，跳过整合")
            return

        print(f"\n✅ 需要整合: {len(messages)} 条消息")

        # Step 2: 构建对话文本
        print("\n📋 Step 1: 构建对话文本")
        print("-" * 40)

        lines = []
        for m in messages[-memory_window:]:
            tools = f" [tools: {', '.join(m.tools_used)}]" if m.tools_used else ""
            line = f"[{m.timestamp[:16]}] {m.role.upper()}{tools}: {m.content[:50]}..."
            lines.append(line)

        conversation = "\n".join(lines)
        print(conversation[:500] + "..." if len(conversation) > 500 else conversation)

        # Step 3: 模拟 LLM 摘要
        print("\n🧠 Step 2: 调用 LLM 生成摘要")
        print("-" * 40)

        current_memory = memory.read_long_term()

        prompt = f"""当前记忆: {current_memory}
        
对话内容: {conversation}

请生成 JSON:
{{
    "history_entry": "一条摘要",
    "memory_update": "更新后的记忆"
}}"""

        print("提示词:")
        print(prompt[:300] + "...")

        # 模拟 LLM 响应
        history_entry = "[2026-02-15 10:30] Discussed nanobot project with user. User is interested in agent architecture and wants to add new features. Explored codebase structure."

        memory_update = (
            current_memory
            + "\n# Recent Discussion\n- User wants to add new features to nanobot\n- Discussed agent architecture in detail\n- User interested in tool system and memory system"
        )

        # Step 4: 写入记忆
        print("\n💾 Step 3: 写入记忆")
        print("-" * 40)

        memory.append_history(history_entry)
        memory.write_long_term(memory_update)

        print("\n✅ 记忆整合完成!")


async def main():
    print("=" * 70)
    print("🧪 nanobot 记忆系统演示")
    print("=" * 70)

    # 创建模拟记忆存储
    memory = MemoryStoreSimulator()

    # 模拟一些对话消息
    messages = [
        Message("user", "Hi, I'm working on a new AI project!"),
        Message("assistant", "That's great! What's it about?", tools_used=["web_search"]),
        Message("user", "It's called nanobot - an ultra-lightweight agent"),
        Message(
            "assistant",
            "Interesting! Can you tell me more about the architecture?",
            tools_used=["read_file"],
        ),
        Message("user", "Sure, let me show you the structure"),
        Message(
            "assistant",
            "I see, it uses a simple loop pattern with tool execution",
            tools_used=["exec"],
        ),
        Message("user", "Yes! And I'm planning to add multi-modal support"),
        Message(
            "assistant",
            "That sounds ambitious! What approach are you considering?",
            tools_used=["web_search"],
        ),
    ]

    # 显示初始状态
    memory.display()

    # 执行整合（模拟超过 memory_window 的情况）
    consolidator = MemoryConsolidator()
    await consolidator.consolidate(messages, memory)

    # 显示最终状态
    print("\n" + "=" * 70)
    print("📊 整合后的记忆状态")
    print("=" * 70)
    memory.display()

    print("\n" + "=" * 70)
    print("💡 设计要点")
    print("=" * 70)
    print("""
1. 两层记忆设计:
   - MEMORY.md: 结构化长期记忆（用户偏好、事实）
   - HISTORY.md: 线性历史记录（grep 可搜索）

2. 整合触发条件:
   - 当消息数量超过 memory_window (默认 50)

3. 整合过程:
   - 调用 LLM 生成摘要
   - history_entry → HISTORY.md
   - memory_update → MEMORY.md

4. 为什么选择文件而非向量数据库?
   - 轻量级定位
   - 精确匹配（grep）
   - 无额外依赖
    """)


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())
