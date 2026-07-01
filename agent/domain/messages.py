"""消息模型 —— 阶段 2.1 实现。

定义系统中流转的全部消息数据结构，包括：
- 用户消息 / 机器人回复
- 业务卡片对象（订单、书籍、章节等）
- 处理结果和历史消息

所有数据类支持 to_dict() / from_dict() JSON 序列化。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class MessageType(Enum):
    """消息类型枚举：TEXT 为纯文本，OBJECT 为业务对象卡片。"""

    TEXT = "text"
    OBJECT = "object"


@dataclass
class FocusedObject:
    """业务对象消息（如用户发送的订单卡片、书籍卡片）。

    type 字段对应听书平台业务对象：
    album / track / order / membership / ticket 等。
    """

    id: str
    type: str
    title: str | None = None
    attributes: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "type": self.type,
            "title": self.title,
            "attributes": self.attributes,
        }

    @classmethod
    def from_dict(cls, d: dict) -> FocusedObject:
        return cls(
            id=d["id"],
            type=d["type"],
            title=d.get("title"),
            attributes=d.get("attributes", {}),
        )


@dataclass
class UserMessage:
    """用户消息 —— 文本或对象两种类型。"""

    sender_id: str
    message_id: str
    type: MessageType
    text: str | None = None
    object: FocusedObject | None = None

    def to_dict(self) -> dict:
        return {
            "sender_id": self.sender_id,
            "message_id": self.message_id,
            "type": self.type.value,
            "text": self.text,
            "object": self.object.to_dict() if self.object else None,
        }

    @classmethod
    def from_dict(cls, d: dict) -> UserMessage:
        return cls(
            sender_id=d["sender_id"],
            message_id=d["message_id"],
            type=MessageType(d["type"]),
            text=d.get("text"),
            object=FocusedObject.from_dict(d["object"]) if d.get("object") else None,
        )


@dataclass
class BotMessage:
    """机器人回复消息。"""

    text: str | None = None
    object: FocusedObject | None = None

    def to_dict(self) -> dict:
        return {
            "text": self.text,
            "object": self.object.to_dict() if self.object else None,
        }

    @classmethod
    def from_dict(cls, d: dict) -> BotMessage:
        return cls(
            text=d.get("text"),
            object=FocusedObject.from_dict(d["object"]) if d.get("object") else None,
        )


@dataclass
class ProcessResult:
    """一轮对话的完整处理结果。"""

    sender_id: str
    message_id: str
    messages: list[BotMessage]

    def to_dict(self) -> dict:
        return {
            "sender_id": self.sender_id,
            "message_id": self.message_id,
            "messages": [m.to_dict() for m in self.messages],
        }

    @classmethod
    def from_dict(cls, d: dict) -> ProcessResult:
        return cls(
            sender_id=d["sender_id"],
            message_id=d["message_id"],
            messages=[BotMessage.from_dict(m) for m in d.get("messages", [])],
        )


@dataclass
class ChatHistoryMessage:
    """对话历史消息（用于前端展示）。"""

    session_id: str
    role: str  # user / bot
    text: str | None = None
    object: FocusedObject | None = None
    created_at: float = 0.0

    def to_dict(self) -> dict:
        return {
            "session_id": self.session_id,
            "role": self.role,
            "text": self.text,
            "object": self.object.to_dict() if self.object else None,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, d: dict) -> ChatHistoryMessage:
        return cls(
            session_id=d["session_id"],
            role=d["role"],
            text=d.get("text"),
            object=FocusedObject.from_dict(d["object"]) if d.get("object") else None,
            created_at=d.get("created_at", 0.0),
        )
