"""FlowLink 类型 —— 阶段 4.1 实现。

三种跳转边：静态 / 条件 / 兜底。
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class FlowLink:
    """跳转边基类。"""
    target: str


@dataclass
class FlowStepStaticLink(FlowLink):
    """无条件静态跳转。"""
    pass


@dataclass
class FlowStepConditionLink(FlowLink):
    """条件跳转 —— condition 由 FlowExecutor._eval_condition() 执行。

    契约 D：condition 表达式中只能引用 slots 和 context 两个变量。
    """
    condition: str = ""


@dataclass
class FlowStepFallbackLink(FlowLink):
    """兜底跳转 —— 所有条件都不满足时使用。"""
    pass
