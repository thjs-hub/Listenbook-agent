"""流程上下文模型 —— 阶段 2.2 实现。

定义业务流程和系统流程运行时的上下文数据结构：
- TaskContext：业务流程上下文（记录当前步骤 + 已收集槽位）
- SystemContext + 6 个子类：系统流程上下文（提示语、引导、兜底）

契约 E 约束：子类字段名必须与系统 Flow YAML 的 {{ context.xxx }} 精确一致。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


# ── 业务流程上下文 ──────────────────────────────────────────────


@dataclass(slots=True)
class TaskContext:
    """业务流程上下文 —— 记录当前业务任务执行到哪一步、收集了哪些槽位。

    契约 B：flow_id 和 step_id 是 FlowExecutor 唯一允许读取的字段；
    slots 仅在 isinstance(task, TaskContext) 时读取。
    """

    flow_id: str
    step_id: str
    slots: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "flow_id": self.flow_id,
            "step_id": self.step_id,
            "slots": self.slots,
        }

    @classmethod
    def from_dict(cls, d: dict) -> TaskContext:
        return cls(
            flow_id=d["flow_id"],
            step_id=d["step_id"],
            slots=d.get("slots", {}),
        )


# ── 系统流程上下文 ──────────────────────────────────────────────


@dataclass(slots=True)
class SystemContext:
    """系统流程上下文 —— 基类。

    契约 B：flow_id 和 step_id 必须在 TaskContext 和 SystemContext 上都存在。
    契约 E：每个子类携带不同的模板变量字段。
    """

    flow_id: str
    step_id: str

    def to_dict(self) -> dict:
        result: dict[str, Any] = {
            "flow_id": self.flow_id,
            "step_id": self.step_id,
        }
        # 子类额外字段由子类覆写 to_dict 添加
        return result

    @classmethod
    def from_dict(cls, d: dict) -> SystemContext:
        """多态反序列化 —— 根据 flow_id 分发到对应子类。"""
        flow_id = d.get("flow_id", "")
        sub_cls = SYSTEM_CONTEXT_TO_CLASS.get(flow_id)
        if sub_cls is None:
            raise ValueError(f"Unknown system flow_id: {flow_id}")
        return sub_cls.from_dict(d)


# ── 六个子类 ────────────────────────────────────────────────────


@dataclass(slots=True)
class StartedSystemContext(SystemContext):
    """流程开启确认 —— 契约 E：{{ context.started_flow_id }} {{ context.started_flow_name }}"""

    started_flow_id: str = ""
    started_flow_name: str = ""

    def __init__(self, step_id: str = "", started_flow_id: str = "", started_flow_name: str = ""):
        object.__setattr__(self, "flow_id", "system_task_started")
        object.__setattr__(self, "step_id", step_id)
        self.started_flow_id = started_flow_id
        self.started_flow_name = started_flow_name

    def to_dict(self) -> dict:
        return {
            **{"flow_id": self.flow_id, "step_id": self.step_id},
            "started_flow_id": self.started_flow_id,
            "started_flow_name": self.started_flow_name,
        }

    @classmethod
    def from_dict(cls, d: dict) -> StartedSystemContext:
        return cls(
            step_id=d.get("step_id", ""),
            started_flow_id=d.get("started_flow_id", ""),
            started_flow_name=d.get("started_flow_name", ""),
        )


@dataclass(slots=True)
class InterruptedSystemContext(SystemContext):
    """流程中断提示 —— 契约 E：{{ context.interrupted_flow_name }} {{ context.started_flow_name }}"""

    interrupted_flow_id: str = ""
    interrupted_flow_name: str = ""
    started_flow_id: str = ""
    started_flow_name: str = ""

    def __init__(
        self,
        step_id: str = "",
        interrupted_flow_id: str = "",
        interrupted_flow_name: str = "",
        started_flow_id: str = "",
        started_flow_name: str = "",
    ):
        object.__setattr__(self, "flow_id", "system_task_interrupted")
        object.__setattr__(self, "step_id", step_id)
        self.interrupted_flow_id = interrupted_flow_id
        self.interrupted_flow_name = interrupted_flow_name
        self.started_flow_id = started_flow_id
        self.started_flow_name = started_flow_name

    def to_dict(self) -> dict:
        return {
            **{"flow_id": self.flow_id, "step_id": self.step_id},
            "interrupted_flow_id": self.interrupted_flow_id,
            "interrupted_flow_name": self.interrupted_flow_name,
            "started_flow_id": self.started_flow_id,
            "started_flow_name": self.started_flow_name,
        }

    @classmethod
    def from_dict(cls, d: dict) -> InterruptedSystemContext:
        return cls(
            step_id=d.get("step_id", ""),
            interrupted_flow_id=d.get("interrupted_flow_id", ""),
            interrupted_flow_name=d.get("interrupted_flow_name", ""),
            started_flow_id=d.get("started_flow_id", ""),
            started_flow_name=d.get("started_flow_name", ""),
        )


@dataclass(slots=True)
class ResumedSystemContext(SystemContext):
    """流程恢复提示 —— 契约 E：{{ context.resumed_flow_id }} {{ context.resumed_flow_name }}"""

    resumed_flow_id: str = ""
    resumed_flow_name: str = ""

    def __init__(self, step_id: str = "", resumed_flow_id: str = "", resumed_flow_name: str = ""):
        object.__setattr__(self, "flow_id", "system_task_resumed")
        object.__setattr__(self, "step_id", step_id)
        self.resumed_flow_id = resumed_flow_id
        self.resumed_flow_name = resumed_flow_name

    def to_dict(self) -> dict:
        return {
            **{"flow_id": self.flow_id, "step_id": self.step_id},
            "resumed_flow_id": self.resumed_flow_id,
            "resumed_flow_name": self.resumed_flow_name,
        }

    @classmethod
    def from_dict(cls, d: dict) -> ResumedSystemContext:
        return cls(
            step_id=d.get("step_id", ""),
            resumed_flow_id=d.get("resumed_flow_id", ""),
            resumed_flow_name=d.get("resumed_flow_name", ""),
        )


@dataclass(slots=True)
class CanceledSystemContext(SystemContext):
    """流程取消确认 —— 契约 E：{{ context.canceled_flow_id }} {{ context.canceled_flow_name }}"""

    canceled_flow_id: str = ""
    canceled_flow_name: str = ""

    def __init__(self, step_id: str = "", canceled_flow_id: str = "", canceled_flow_name: str = ""):
        object.__setattr__(self, "flow_id", "system_task_canceled")
        object.__setattr__(self, "step_id", step_id)
        self.canceled_flow_id = canceled_flow_id
        self.canceled_flow_name = canceled_flow_name

    def to_dict(self) -> dict:
        return {
            **{"flow_id": self.flow_id, "step_id": self.step_id},
            "canceled_flow_id": self.canceled_flow_id,
            "canceled_flow_name": self.canceled_flow_name,
        }

    @classmethod
    def from_dict(cls, d: dict) -> CanceledSystemContext:
        return cls(
            step_id=d.get("step_id", ""),
            canceled_flow_id=d.get("canceled_flow_id", ""),
            canceled_flow_name=d.get("canceled_flow_name", ""),
        )


@dataclass(slots=True)
class CollectedSystemContext(SystemContext):
    """槽位收集引导 —— 契约 E：response 字段存储追问文案，slot_name 为内部使用。"""

    response: dict = field(default_factory=dict)  # 契约 A: {text: str} 结构
    slot_name: str = ""

    def __init__(self, step_id: str = "", response: dict | None = None, slot_name: str = ""):
        object.__setattr__(self, "flow_id", "system_collect_information")
        object.__setattr__(self, "step_id", step_id)
        self.response = response or {}
        self.slot_name = slot_name

    def to_dict(self) -> dict:
        return {
            **{"flow_id": self.flow_id, "step_id": self.step_id},
            "response": self.response,
            "slot_name": self.slot_name,
        }

    @classmethod
    def from_dict(cls, d: dict) -> CollectedSystemContext:
        return cls(
            step_id=d.get("step_id", ""),
            response=d.get("response", {}),
            slot_name=d.get("slot_name", ""),
        )


@dataclass(slots=True)
class CannotHandleSystemContext(SystemContext):
    """无法处理兜底 —— 契约 E：{{ context.reason }}"""

    reason: str = ""

    def __init__(self, step_id: str = "", reason: str = ""):
        object.__setattr__(self, "flow_id", "system_cannot_handle")
        object.__setattr__(self, "step_id", step_id)
        self.reason = reason

    def to_dict(self) -> dict:
        return {
            **{"flow_id": self.flow_id, "step_id": self.step_id},
            "reason": self.reason,
        }

    @classmethod
    def from_dict(cls, d: dict) -> CannotHandleSystemContext:
        return cls(
            step_id=d.get("step_id", ""),
            reason=d.get("reason", ""),
        )


# ── 多态反序列化映射 ────────────────────────────────────────────

SYSTEM_CONTEXT_TO_CLASS: dict[str, type[SystemContext]] = {
    "system_task_started": StartedSystemContext,
    "system_task_interrupted": InterruptedSystemContext,
    "system_task_resumed": ResumedSystemContext,
    "system_task_canceled": CanceledSystemContext,
    "system_collect_information": CollectedSystemContext,
    "system_cannot_handle": CannotHandleSystemContext,
}
