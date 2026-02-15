#!/usr/bin/env python3
"""
Agent Loop Tracer - 追踪 Agent 执行流程

这个脚本演示了 nanobot 的核心 Agent Loop 执行流程，
帮助理解 ReAct 模式的工作原理。

运行方式:
    python learning/debug_agent_loop.py
"""

import asyncio
import json
from dataclasses import dataclass, field
from typing import Any


# ============================================================
# 模拟实现（基于 nanobot 核心逻辑简化）
# ============================================================


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict


@dataclass
class LLMResponse:
    content: str | None
    tool_calls: list[ToolCall] = field(default_factory=list)
    has_tool_calls: bool = False


class MockLLMProvider:
    """模拟 LLM Provider - 用于演示"""

    def __init__(self):
        self.call_count = 0

    async def chat(self, messages: list[dict], tools: list[dict] = None, **kwargs) -> LLMResponse:
        self.call_count += 1

        # 打印当前消息状态
        print(f"\n{'=' * 60}")
        print(f"📞 LLM 调用 #{self.call_count}")
        print(f"{'=' * 60}")

        # 显示最后一条消息
        last_msg = messages[-1] if messages else {}
        role = last_msg.get("role", "unknown")
        content = last_msg.get("content", "")[:100]

        print(f"📥 最后消息: [{role}] {content}...")

        # 检查是否有 tool 结果
        tool_results = [m for m in messages if m.get("role") == "tool"]
        if tool_results:
            print(f"\n🔧 工具执行结果 ({len(tool_results)} 个):")
            for tr in tool_results:
                name = tr.get("name", "?")
                result = tr.get("content", "")[:80]
                print(f"   - {name}: {result}...")

        # 模拟 ReAct 行为
        if self.call_count == 1:
            # 第一次调用：返回 tool call（模拟需要搜索网页）
            print(f"\n🔧 返回工具调用: web_search")
            return LLMResponse(
                content=None,
                tool_calls=[
                    ToolCall(
                        id="call_1",
                        name="web_search",
                        arguments={"query": "nanobot agent framework"},
                    )
                ],
                has_tool_calls=True,
            )
        elif self.call_count == 2:
            # 第二次调用：基于搜索结果返回另一个 tool call（模拟需要获取网页内容）
            print(f"\n🔧 返回工具调用: web_fetch")
            return LLMResponse(
                content=None,
                tool_calls=[
                    ToolCall(
                        id="call_2",
                        name="web_fetch",
                        arguments={"url": "https://github.com/HKUDS/nanobot"},
                    )
                ],
                has_tool_calls=True,
            )
        else:
            # 第三次调用：返回最终响应
            print(f"\n✅ 返回最终响应")
            return LLMResponse(
                content="Based on my research, nanobot is an ultra-lightweight AI agent framework with ~3,500 lines of code...",
                has_tool_calls=False,
            )


class MockToolRegistry:
    """模拟工具注册表"""

    def __init__(self):
        self.tools = {
            "web_search": self._web_search,
            "web_fetch": self._web_fetch,
            "read_file": self._read_file,
            "exec": self._exec,
        }

    def get_definitions(self) -> list[dict]:
        """返回工具定义（JSON Schema 格式）"""
        return [
            {
                "function": {
                    "name": "web_search",
                    "description": "Search the web",
                    "parameters": {"type": "object", "properties": {"query": {"type": "string"}}},
                }
            },
            {
                "function": {
                    "name": "web_fetch",
                    "description": "Fetch a web page",
                    "parameters": {"type": "object", "properties": {"url": {"type": "string"}}},
                }
            },
            {
                "function": {
                    "name": "read_file",
                    "description": "Read a file",
                    "parameters": {"type": "object", "properties": {"path": {"type": "string"}}},
                }
            },
            {
                "function": {
                    "name": "exec",
                    "description": "Execute shell command",
                    "parameters": {"type": "object", "properties": {"command": {"type": "string"}}},
                }
            },
        ]

    async def execute(self, name: str, arguments: dict) -> str:
        print(f"\n⚡ 执行工具: {name}")
        print(f"   参数: {arguments}")

        if name in self.tools:
            result = await self.tools[name](arguments)
            print(f"   结果: {result[:100]}..." if len(result) > 100 else f"   结果: {result}")
            return result

        return f"Error: Unknown tool {name}"

    async def _web_search(self, args: dict) -> str:
        await asyncio.sleep(0.1)  # 模拟网络延迟
        return f"Found 42 results for: {args.get('query', '')}"

    async def _web_fetch(self, args: dict) -> str:
        await asyncio.sleep(0.1)
        return "nanobot is an ultra-lightweight AI assistant..."

    async def _read_file(self, args: dict) -> str:
        return f"Content of file: {args.get('path', '')}"

    async def _exec(self, args: dict) -> str:
        return f"Executed: {args.get('command', '')}"


class AgentLoop:
    """简化的 Agent Loop - 演示核心流程"""

    def __init__(self, provider: MockLLMProvider, tools: MockToolRegistry):
        self.provider = provider
        self.tools = tools
        self.max_iterations = 20

    async def run(self, user_message: str):
        """运行 Agent Loop"""
        print(f"\n🚀 开始处理用户消息: {user_message}")

        # 构建初始消息
        messages = [
            {"role": "system", "content": "You are a helpful AI assistant."},
            {"role": "user", "content": user_message},
        ]

        iteration = 0
        final_content = None

        while iteration < self.max_iterations:
            iteration += 1
            print(f"\n🔄 ====== 迭代 {iteration} ======")

            # 1. 调用 LLM
            response = await self.provider.chat(
                messages=messages, tools=self.tools.get_definitions()
            )

            # 2. 如果有工具调用，执行工具
            if response.has_tool_calls:
                for tool_call in response.tool_calls:
                    # 添加 assistant 消息（包含 tool calls）
                    messages.append(
                        {
                            "role": "assistant",
                            "content": response.content or "",
                            "tool_calls": [
                                {
                                    "id": tool_call.id,
                                    "type": "function",
                                    "function": {
                                        "name": tool_call.name,
                                        "arguments": json.dumps(tool_call.arguments),
                                    },
                                }
                            ],
                        }
                    )

                    # 执行工具
                    result = await self.tools.execute(tool_call.name, tool_call.arguments)

                    # 添加 tool result 消息
                    messages.append(
                        {
                            "role": "tool",
                            "tool_call_id": tool_call.id,
                            "name": tool_call.name,
                            "content": result,
                        }
                    )

                # 注入反思步骤
                messages.append(
                    {"role": "user", "content": "Reflect on the results and decide next steps."}
                )
            else:
                # 3. 没有工具调用，返回最终响应
                final_content = response.content
                print(f"\n🎉 循环结束！共迭代 {iteration} 次")
                break

        return final_content


async def main():
    """主函数"""
    print("=" * 70)
    print("🧪 nanobot Agent Loop 追踪演示")
    print("=" * 70)

    # 创建模拟的 Provider 和 Tools
    provider = MockLLMProvider()
    tools = MockToolRegistry()

    # 创建 Agent Loop
    agent = AgentLoop(provider, tools)

    # 运行
    result = await agent.run("What is nanobot? Tell me about it.")

    print("\n" + "=" * 70)
    print("📤 最终响应:")
    print("=" * 70)
    print(result)


if __name__ == "__main__":
    asyncio.run(main())
