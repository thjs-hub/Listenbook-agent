"""ActionRegister 动作注册表 —— 阶段 4.4 实现。"""

from __future__ import annotations

from agent.task.action.base import BaseAction


class ActionRegister:
    """动作注册表 —— 按名称查找 Action 实例。"""

    def __init__(self) -> None:
        self._actions: dict[str, BaseAction] = {}

    def register(self, name: str, action: BaseAction) -> None:
        self._actions[name] = action

    def get(self, name: str) -> BaseAction:
        if name not in self._actions:
            raise KeyError(f"Action not found: {name}")
        return self._actions[name]

    def has(self, name: str) -> bool:
        return name in self._actions
