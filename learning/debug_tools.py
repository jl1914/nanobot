#!/usr/bin/env python3
"""
Tool System Demo - 工具系统演示

这个脚本演示了 nanobot 工具系统的核心概念：
- 工具基类 (Tool ABC)
- 工具注册表 (ToolRegistry)
- 参数验证 (JSON Schema)
- 安全防护 (Shell 命令)

运行方式:
    python learning/debug_tools.py
"""

import asyncio
import json
import re
from abc import ABC, abstractmethod
from typing import Any


# ============================================================
# 核心组件实现
# ============================================================


class Tool(ABC):
    """工具基类"""

    _TYPE_MAP = {
        "string": str,
        "integer": int,
        "number": (int, float),
        "boolean": bool,
        "array": list,
        "object": dict,
    }

    @property
    @abstractmethod
    def name(self) -> str:
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        pass

    @property
    @abstractmethod
    def parameters(self) -> dict:
        pass

    @abstractmethod
    async def execute(self, **kwargs) -> str:
        pass

    def validate_params(self, params: dict) -> list[str]:
        """验证参数是否符合 JSON Schema"""
        schema = self.parameters
        if schema.get("type") != "object":
            raise ValueError(f"Schema must be object type")
        return self._validate(params, {**schema, "type": "object"}, "")

    def _validate(self, val: Any, schema: dict, path: str) -> list[str]:
        t = schema.get("type")
        label = path or "parameter"

        if t in self._TYPE_MAP and not isinstance(val, self._TYPE_MAP[t]):
            return [f"{label} should be {t}"]

        errors = []
        if "enum" in schema and val not in schema["enum"]:
            errors.append(f"{label} must be one of {schema['enum']}")
        if t == "string":
            if "minLength" in schema and len(val) < schema["minLength"]:
                errors.append(f"{label} must be at least {schema['minLength']} chars")
            if "maxLength" in schema and len(val) > schema["maxLength"]:
                errors.append(f"{label} must be at most {schema['maxLength']} chars")

        return errors

    def to_schema(self) -> dict:
        """转换为 OpenAI function schema 格式"""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }


class ToolRegistry:
    """工具注册表"""

    def __init__(self):
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        self._tools[tool.name] = tool

    def get_definitions(self) -> list[dict]:
        return [tool.to_schema() for tool in self._tools.values()]

    async def execute(self, name: str, params: dict) -> str:
        tool = self._tools.get(name)
        if not tool:
            return f"Error: Tool '{name}' not found"

        errors = tool.validate_params(params)
        if errors:
            return f"Error: Invalid parameters: " + "; ".join(errors)

        try:
            return await tool.execute(**params)
        except Exception as e:
            return f"Error executing {name}: {str(e)}"


# ============================================================
# 具体工具实现
# ============================================================


class WebSearchTool(Tool):
    """网页搜索工具"""

    @property
    def name(self) -> str:
        return "web_search"

    @property
    def description(self) -> str:
        return "Search the web for information"

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {"query": {"type": "string", "description": "Search query"}},
            "required": ["query"],
        }

    async def execute(self, query: str, **kwargs) -> str:
        print(f"🔍 Searching for: {query}")
        await asyncio.sleep(0.1)  # 模拟网络请求
        return f"Found 42 results for '{query}'"


class ReadFileTool(Tool):
    """文件读取工具"""

    def __init__(self, allowed_dir: str = None):
        self.allowed_dir = allowed_dir

    @property
    def name(self) -> str:
        return "read_file"

    @property
    def description(self) -> str:
        return "Read content from a file"

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {"path": {"type": "string", "description": "File path to read"}},
            "required": ["path"],
        }

    async def execute(self, path: str, **kwargs) -> str:
        print(f"📖 Reading file: {path}")

        # 检查路径安全
        if self.allowed_dir:
            # 简化检查
            if ".." in path or path.startswith("/"):
                return f"Error: Path '{path}' is outside allowed directory"

        return f"Content of {path}:\n\ndef hello():\n    print('Hello, World!')"


