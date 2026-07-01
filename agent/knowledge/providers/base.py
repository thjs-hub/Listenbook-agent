"""知识提供者抽象基类 —— 阶段 5.4 实现。"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from agent.domain.state import DialogueState
    from agent.domain.messages import BotMessage


class BaseKnowledgeProvider(ABC):
    """知识提供者抽象基类。

    每个 Provider 负责从特定数据源检索信息。
    """

    @abstractmethod
    async def retrieve(self, state: DialogueState) -> list[str]:
        """检索知识片段，返回文本列表。"""
        ...
