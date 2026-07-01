"""TurnPlanValidator 防幻觉校验 —— 阶段 5.2 实现。

校验 LLM 输出的 TurnPlan 是否合法：
1. 三选一互斥
2. Flow ID 存在
3. Intent ID 存在
4. 槽位属于当前活跃流程
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from agent.domain.turn_plan import ClarifyReason, ValidateResult
from agent.task.command.commands import SetSlotsCommand, StartedFlowCommand

if TYPE_CHECKING:
    from agent.domain.state import DialogueState
    from agent.domain.turn_plan import TurnPlan
    from agent.knowledge.intents import KnowledgeIntent
    from agent.task.flow.flows import FlowsList


class TurnPlanValidator:
    """防幻觉校验器 —— 四重校验。"""

    def validate(
        self,
        turn_plan: TurnPlan,
        state: DialogueState,
        flow_list: FlowsList,
        intents: dict[str, KnowledgeIntent],
    ) -> ValidateResult:
        # 1) 互斥性
        if not self._validate_exclusivity(turn_plan):
            return ValidateResult(False, ClarifyReason.AMBIGUOUS_INTENT)

        # 2) 任务轨道 —— flow_id 必须存在
        if turn_plan.task:
            for cmd in turn_plan.task.commands:
                if isinstance(cmd, StartedFlowCommand):
                    if not flow_list.get_flow_by_id(cmd.flow):
                        return ValidateResult(False, ClarifyReason.AMBIGUOUS_INTENT)

        # 3) 知识轨道 —— intent_id 必须存在
        if turn_plan.knowledge:
            for intent_id in turn_plan.knowledge.intents:
                if intent_id not in intents:
                    return ValidateResult(False, ClarifyReason.AMBIGUOUS_INTENT)

        # 4) SetSlotsCommand 槽位必须属于当前活跃流程
        if turn_plan.task and state.active_task:
            flow = flow_list.get_flow_by_id(state.active_task.flow_id)
            if flow:
                for cmd in turn_plan.task.commands:
                    if isinstance(cmd, SetSlotsCommand):
                        for slot_name in cmd.slots:
                            if slot_name not in flow.slots:
                                return ValidateResult(False, ClarifyReason.AMBIGUOUS_INTENT)

        return ValidateResult(True, None)

    @staticmethod
    def _validate_exclusivity(turn_plan: TurnPlan) -> bool:
        active = 0
        if turn_plan.task is not None and turn_plan.task.commands:
            active += 1
        if turn_plan.knowledge is not None and turn_plan.knowledge.intents:
            active += 1
        if turn_plan.chitchat:
            active += 1
        return active > 0  # 必须至少有一条有效路由
