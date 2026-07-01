"""ChitChatHandler 闲聊处理器 —— 阶段 5.5 实现。"""

from __future__ import annotations

from typing import TYPE_CHECKING

from agent.domain.messages import BotMessage

if TYPE_CHECKING:
    from agent.domain.state import DialogueState
    from agent.chitchat.responder import ChitChatResponder


class ChitChatHandler:
    """闲聊轨道处理器。"""

    def __init__(self, responder: ChitChatResponder) -> None:
        self.responder = responder

    async def hand(self, state: DialogueState) -> list[BotMessage]:
        return await self.responder.respond(state)
