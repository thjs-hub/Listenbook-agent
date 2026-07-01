"""LLM 客户端工厂。

使用 langchain-openai 的 ChatOpenAI，兼容 OpenAI 协议（通义千问 /
DeepSeek / 智谱 等）。
"""

from __future__ import annotations

from langchain_openai import ChatOpenAI

from agent.config.settings import settings


def create_llm(model: str | None = None, temperature: float | None = None) -> ChatOpenAI:
    """创建 LLM 客户端实例。

    Args:
        model:    模型名称，None 则使用配置的默认值。
        temperature: 温度参数，None 则使用配置的默认值。

    使用工厂函数而非单例，便于测试时 mock 以及未来多模型切换。
    """
    return ChatOpenAI(
        model=model or settings.LLM_MODEL,
        api_key=settings.LLM_API_KEY,
        base_url=settings.LLM_BASE_URL,
        temperature=temperature if temperature is not None else settings.LLM_TEMPERATURE,
    )
