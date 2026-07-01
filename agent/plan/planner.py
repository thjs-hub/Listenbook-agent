"""TurnPlanner 轮次规划器 —— 阶段 5.1 实现。

调用 LLM 分析用户消息，输出结构化路由决策 TurnPlan。

注意：turn_plan.jinja2 使用 Jinja2 双花括号语法，不能直接用 LangChain 的
PromptTemplate.from_template()（单花括号），否则 JSON 示例中的 {} 会被误解析。
必须先 Jinja2 渲染再送入 LLM。
"""

from __future__ import annotations

import json
import logging
import re
from typing import TYPE_CHECKING

from jinja2 import Template as Jinja2Template

from agent.domain.messages import BotMessage
from agent.domain.turn_plan import TurnPlan
from agent.history import ChatHistoryBuilder
from agent.infrastructure.llm_client import create_llm
from agent.prompts import load_prompt_template

if TYPE_CHECKING:
    from agent.domain.messages import UserMessage
    from agent.domain.state import DialogueState
    from agent.knowledge.intents import KnowledgeIntent
    from agent.task.flow.flows import FlowsList

logger = logging.getLogger("TurnPlanner")


class TurnPlanner:
    """LLM 路由决策器。

    流程：用户消息 + 对话状态 → LLM → TurnPlan
    """

    def __init__(self) -> None:
        self.llm = create_llm()

    async def predict(
        self,
        user_message: UserMessage,
        *,
        state: DialogueState,
        flow_list: FlowsList,
        intents: dict[str, KnowledgeIntent],
    ) -> TurnPlan:
        inputs = self._prepare_prompt_inputs(user_message, state, flow_list, intents)
        return await self._predict_from_prompt_inputs(inputs)

    def _prepare_prompt_inputs(
        self,
        user_message: UserMessage,
        state: DialogueState,
        flow_list: FlowsList,
        intents: dict[str, KnowledgeIntent],
    ) -> dict:
        session = state.current_session()
        recent_turns = session.turns[-10:] if session else []

        return {
            "user_message": ChatHistoryBuilder.process_user_message(user_message),
            "current_conversation": ChatHistoryBuilder.build(recent_turns),
            "focused_object_json": (
                json.dumps(state.focused_object.to_dict(), ensure_ascii=False)
                if state.focused_object else "null"
            ),
            "interrupted_tasks_json": json.dumps(
                [{"flow_id": t.flow_id, "step_id": t.step_id} for t in state.interrupted_active_tasks],
                ensure_ascii=False,
            ),
            "active_task_json": (
                json.dumps(state.active_task.to_dict(), ensure_ascii=False)
                if state.active_task else "null"
            ),
            "available_flows_json": json.dumps(
                flow_list.get_flow_descriptions(), ensure_ascii=False
            ),
            "knowledge_intents_json": json.dumps(
                [{"id": i.id, "description": i.description} for i in intents.values()],
                ensure_ascii=False,
            ),
        }

    async def _predict_from_prompt_inputs(self, inputs: dict) -> TurnPlan:
        template_src = load_prompt_template("turn_plan")
        # Jinja2 渲染（双花括号），避免 JSON 示例中的 {} 被误解析
        rendered = Jinja2Template(template_src).render(**inputs)

        # 请求 LLM 返回 JSON
        llm_json = self.llm.bind(response_format={"type": "json_object"})
        result = await llm_json.ainvoke(rendered)
        text = result.content if hasattr(result, "content") else str(result)

        # 清理可能的 markdown 代码块包裹
        text = text.strip()
        text = re.sub(r"^```(?:json)?\s*\n?", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\n?\s*```$", "", text)

        try:
            result_dict = json.loads(text)
        except json.JSONDecodeError as e:
            logger.warning("LLM JSON parse failed: %s — raw: %.200s", e, text)
            raise ValueError(f"TurnPlanner failed to produce valid JSON: {e}") from e

        return TurnPlan.from_dict(result_dict)
