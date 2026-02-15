#!/usr/bin/env python3
"""
Provider System Demo - LLM Provider 系统演示

这个脚本演示了 nanobot 的 Provider 注册表模式，
展示如何通过简单的配置支持多个 LLM Provider。

运行方式:
    python learning/debug_providers.py
"""

import json
from dataclasses import dataclass
from typing import Any


# ============================================================
# Provider 注册表实现
# ============================================================


@dataclass(frozen=True)
class ProviderSpec:
    """Provider 元数据"""

    name: str  # 配置字段名
    keywords: tuple[str, ...]  # 模型名关键字
    env_key: str  # 环境变量
    display_name: str = ""  # 显示名称
    litellm_prefix: str = ""  # LiteLLM 前缀
    skip_prefixes: tuple[str, ...] = ()  # 跳过前缀的模型
    is_gateway: bool = False  # 是否是网关
    is_local: bool = False  # 是否是本地部署
    detect_by_key_prefix: str = ""  # API key 前缀检测
    detect_by_base_keyword: str = ""  # URL 关键字检测

    @property
    def label(self) -> str:
        return self.display_name or self.name.title()


# Provider 注册表
PROVIDERS: tuple[ProviderSpec, ...] = (
    # 网关 (通过 API key/URL 自动检测)
    ProviderSpec(
        name="openrouter",
        keywords=("openrouter",),
        env_key="OPENROUTER_API_KEY",
        display_name="OpenRouter",
        litellm_prefix="openrouter",
        is_gateway=True,
        detect_by_key_prefix="sk-or-",
        detect_by_base_keyword="openrouter",
    ),
    # 标准 providers (通过模型名检测)
    ProviderSpec(
        name="anthropic",
        keywords=("anthropic", "claude"),
        env_key="ANTHROPIC_API_KEY",
        display_name="Anthropic",
        litellm_prefix="",
    ),
    ProviderSpec(
        name="deepseek",
        keywords=("deepseek",),
        env_key="DEEPSEEK_API_KEY",
        display_name="DeepSeek",
        litellm_prefix="deepseek",
        skip_prefixes=("deepseek/",),
    ),
    ProviderSpec(
        name="dashscope",
        keywords=("qwen", "dashscope"),
        env_key="DASHSCOPE_API_KEY",
        display_name="DashScope (Qwen)",
        litellm_prefix="dashscope",
    ),
    # 本地部署
    ProviderSpec(
        name="vllm",
        keywords=("vllm",),
        env_key="HOSTED_VLLM_API_KEY",
        display_name="vLLM/Local",
        litellm_prefix="hosted_vllm",
        is_local=True,
    ),
)


def find_by_model(model: str) -> ProviderSpec | None:
    """通过模型名关键字匹配 Provider"""
    model_lower = model.lower()
    for spec in PROVIDERS:
        if spec.is_gateway or spec.is_local:
            continue  # 跳过网关和本地
        if any(kw in model_lower for kw in spec.keywords):
            return spec
    return None


def find_gateway(api_key: str = None, api_base: str = None) -> ProviderSpec | None:
    """通过 API key 或 URL 检测网关"""
    if api_key:
        for spec in PROVIDERS:
            if spec.detect_by_key_prefix and api_key.startswith(spec.detect_by_key_prefix):
                return spec

    if api_base:
        for spec in PROVIDERS:
            if spec.detect_by_base_keyword and spec.detect_by_base_keyword in api_base:
                return spec

    return None


def find_by_name(name: str) -> ProviderSpec | None:
    """通过配置名查找"""
    for spec in PROVIDERS:
        if spec.name == name:
            return spec
    return None


def resolve_model(model: str, provider: ProviderSpec) -> str:
    """解析模型名（添加必要的前缀）"""
    # 检查是否需要添加前缀
    if provider.litellm_prefix:
        # 检查是否应该跳过前缀
        should_skip = any(model.startswith(p) for p in provider.skip_prefixes)
        if not should_skip:
            return f"{provider.litellm_prefix}/{model}"
    return model


# ============================================================
# 演示
# ============================================================


