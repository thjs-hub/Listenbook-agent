"""对话历史构建器 —— 阶段 3.3 实现。

将 DialogueState 中的 Turn 数据构建为 LLM 可用的上下文格式，
以及前端可展示的 ChatHistoryMessage 列表。
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from agent.domain.messages import FocusedObject, UserMessage
    from agent.domain.state import Turn

from agent.domain.messages import ChatHistoryMessage, MessageType

MAX_RECENT_TURNS = 10


class ChatHistoryBuilder:
    """对话历史构建器。

    三个核心能力：
    1. 将最近 N 轮对话构建为 LLM 上下文文本
    2. 处理用户消息为 LLM 可读文本（文本 / 对象卡片）
    3. 构建前端可用的 ChatHistoryMessage
    """

    @staticmethod
    def build(recent_turns: list[Turn]) -> str:
        """将最近 N 轮对话构建为文本格式，供 LLM 上下文使用。

        最多取最近 MAX_RECENT_TURNS 轮，超出部分截断。
        """
        turns = recent_turns[-MAX_RECENT_TURNS:] if len(recent_turns) > MAX_RECENT_TURNS else recent_turns
        lines: list[str] = []
        for turn in turns:
            text = ChatHistoryBuilder.process_user_message(turn.user_message)
            lines.append(f"用户：{text}")
            for msg in turn.bot_messages:
                lines.append(f"客服：{ChatHistoryBuilder.process_bot_message(msg)}")
        return "\n".join(lines)

    @staticmethod
    def process_user_message(user_message: UserMessage) -> str:
        """处理用户消息为 LLM 可读文本。

        文本消息 → 直接返回文本；
        对象消息 → 格式化为 "[用户发送了{类型}对象：{标题}]"。
        """
        if user_message.type == MessageType.TEXT:
            return user_message.text or ""
        obj = user_message.object
        if obj:
            return f"[用户发送了{obj.type}对象：{obj.title or obj.id}]"
        return "[用户发送了未知对象]"

    @staticmethod
    def process_bot_message(msg: BotMessage) -> str:  # noqa: F821
        """处理机器人消息为 LLM 可读文本。

        文本消息 → 直接返回文本；
        对象消息 → 格式化为 "[客服发送了{类型}对象：{标题}]"。
        """
        if msg.text:
            return msg.text
        if msg.object:
            return f"[客服发送了{msg.object.type}对象：{msg.object.title or msg.object.id}]"
        return ""

    @staticmethod
    def build_chat_history(
        session_id: str,
        role: str,
        text: str | None = None,
        object: FocusedObject | None = None,
    ) -> ChatHistoryMessage:
        """构建前端可用的历史消息。"""
        return ChatHistoryMessage(
            session_id=session_id,
            role=role,
            text=text,
            object=object,
            created_at=time.time(),
        )
