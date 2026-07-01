"""API 依赖注入 —— 阶段 6.3 实现。"""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from agent.engine.builder import build_dialogue_engine
from agent.infrastructure.db import get_db
from agent.repository.dialogue_repository import DialogueRepository
from agent.services.dialogue_service import DialogueService


async def get_dialogue_service(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> DialogueService:
    engine = build_dialogue_engine()
    repository = DialogueRepository(db)
    return DialogueService(repository, engine)


DialogueServiceDep = Annotated[DialogueService, Depends(get_dialogue_service)]
