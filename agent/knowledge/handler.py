"""KnowledgeHandler 知识处理器 —— 阶段 5.4 实现。

信息检索轨道：匹配意图 → 调用知识提供者 → LLM 生成回复。
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from agent.domain.messages import BotMessage

if TYPE_CHECKING:
    from agent.domain.state import DialogueState
    from agent.knowledge.intents import KnowledgeIntent
    from agent.knowledge.providers.registry import KnowledgeProviderRegistry
    from agent.knowledge.responder import KnowledgeResponder


class KnowledgeHandler:
    """知识轨道处理器。"""

    def __init__(
        self,
        intents: dict[str, KnowledgeIntent],
        registry: KnowledgeProviderRegistry,
        responder: KnowledgeResponder,
    ) -> None:
        self.intents = intents
        self.registry = registry
        self.responder = responder

    async def hand(self, state: DialogueState, intent_ids: list[str]) -> list[BotMessage]:
        import logging
        logger = logging.getLogger("KnowledgeHandler")
        provider_ids = self._collect_provider_ids(intent_ids)
        chunks: list[str] = []
        for pid in provider_ids:
            try:
                provider = self.registry.get(pid)
            except KeyError:
                logger.warning("Unknown knowledge provider: %s", pid)
                continue
            try:
                chunks.extend(await provider.retrieve(state))
            except Exception:
                logger.warning("Provider %s.retrieve() failed", pid, exc_info=True)
                continue

        session = state.current_session()
        recent = session.turns[-10:] if session else []

        return await self.responder.respond(
            user_message=state.pending_turn.user_message if state.pending_turn else None,
            recent_turns=recent,
            chunks=chunks,
        )

    def _collect_provider_ids(self, intent_ids: list[str]) -> list[str]:
        seen: set[str] = set()
        result: list[str] = []
        for iid in intent_ids:
            intent = self.intents.get(iid)
            if intent:
                for pid in intent.provider_ids:
                    if pid not in seen:
                        seen.add(pid)
                        result.append(pid)
        return result
