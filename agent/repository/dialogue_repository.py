"""DialogueRepository 对话状态持久化 —— 阶段 6.1 实现。

将 DialogueState 的完整 JSON 序列化结果写入 dialogue_states 表。
"""

from __future__ import annotations

import json

from sqlalchemy import func, select
from sqlalchemy.dialects.mysql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from agent.domain.state import DialogueState
from agent.model.state_record import DialogueStateRecord


class DialogueRepository:
    """对话状态持久化仓库。"""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def load_dialogue(self, sender_id: str) -> DialogueState:
        """从数据库加载用户对话状态，不存在则返回初始状态。"""
        stmt = select(DialogueStateRecord).where(
            DialogueStateRecord.sender_id == sender_id
        )
        result = await self.session.execute(stmt)
        record = result.scalar_one_or_none()
        if record:
            return DialogueState.from_dict(json.loads(record.state_json))
        return DialogueState(sender_id=sender_id)

    async def save_dialogue(self, dialogue_state: DialogueState) -> None:
        """Upsert 对话状态。"""
        state_json = json.dumps(dialogue_state.to_dict(), ensure_ascii=False)
        stmt = (
            insert(DialogueStateRecord)
            .values(sender_id=dialogue_state.sender_id, state_json=state_json)
            .on_duplicate_key_update(
                state_json=state_json,
                updated_at=func.current_timestamp(),
            )
        )
        await self.session.execute(stmt)
        await self.session.commit()
