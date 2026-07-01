"""TurnPlanner 轮次规划器 —— 阶段 5.1 实现。

调用 LLM 分析用户消息，输出结构化路由决策 TurnPlan。
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import PromptTemplate

from agent.domain.turn_plan import TurnPlan
from agent.history import ChatHistoryBuilder
from agent.infrastructure.llm_client import create_llm
from agent.prompts import load_prompt_template

if TYPE_CHECKING:
    from agent.domain.messages import UserMessage
    from agent.domain.state import DialogueState
    from agent.knowledge.intents import KnowledgeIntent
    from agent.task.flow.flows import FlowsList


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
        template = load_prompt_template("turn_plan")
        chain = PromptTemplate.from_template(template) | self.llm | JsonOutputParser()
        result_dict = await chain.ainvoke(inputs)
        return TurnPlan.from_dict(result_dict)