class ExecTool(Tool):
    """Shell 命令执行工具 - 带安全防护"""

    DENY_PATTERNS = [
        r"\brm\s+-[rf]{1,2}\b",  # rm -r, rm -rf
        r"\bdel\s+/[fq]\b",  # del /f
        r"\b(format|mkfs|diskpart)\b",  # 磁盘操作
        r"\b(shutdown|reboot)\b",  # 系统电源
        r":\(\)\s*\{.*\};\s*:",  # fork bomb
    ]

    def __init__(self, restrict_to_workspace: bool = False):
        self.restrict_to_workspace = restrict_to_workspace

    @property
    def name(self) -> str:
        return "exec"

    @property
    def description(self) -> str:
        return "Execute a shell command"

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "command": {"type": "string", "description": "Shell command to execute"}
            },
            "required": ["command"],
        }

    async def execute(self, command: str, **kwargs) -> str:
        print(f"⚡ Executing: {command}")

        # 安全检查
        error = self._guard_command(command)
        if error:
            return error

        # 执行命令（模拟）
        await asyncio.sleep(0.1)

        # 检查危险操作
        dangerous = ["rm", "del", "format", "mkfs"]
        if any(d in command.lower() for d in dangerous):
            return f"Error: Dangerous command detected"

        return f"Executed: {command}\n\nOutput: Hello from shell!"

    def _guard_command(self, command: str) -> str | None:
        """检查命令是否安全"""
        cmd_lower = command.lower()

        # 黑名单检查
        for pattern in self.DENY_PATTERNS:
            if re.search(pattern, cmd_lower):
                return f"Error: Command blocked (dangerous pattern: {pattern})"

        # 路径穿越检查
        if self.restrict_to_workspace:
            if ".." in command:
                return "Error: Path traversal detected"

        return None


# ============================================================
# 演示
# ============================================================


async def demo_tool_registration():
    """演示工具注册"""
    print("\n" + "=" * 60)
    print("🧪 演示 1: 工具注册")
    print("=" * 60)

    registry = ToolRegistry()
    registry.register(WebSearchTool())
    registry.register(ReadFileTool(allowed_dir="/workspace"))
    registry.register(ExecTool(restrict_to_workspace=True))

    print("\n📋 注册的工具:")
    for tool in registry.get_definitions():
        print(f"\n  🔧 {tool['function']['name']}")
        print(f"     描述: {tool['function']['description']}")
        print(f"     参数: {json.dumps(tool['function']['parameters'], indent=4)}")


async def demo_tool_execution():
    """演示工具执行"""
    print("\n" + "=" * 60)
    print("🧪 演示 2: 工具执行")
    print("=" * 60)

    registry = ToolRegistry()
    registry.register(WebSearchTool())
    registry.register(ReadFileTool(allowed_dir="/workspace"))
    registry.register(ExecTool(restrict_to_workspace=True))

    # 测试正常执行
    print("\n--- 测试 1: 正常搜索 ---")
    result = await registry.execute("web_search", {"query": "nanobot agent"})
    print(f"结果: {result}")

    # 测试参数验证
    print("\n--- 测试 2: 参数验证失败 ---")
    result = await registry.execute("web_search", {})  # 缺少 required 字段
    print(f"结果: {result}")

    # 测试文件读取
    print("\n--- 测试 3: 文件读取 ---")
    result = await registry.execute("read_file", {"path": "README.md"})
    print(f"结果: {result[:100]}...")

    # 测试安全防护
    print("\n--- 测试 4: 危险命令拦截 ---")
    result = await registry.execute("exec", {"command": "rm -rf /"})
    print(f"结果: {result}")

    print("\n--- 测试 5: 路径穿越拦截 ---")
    result = await registry.execute("exec", {"command": "cat /etc/passwd"})
    print(f"结果: {result}")


async def demo_schema_generation():
    """演示 Schema 生成"""
    print("\n" + "=" * 60)
    print("🧪 演示 3: OpenAI Schema 生成")
    print("=" * 60)

    tool = WebSearchTool()
    schema = tool.to_schema()

    print("\n生成的 OpenAI Function Schema:")
    print(json.dumps(schema, indent=2))


async def main():
    print("=" * 70)
    print("🔧 nanobot 工具系统演示")
    print("=" * 70)

    await demo_tool_registration()
    await demo_tool_execution()
    await demo_schema_generation()

    print("\n" + "=" * 70)
    print("💡 设计要点总结")
    print("=" * 70)
    print("""
1. 工具基类 (Tool ABC):
   - 定义统一的接口: name, description, parameters, execute
   - 使用 JSON Schema 进行参数验证
   - 提供 to_schema() 方法生成 OpenAI 格式

2. 工具注册表 (ToolRegistry):
   - 动态注册/注销工具
   - 统一的 execute 接口
   - 错误处理和参数验证

3. 安全防护 (ExecTool):
   - 危险命令黑名单 (rm -rf, fork bomb 等)
   - 工作目录限制 (restrict_to_workspace)
   - 路径穿越检测
   
4. 设计优势:
   - 解耦: 工具和 Agent Loop 独立
   - 可扩展: 轻松添加新工具
   - 安全: 多层防护机制
    """)


if __name__ == "__main__":
    asyncio.run(main())
