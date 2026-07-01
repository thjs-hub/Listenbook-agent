"""Flow 数据模型 —— 阶段 4.1 实现。

Flow / FlowSlot / FlowsList：YAML 流程定义的内存表示。
"""

from __future__ import annotations

from dataclasses import dataclass, field

from agent.task.flow.steps import FlowStep


@dataclass
class FlowSlot:
    """流程所需的槽位定义。"""
    name: str
    type: str
    label: str = ""
    description: str = ""


@dataclass
class Flow:
    """一个业务流程的完整定义。"""
    flow_id: str
    flow_name: str
    description: str  # 给 LLM 看，用于路由判断
    steps: list[FlowStep] = field(default_factory=list)
    slots: dict[str, FlowSlot] = field(default_factory=dict)

    def get_step_by_id(self, step_id: str) -> FlowStep | None:
        for step in self.steps:
            if step.id == step_id:
                return step
        return None


@dataclass
class FlowsList:
    """所有已加载的 Flow 集合。"""
    flows: list[Flow] = field(default_factory=list)

    def get_flow_by_id(self, flow_id: str) -> Flow | None:
        for flow in self.flows:
            if flow.flow_id == flow_id:
                return flow
        return None

    def get_flow_descriptions(self) -> list[dict]:
        """返回 Flow 摘要列表，供 TurnPlanner LLM 路由使用。"""
        return [
            {"flow_id": f.flow_id, "flow_name": f.flow_name, "description": f.description}
            for f in self.flows
        ]
