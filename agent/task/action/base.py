"""Action 抽象接口 —— 阶段 4.4 实现。

定义 ActionCall、ActionResult 和 BaseAction 抽象基类。
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from agent.domain.state import DialogueState
    from agent.domain.messages import BotMessage


@dataclass
class ActionCall:
    """FlowExecutor 产生的动作调用。"""
    action_name: str
    action_kwargs: dict | None = None


@dataclass
class ActionResult:
    """动作执行结果。

    契约 F：Action 只能通过 ActionResult 回传消息和槽位更新，
    不得直接修改 state。
    """
    messages: list[BotMessage] = field(default_factory=list)
    slot_updates: dict[str, Any] = field(default_factory=dict)


class BaseAction(ABC):
    """Action 抽象基类。

    契约 F：run() 只能读取 state.sender_id / state.pending_turn /
    state.active_task.slots / state.active_system_task.flow_id，
    禁止直接修改 state。
    """

    @abstractmethod
    async def run(self, state: DialogueState, action_kwargs: dict | None = None) -> ActionResult:
        """执行动作，返回结果。"""
        ...
