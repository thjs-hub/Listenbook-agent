"""DialogueEngine 对话引擎 —— 阶段 5.6 实现。

核心编排：接收消息 → 路由 → 处理 → 产生回复。
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from agent.domain.messages import BotMessage, MessageType, ProcessResult
from agent.domain.turn_plan import ClarifyReason
from agent.domain.state import DialogueState
from agent.history import ChatHistoryBuilder
from agent.task.command.commands import (
    CancelFlowCommand,
    ResumedFlowCommand,
    SetSlotsCommand,
    StartedFlowCommand,
)

if TYPE_CHECKING:
    from agent.domain.messages import FocusedObject, UserMessage
    from agent.knowledge.intents import KnowledgeIntent
    from agent.plan.planner import TurnPlanner
    from agent.plan.validator import TurnPlanValidator
    from agent.task.flow.flows import FlowsList
    from agent.task.handler import TaskHandler
    from agent.knowledge.handler import KnowledgeHandler
    from agent.chitchat.handler import ChitChatHandler
    from agent.clarify.responder import ClarifyResponder


class DialogueEngine:
    """对话引擎 —— 接收消息、路由到三轨道、返回回复。"""

    def __init__(
        self,
        planner: TurnPlanner,
        turn_plan_validator: TurnPlanValidator,
        task_handler: TaskHandler,
        knowledge_handler: KnowledgeHandler,
        chitchat_handler: ChitChatHandler,
        clarify_responder: ClarifyResponder,
        flow_list: FlowsList,
        intents: dict[str, KnowledgeIntent],
    ) -> None:
        self.planner = planner
        self.validator = turn_plan_validator
        self.task_handler = task_handler
        self.knowledge_handler = knowledge_handler
        self.chitchat_handler = chitchat_handler
        self.clarify_responder = clarify_responder
        self.flow_list = flow_list
        self.intents = intents

    async def hand_message(self, user_message: UserMessage, state: DialogueState) -> ProcessResult:
        self._prepare_session(state)
        self._begin_turn(user_message, state)

        if user_message.type == MessageType.TEXT:
            bot_msgs = await self._hand_text_msg(user_message, state)
        else:
            if user_message.object:
                state.set_focused_object(user_message.object)
            bot_msgs = await self._hand_obj_msg(user_message.object, state)

        if state.pending_turn is not None:
            state.pending_turn.bot_messages = bot_msgs
        state.commit_pending_turn()

        return ProcessResult(
            sender_id=state.sender_id,
            message_id=str(uuid.uuid4()),
            messages=bot_msgs,
        )

    # ── Session / Turn ──────────────────────────────────────────

    def _prepare_session(self, state: DialogueState) -> None:
        session = state.current_session()
        if session is None or session.is_expired():
            state.start_session()

    def _begin_turn(self, user_message: UserMessage, state: DialogueState) -> None:
        state.start_turn(user_message)

    # ── 文本消息处理 ────────────────────────────────────────────

    async def _hand_text_msg(
        self, user_message: UserMessage, state: DialogueState
    ) -> list[BotMessage]:
        import logging
        try:
            turn_plan = await self.planner.predict(
                user_message,
                state=state,
                flow_list=self.flow_list,
                intents=self.intents,
            )
        except (ValueError, Exception) as e:
            logging.getLogger("DialogueEngine").warning("TurnPlanner failed: %s", e)
            return await self.clarify_responder.respond(ClarifyReason.AMBIGUOUS_INTENT, state)
        validated = self.validator.validate(turn_plan, state, self.flow_list, self.intents)
        if not validated.valid:
            return await self.clarify_responder.respond(validated.reason, state)

        if turn_plan.task:
            commands = self._convert_commands(turn_plan.task.commands)
            return await self.task_handler.hand(state, commands)
        elif turn_plan.knowledge:
            return await self.knowledge_handler.hand(state, turn_plan.knowledge.intents)
        else:
            return await self.chitchat_handler.hand(state)

    # ── 对象消息处理 ────────────────────────────────────────────

    async def _hand_obj_msg(
        self, obj: FocusedObject | None, state: DialogueState
    ) -> list[BotMessage]:
        if obj is None:
            return await self.clarify_responder.respond(
                ClarifyReason.MISSING_FOCUSED_OBJECT, state
            )

        if state.active_task:
            return await self.task_handler.hand(state, [])

        return await self.clarify_responder.respond(
            ClarifyReason.MISSING_FOCUSED_OBJECT, state
        )

    # ── Command 转换 ────────────────────────────────────────────

    @staticmethod
    def _convert_commands(refs: list) -> list:
        """将 LLM 返回的 CommandRef 转换为实际 Command 对象。"""
        from agent.domain.turn_plan import CommandRef

        commands = []
        for ref in refs:
            if not isinstance(ref, CommandRef):
                continue
            if ref.command == "start_flow" and ref.flow:
                commands.append(StartedFlowCommand(flow=ref.flow))
            elif ref.command == "set_slots" and ref.slots:
                commands.append(SetSlotsCommand(slots=ref.slots))
            elif ref.command == "resume_flow":
                commands.append(ResumedFlowCommand(flow=ref.flow))
            elif ref.command == "cancel_flow":
                commands.append(CancelFlowCommand())
        return commands