def demo_provider_detection():
    """演示 Provider 检测"""
    print("\n" + "=" * 60)
    print("🧪 演示 1: Provider 检测")
    print("=" * 60)

    test_cases = [
        # (模型名, api_key, api_base, 预期)
        ("claude-3-opus-20240229", None, None, "anthropic"),
        ("gpt-4-turbo", None, None, "openai (LiteLLM native)"),
        ("deepseek-chat", None, None, "deepseek"),
        ("qwen-max", None, None, "dashscope"),
        ("claude-3", "sk-or-v1-xxx", None, "openrouter (by key)"),
        ("gpt-4", None, "https://openrouter.ai/api/v1", "openrouter (by URL)"),
        ("llama-3-8b", None, "http://localhost:8000/v1", "vllm (by URL)"),
    ]

    print(f"\n{'模型':<30} {'API Key':<15} {'API Base':<30} → 检测结果")
    print("-" * 100)

    for model, api_key, api_base, expected in test_cases:
        # 1. 先尝试通过配置名检测
        # 2. 再尝试通过 API key 检测
        # 3. 最后通过模型名检测

        result = find_gateway(api_key, api_base)
        if not result:
            result = find_by_model(model)

        detected = result.name if result else "unknown"
        status = "✓" if expected.split()[0] in detected or "native" in expected else "?"

        print(f"{model:<30} {api_key or '-':<15} {api_base or '-':<30} → {detected} {status}")


def demo_model_resolution():
    """演示模型名解析"""
    print("\n" + "=" * 60)
    print("🧪 演示 2: 模型名解析 (Prefix)")
    print("=" * 60)

    test_cases = [
        ("claude-3-opus", "anthropic"),
        ("deepseek-chat", "deepseek"),
        ("deepseek/deepseek-chat", "deepseek (skip prefix)"),
        ("qwen-max", "dashscope"),
        ("gpt-4", "openai (native)"),
    ]

    print(f"\n{'原始模型':<25} {'Provider':<15} → 解析后")
    print("-" * 60)

    for model, provider_name in test_cases:
        provider = find_by_name(provider_name.split()[0])
        if provider:
            resolved = resolve_model(model, provider)
            print(f"{model:<25} {provider_name:<15} → {resolved}")


def demo_provider_registry():
    """演示 Provider 注册表"""
    print("\n" + "=" * 60)
    print("🧪 演示 3: Provider 注册表")
    print("=" * 60)

    print("\n📋 已注册的 Providers:")
    for spec in PROVIDERS:
        flags = []
        if spec.is_gateway:
            flags.append("GATEWAY")
        if spec.is_local:
            flags.append("LOCAL")

        print(f"\n  🔹 {spec.name}")
        print(f"     显示名: {spec.display_name}")
        print(f"     关键字: {spec.keywords}")
        print(f"     环境变量: {spec.env_key}")
        print(f"     LiteLLM 前缀: {spec.litellm_prefix or '(无)'}")
        if flags:
            print(f"     标志: {', '.join(flags)}")


def demo_add_provider():
    """演示添加新 Provider"""
    print("\n" + "=" * 60)
    print("🧪 演示 4: 添加新 Provider")
    print("=" * 60)

    # 假设我们要添加 Ollama
    new_provider = ProviderSpec(
        name="ollama",
        keywords=("ollama",),
        env_key="OLLAMA_API_KEY",
        display_name="Ollama",
        litellm_prefix="ollama",
        is_local=True,
        detect_by_base_keyword="localhost:11434",
    )

    print("\n📝 新增 Provider (Ollama):")
    print(f"   name: {new_provider.name}")
    print(f"   keywords: {new_provider.keywords}")
    print(f"   env_key: {new_provider.env_key}")
    print(f"   litellm_prefix: {new_provider.litellm_prefix}")
    print(f"   is_local: {new_provider.is_local}")
    print(f"   detect_by_base_keyword: {new_provider.detect_by_base_keyword}")

    print("\n💡 添加新 Provider 只需 2 步:")
    print("   1. 在 PROVIDERS 元组中添加 ProviderSpec")
    print("   2. 在 config/schema.py 中添加配置字段")


def main():
    print("=" * 70)
    print("🔌 nanobot Provider 系统演示")
    print("=" * 70)

    demo_provider_detection()
    demo_model_resolution()
    demo_provider_registry()
    demo_add_provider()

    print("\n" + "=" * 70)
    print("💡 设计要点总结")
    print("=" * 70)
    print("""
1. Provider 注册表模式:
   - 使用 ProviderSpec 数据类定义元数据
   - PROVIDERS 元组集中管理所有 Provider
   - 添加新 Provider 无需修改 if-elif 链

2. 检测优先级:
   1) 直接配置 (provider_name)
   2) API key 前缀 (sk-or- → OpenRouter)
   3) API base 关键字 (aihubmix → AiHubMix)
   4) 模型名关键字 (claude → Anthropic)

3. 模型名解析:
   - litellm_prefix: 自动添加前缀 (deepseek → deepseek/deepseek-chat)
   - skip_prefixes: 避免重复前缀

4. LiteLLM 的作用:
   - 统一 API 接口 (OpenAI 格式)
   - 自动前缀处理
   - 重试、熔断、日志

5. 优势:
   - 配置驱动
   - 自动检测
   - 易于扩展
    """)


if __name__ == "__main__":
    main()
