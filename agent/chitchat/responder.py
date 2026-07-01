"""ChitChatResponder 闲聊回复生成器 —— 阶段 5.5 实现。"""

from __future__ import annotations

from typing import TYPE_CHECKING

from langchain_core.prompts import PromptTemplate

from agent.domain.messages import BotMessage
from agent.history import ChatHistoryBuilder
from agent.infrastructure.llm_client import create_llm
from agent.prompts import load_prompt_template

if TYPE_CHECKING:
    from agent.domain.state import DialogueState

_GREETING = (
    "你好！我是 BookMate 听书智能客服助手。我可以帮你查询订单状态、播放记录、"
    "申请退款、提交工单，或者解答会员权益和平台规则方面的问题。有什么可以帮你的吗？"
)


class ChitChatResponder:
    """闲聊回复生成器。"""

    def __init__(self) -> None:
        self.llm = create_llm(temperature=0.7)

    async def respond(self, state: DialogueState) -> list[BotMessage]:
        session = state.current_session()
        if session is None or len(session.turns) == 0:
            return [BotMessage(text=_GREETING)]

        pending = state.pending_turn
        user_text = ""
        if pending and pending.user_message.text:
            user_text = pending.user_message.text

        try:
            from jinja2 import Template as Jinja2Template
            template_src = load_prompt_template("chitchat_respond")
            recent = session.turns[-5:] if session else []
            history = ChatHistoryBuilder.build(recent)
            rendered = Jinja2Template(template_src).render(
                user_message=user_text,
                recent_conversation=history,
            )
            result = await self.llm.ainvoke(rendered)
            text = result.content if hasattr(result, "content") else str(result)
            return [BotMessage(text=text)]
        except Exception:
            return [BotMessage(text=_GREETING)]
