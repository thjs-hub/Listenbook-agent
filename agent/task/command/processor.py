"""CommandProcessor 命令处理器 —— 阶段 4.7 实现。

处理四种 Command：StartFlow / SetSlots / ResumeFlow / CancelFlow。
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from agent.domain.contexts import (
    CanceledSystemContext,
    InterruptedSystemContext,
    ResumedSystemContext,
    StartedSystemContext,
    TaskContext,
)
from agent.task.command.commands import (
    CancelFlowCommand,
    Command,
    ResumedFlowCommand,
    SetSlotsCommand,
    StartedFlowCommand,
)

if TYPE_CHECKING:
    from agent.domain.state import DialogueState
    from agent.task.flow.flows import FlowsList


class CommandProcessor:
    """将 Command 转换为 DialogueState 操作。"""

    def run(self, state: DialogueState, flow_list: FlowsList, commands: list[Command]) -> None:
        for command in commands:
            self._apply(command, state, flow_list)

    def _apply(self, command: Command, state: DialogueState, flow_list: FlowsList) -> None:
        if isinstance(command, StartedFlowCommand):
            self._process_start_flow(command, state, flow_list)
        elif isinstance(command, SetSlotsCommand):
            state.set_slots(command.slots)
        elif isinstance(command, ResumedFlowCommand):
            self._process_resume_flow(command, state, flow_list)
        elif isinstance(command, CancelFlowCommand):
            self._process_cancel_flow(state, flow_list)

    # ── start_flow ──────────────────────────────────────────────

    def _process_start_flow(
        self, command: StartedFlowCommand, state: DialogueState, flow_list: FlowsList
    ) -> None:
        flow = flow_list.get_flow_by_id(command.flow)
        if flow is None:
            return

        # 结束当前系统流程
        state.end_activating_system_task()

        current = state.active_task

        # 相同流程 → 幂等
        if current is not None and current.flow_id == command.flow:
            return

        # 不同流程 → 中断当前，检查栈中是否已有目标
        if current is not None:
            state.interrupted_activating_task()
            if state.resumed_interrupted_business_task(command.flow):
                ctx = InterruptedSystemContext(
                    step_id="acknowledge",
                    interrupted_flow_id=current.flow_id,
                    interrupted_flow_name=self._flow_name(current.flow_id, flow_list),
                    started_flow_id=command.flow,
                    started_flow_name=flow.flow_name,
                )
                state.start_active_system_task(ctx)
                return
            # 栈中没有，创建新任务
            self._create_new_task(state, command, flow, flow_list)
            ctx = InterruptedSystemContext(
                step_id="acknowledge",
                interrupted_flow_id=current.flow_id,
                interrupted_flow_name=self._flow_name(current.flow_id, flow_list),
                started_flow_id=command.flow,
                started_flow_name=flow.flow_name,
            )
            state.start_active_system_task(ctx)
            return

        # 无活跃任务 → 检查栈中是否已有
        if state.resumed_interrupted_business_task(command.flow):
            ctx = ResumedSystemContext(
                step_id="acknowledge",
                resumed_flow_id=command.flow,
                resumed_flow_name=flow.flow_name,
            )
            state.start_active_system_task(ctx)
            return

        # 创建新任务
        self._create_new_task(state, command, flow, flow_list)
        ctx = StartedSystemContext(
            step_id="acknowledge",
            started_flow_id=command.flow,
            started_flow_name=flow.flow_name,
        )
        state.start_active_system_task(ctx)

    def _create_new_task(self, state: DialogueState, command: StartedFlowCommand, flow, flow_list: FlowsList) -> None:
        first_step = flow.steps[0] if flow.steps else None
        step_id = first_step.id if first_step else "start"
        state.start_active_business_task(TaskContext(
            flow_id=command.flow,
            step_id=step_id,
        ))

    # ── cancel_flow ─────────────────────────────────────────────

    def _process_cancel_flow(self, state: DialogueState, flow_list: FlowsList) -> None:
        flow_name = ""
        if state.active_task:
            flow_name = self._flow_name(state.active_task.flow_id, flow_list)
        state.end_activating_task()
        # 注意：不清理 interrupted_active_tasks 栈——中断的流程可在之后恢复
        ctx = CanceledSystemContext(
            step_id="acknowledge",
            canceled_flow_id=flow_name,
            canceled_flow_name=flow_name,
        )
        state.start_active_system_task(ctx)

    # ── resume_flow ─────────────────────────────────────────────

    def _process_resume_flow(
        self, command: ResumedFlowCommand, state: DialogueState, flow_list: FlowsList
    ) -> None:
        current = state.active_task
        if current is not None:
            state.interrupted_activating_task()

        ok = state.resumed_interrupted_business_task(command.flow)
        if not ok:
            return

        resumed_flow_id = state.active_task.flow_id if state.active_task else (command.flow or "")
        resumed_flow_name = self._flow_name(resumed_flow_id, flow_list)
        ctx = ResumedSystemContext(
            step_id="acknowledge",
            resumed_flow_id=resumed_flow_id,
            resumed_flow_name=resumed_flow_name,
        )
        state.start_active_system_task(ctx)

    # ── helper ──────────────────────────────────────────────────

    @staticmethod
    def _flow_name(flow_id: str, flow_list: FlowsList) -> str:
        flow = flow_list.get_flow_by_id(flow_id)
        return flow.flow_name if flow else flow_id
