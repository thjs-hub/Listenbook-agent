"""FlowStep 类型 —— 阶段 4.1 实现。

四种步骤类型：start / collect / action / end。
"""

from __future__ import annotations

from dataclasses import dataclass, field

from agent.task.flow.links import FlowLink


@dataclass
class FlowStep:
    """步骤基类。"""
    id: str
    type: str  # start / collect / action / end
    next: list[FlowLink] = field(default_factory=list)


@dataclass
class StartFlowStep(FlowStep):
    """起始步骤 —— 根据条件边路由到下一步。"""
    type: str = "start"


@dataclass
class EndFlowStep(FlowStep):
    """结束步骤 —— 结束当前流程。"""
    type: str = "end"


@dataclass
class CollectFlowStep(FlowStep):
    """收集步骤 —— 向用户追问缺失的槽位信息。

    契约 A：FlowExecutor 首次进入时激活 CollectedSystemContext，
    二次进入时（用户已回复）校验并写入槽位。
    """
    type: str = "collect"
    slot_name: str = ""       # 要收集的槽位名
    response: dict = field(default_factory=dict)  # 追问文案 {text: str}
    validate: dict | None = None  # 可选校验 {condition: str, failure_response: dict}


@dataclass
class ActionFlowStep(FlowStep):
    """动作步骤 —— 执行一个 Action（API 调用 / 模板渲染）。

    契约 A：FlowExecutor 读取 action (str) 和 args (dict|str)，
    ActionRunner 执行并返回 ActionResult。
    """
    type: str = "action"
    action: str = ""           # action 名称
    args: dict | str = field(default_factory=dict)  # action 参数
