"""API 请求/响应 Pydantic 模型 —— 阶段 6.3 实现。"""

from __future__ import annotations

from pydantic import BaseModel, Field


class ChatObject(BaseModel):
    id: str
    type: str
    title: str | None = None
    attributes: dict = Field(default_factory=dict)


class ChatRequest(BaseModel):
    sender_id: str
    text: str | None = None
    object: ChatObject | None = None


class ChatBotMessage(BaseModel):
    text: str | None = None
    object: ChatObject | None = None


class ChatResponse(BaseModel):
    sender_id: str
    message_id: str
    messages: list[ChatBotMessage]
