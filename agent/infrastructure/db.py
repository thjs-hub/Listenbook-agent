"""异步数据库会话工厂。

复用 app/ 的数据库连接信息，通过 SQLAlchemy async engine 提供
异步会话，供 Agent 模块读写 dialogue_states 表。
"""

from __future__ import annotations

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from agent.config.settings import settings

engine = create_async_engine(settings.DATABASE_URL, echo=False)

async_session_factory = async_sessionmaker(
    engine, class_=AsyncSession, expire_on_commit=False
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI 依赖注入：获取异步数据库会话。"""
    async with async_session_factory() as session:
        yield session
