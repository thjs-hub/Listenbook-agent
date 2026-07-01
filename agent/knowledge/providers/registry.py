"""知识提供者注册表 —— 阶段 5.4 实现。"""

from __future__ import annotations

from agent.knowledge.providers.base import BaseKnowledgeProvider


class KnowledgeProviderRegistry:
    """按名称管理知识提供者。"""

    def __init__(self, providers: list[BaseKnowledgeProvider] | None = None) -> None:
        self._providers: dict[str, BaseKnowledgeProvider] = {}
        if providers:
            for p in providers:
                pid = getattr(p, "provider_id", p.__class__.__name__)
                self._providers[pid] = p

    def register(self, provider_id: str, provider: BaseKnowledgeProvider) -> None:
        self._providers[provider_id] = provider

    def get(self, provider_id: str) -> BaseKnowledgeProvider:
        if provider_id not in self._providers:
            raise KeyError(f"Knowledge provider not found: {provider_id}")
        return self._providers[provider_id]
