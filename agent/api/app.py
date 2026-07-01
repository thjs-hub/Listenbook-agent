"""FastAPI 应用工厂。

阶段 1：仅提供 /health 端点和 lifespan 生命周期管理。
阶段 6：挂载 chat_router 等客服路由。
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from agent.infrastructure.db import engine
from agent.infrastructure.http_client import api_client
from agent.model.base import Base


@asynccontextmanager
async def _lifespan(app: FastAPI):
    """应用生命周期：启动时建表，关闭时释放数据库连接和 HTTP 连接池。"""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()
    await api_client.close()


def create_app() -> FastAPI:
    app = FastAPI(
        title="BookMate 智能客服", version="0.1.0", lifespan=_lifespan
    )

    # CORS 中间件 —— 允许调试前端跨域访问
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 挂载 Chat API 路由
    from agent.api.router.chat_router import router as chat_router
    app.include_router(chat_router)

    # 挂载静态文件（调试前端 —— 独立路径避免与 API 冲突）
    from fastapi.staticfiles import StaticFiles
    from agent.config.settings import STATIC_DIR
    if STATIC_DIR.exists():
        app.mount("/debug", StaticFiles(directory=str(STATIC_DIR), html=True), name="static")

    @app.get("/health")
    async def health() -> dict:
        return {"status": "ok", "service": "BookMate Agent"}

    return app
