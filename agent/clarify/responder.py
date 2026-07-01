"""ClarifyResponder 意图澄清 —— 阶段 5.3 实现。

当 LLM 路由不合法或用户意图模糊时，主动引导用户澄清。
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from langchain_core.prompts import PromptTemplate

from agent.domain.messages import BotMessage
from agent.domain.turn_plan import ClarifyReason
from agent.infrastructure.llm_client import create_llm
from agent.prompts import load_prompt_template

if TYPE_CHECKING:
    from agent.domain.state import DialogueState

_FALLBACK_RESPONSES: dict[ClarifyReason, str] = {
    ClarifyReason.MISSING_FOCUSED_OBJECT:
        "你发送了这个内容，能告诉我你想要做什么吗？比如查询详情、提交工单等。",
    ClarifyReason.AMBIGUOUS_INTENT:
        "我没有完全理解你的意思，你可以再具体描述一下吗？",
    ClarifyReason.MULTIPLE_MATCHES:
        "你的问题可能涉及多个方面，能再具体说明一下吗？",
    ClarifyReason.CONFLICT_WITH_CONTEXT:
        "你的消息和当前正在进行的任务有些冲突，你想先取消当前任务再处理这个吗？",
}


class ClarifyResponder:
    """意图澄清回复生成器。"""

    def __init__(self) -> None:
        self.llm = create_llm(temperature=0.3)

    async def respond(self, reason: ClarifyReason, state: DialogueState) -> list[BotMessage]:
        fallback = _FALLBACK_RESPONSES.get(reason, str(_FALLBACK_RESPONSES[ClarifyReason.AMBIGUOUS_INTENT]))

        try:
            template = load_prompt_template("clarify_respond")
            chain = PromptTemplate.from_template(template) | self.llm
            result = await chain.ainvoke({
                "reason": reason.value,
                "fallback_text": fallback,
            })
            text = result.content if hasattr(result, "content") else str(result)
            return [BotMessage(text=text)]
        except Exception:
            return [BotMessage(text=fallback)]
