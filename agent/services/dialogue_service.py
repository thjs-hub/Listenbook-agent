"""DialogueService 对话服务 —— 阶段 6.2 实现。

协调持久层和引擎层，提供完整的对话处理流程：
load → engine.hand_message → save
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from agent.domain.messages import ChatHistoryMessage, ProcessResult
from agent.history import ChatHistoryBuilder

if TYPE_CHECKING:
    from agent.domain.messages import UserMessage
    from agent.engine.dialogue_engine import DialogueEngine
    from agent.repository.dialogue_repository import DialogueRepository


class DialogueService:
    """对话服务 —— 协调 Repository 和 Engine。"""

    def __init__(self, repository: DialogueRepository, engine: DialogueEngine) -> None:
        self.repository = repository
        self.engine = engine

    async def hand_dialogue(self, user_message: UserMessage) -> ProcessResult:
        """处理一条用户消息：加载状态 → 引擎处理 → 保存状态。"""
        state = await self.repository.load_dialogue(user_message.sender_id)
        result = await self.engine.hand_message(user_message, state)
        await self.repository.save_dialogue(state)
        return result

    async def load_chat_history(self, sender_id: str) -> list[ChatHistoryMessage]:
        """加载用户的所有对话历史。"""
        state = await self.repository.load_dialogue(sender_id)
        history: list[ChatHistoryMessage] = []
        for session in state.sessions:
            for turn in session.turns:
                history.append(ChatHistoryBuilder.build_chat_history(
                    session_id=session.session_id,
                    role="user",
                    text=turn.user_message.text,
                    object=turn.user_message.object,
                ))
                for bot_msg in turn.bot_messages:
                    history.append(ChatHistoryBuilder.build_chat_history(
                        session_id=session.session_id,
                        role="bot",
                        text=bot_msg.text,
                        object=bot_msg.object,
                    ))
        return history

    async def create_session(self, sender_id: str) -> dict:
        """手动创建新会话。"""
        state = await self.repository.load_dialogue(sender_id)
        session = state.start_session()
        await self.repository.save_dialogue(state)
        return {"session_id": session.session_id, "sender_id": sender_id}

    async def get_dialogue_state(self, sender_id: str) -> dict:
        """获取当前对话状态摘要（活跃流程、已收集槽位等）。"""
        state = await self.repository.load_dialogue(sender_id)
        return {
            "sender_id": sender_id,
            "active_flow": state.active_task.flow_id if state.active_task else None,
            "active_flow_name": "",
            "current_step": state.active_task.step_id if state.active_task else None,
            "collected_slots": state.active_task.slots if state.active_task else {},
            "interrupted_flows": [t.flow_id for t in state.interrupted_active_tasks],
            "session_active": (
                state.current_session().closed_at is None
                if state.current_session() else False
            ),
        }
