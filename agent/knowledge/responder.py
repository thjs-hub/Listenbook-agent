"""KnowledgeResponder 回复生成器 —— 阶段 5.4 实现。

将知识检索结果 + 对话上下文 → LLM 生成自然语言回复。
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from langchain_core.prompts import PromptTemplate

from agent.domain.messages import BotMessage
from agent.history import ChatHistoryBuilder
from agent.infrastructure.llm_client import create_llm
from agent.prompts import load_prompt_template

if TYPE_CHECKING:
    from agent.domain.messages import UserMessage
    from agent.domain.state import Turn


class KnowledgeResponder:
    """知识轨道回复生成器。"""

    def __init__(self) -> None:
        self.llm = create_llm()

    async def respond(
        self,
        user_message: UserMessage | None,
        recent_turns: list[Turn],
        chunks: list[str],
    ) -> list[BotMessage]:
        if not chunks:
            return [BotMessage(text="抱歉，暂时没有查到相关信息。你可以换个说法试试。")]

        user_text = (
            ChatHistoryBuilder.process_user_message(user_message)
            if user_message else ""
        )
        history = ChatHistoryBuilder.build(recent_turns)
        chunks_text = "\n".join(f"- {c}" for c in chunks)

        try:
            template = load_prompt_template("knowledge_respond")
            chain = PromptTemplate.from_template(template) | self.llm
            result = await chain.ainvoke({
                "user_message": user_text,
                "recent_conversation": history,
                "chunks": chunks_text,
            })
            text = result.content if hasattr(result, "content") else str(result)
            return [BotMessage(text=text)]
        except Exception:
            return [BotMessage(text="\n".join(chunks))]
