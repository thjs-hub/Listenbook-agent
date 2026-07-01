"""TurnPlan 路由决策模型 —— 阶段 2.4 实现。

定义 LLM 路由决策的结构化输出：
- TurnPlan：三选一互斥路由（task / knowledge / chitchat）
- ValidateResult：防幻觉校验结果
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class ClarifyReason(Enum):
    """需要澄清的原因。"""
    AMBIGUOUS_INTENT = "ambiguous_intent"
    MULTIPLE_MATCHES = "multiple_matches"
    MISSING_FOCUSED_OBJECT = "missing_focused_object"
    CONFLICT_WITH_CONTEXT = "conflict_with_context"


@dataclass
class CommandRef:
    """LLM 返回的 Command 引用 —— 阶段 2.4 的轻量占位。

    在 TurnPlan.from_dict() 中用于反序列化，后续
    由 TurnPlanValidator 转换为实际 Command 对象。
    """
    command: str
    flow: str | None = None
    slots: dict[str, Any] | None = None

    def to_dict(self) -> dict:
        d: dict[str, Any] = {"command": self.command}
        if self.flow is not None:
            d["flow"] = self.flow
        if self.slots is not None:
            d["slots"] = self.slots
        return d

    @classmethod
    def from_dict(cls, d: dict) -> CommandRef:
        return cls(
            command=d["command"],
            flow=d.get("flow"),
            slots=d.get("slots"),
        )


@dataclass
class TaskRouting:
    """任务轨道路由信息。"""
    commands: list[CommandRef] = field(default_factory=list)


@dataclass
class KnowledgeRouting:
    """知识轨道路由信息。"""
    intents: list[str] = field(default_factory=list)


@dataclass
class TurnPlan:
    """LLM 路由决策结果 —— 三选一互斥。

    task / knowledge / chitchat 三者有且仅有一个有值。
    设置时重复赋值会在 __post_init__ 中抛出 ValueError。
    """

    task: TaskRouting | None = None
    knowledge: KnowledgeRouting | None = None
    chitchat: bool = False
    understanding: str = ""
    confidence: float = 0.0

    def __post_init__(self) -> None:
        self._validate_exclusivity()

    def _validate_exclusivity(self) -> None:
        """校验三选一互斥：task/knowledge/chitchat 有且仅有一个。"""
        active = 0
        if self.task is not None and len(self.task.commands) > 0:
            active += 1
        if self.knowledge is not None and len(self.knowledge.intents) > 0:
            active += 1
        if self.chitchat:
            active += 1
        if active > 1:
            raise ValueError(
                "TurnPlan 三选一互斥：task/knowledge/chitchat 只能同时生效一个"
            )

    def to_dict(self) -> dict:
        return {
            "task": {
                "commands": [c.to_dict() for c in self.task.commands]
            } if self.task else None,
            "knowledge": {
                "intents": self.knowledge.intents
            } if self.knowledge else None,
            "chitchat": self.chitchat,
            "understanding": self.understanding,
            "confidence": self.confidence,
        }

    @classmethod
    def from_dict(cls, d: dict) -> TurnPlan:
        task = None
        if d.get("task"):
            commands = [CommandRef.from_dict(c) for c in d["task"].get("commands", [])]
            task = TaskRouting(commands=commands)

        knowledge = None
        if d.get("knowledge"):
            knowledge = KnowledgeRouting(intents=d["knowledge"].get("intents", []))

        return cls(
            task=task,
            knowledge=knowledge,
            chitchat=d.get("chitchat", False),
            understanding=d.get("understanding", ""),
            confidence=d.get("confidence", 0.0),
        )


@dataclass
class ValidateResult:
    """TurnPlan 校验结果。"""
    valid: bool
    reason: ClarifyReason | None = None
