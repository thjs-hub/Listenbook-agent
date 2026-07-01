"""Flow 流程引擎 —— 阶段 4 实现。

包含：
- flows.py    Flow / FlowSlot / FlowsList 数据模型
- steps.py    FlowStep 类型（start/collect/action/end）
- links.py    FlowLink 类型（static/condition/fallback）
- loader.py   FlowLoader YAML 加载器
- executor.py FlowExecutor 流程执行器
"""

from agent.task.flow.flows import Flow, FlowsList, FlowSlot
from agent.task.flow.loader import FlowLoader
from agent.task.flow.executor import FlowExecutor

__all__ = ["Flow", "FlowsList", "FlowSlot", "FlowLoader", "FlowExecutor"]
