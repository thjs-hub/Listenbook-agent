"""Command 数据类 —— 阶段 2.4 实现。

四种 Command 类型，由 TurnPlanner 产出、CommandProcessor 消费：
- StartedFlowCommand：开启新业务流程
- SetSlotsCommand：填入槽位键值对
- ResumedFlowCommand：恢复中断的流程
- CancelFlowCommand：取消当前流程
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Command:
    """命令基类。"""
    command: str = ""


@dataclass
class StartedFlowCommand(Command):
    """开启新业务流程。"""
    flow: str = ""

    def __init__(self, flow: str = ""):
        super().__init__(command="start_flow")
        self.flow = flow


@dataclass
class SetSlotsCommand(Command):
    """填入槽位键值对。"""
    slots: dict[str, Any] = field(default_factory=dict)

    def __init__(self, slots: dict[str, Any] | None = None):
        super().__init__(command="set_slots")
        self.slots = slots or {}


@dataclass
class ResumedFlowCommand(Command):
    """恢复中断的流程。flow 为 None 时恢复最近一个（LIFO 栈顶）。"""
    flow: str | None = None

    def __init__(self, flow: str | None = None):
        super().__init__(command="resume_flow")
        self.flow = flow


@dataclass
class CancelFlowCommand(Command):
    """取消当前流程。"""

    def __init__(self):
        super().__init__(command="cancel_flow")
