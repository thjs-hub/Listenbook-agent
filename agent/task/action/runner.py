"""ActionRunner 动作执行器 —— 阶段 4.4 实现。"""

from __future__ import annotations

from typing import TYPE_CHECKING

from agent.task.action.base import ActionCall, ActionResult

if TYPE_CHECKING:
    from agent.domain.state import DialogueState
    from agent.task.action.register import ActionRegister


class ActionRunner:
    """按名称查找 Action 并执行。"""

    def __init__(self, registry: ActionRegister) -> None:
        self.registry = registry

    async def run(self, action_call: ActionCall, state: DialogueState) -> ActionResult:
        action = self.registry.get(action_call.action_name)
        return await action.run(state, action_call.action_kwargs)
