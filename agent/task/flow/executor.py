"""FlowExecutor 流程执行器 —— 阶段 4.6 实现。

驱动 YAML 定义的 Flow：按 step 类型分发，推进到 action_listen 时停止。
"""

from __future__ import annotations

from dataclasses import asdict
from typing import TYPE_CHECKING

from agent.domain.contexts import CollectedSystemContext, TaskContext
from agent.domain.messages import BotMessage
from agent.task.action.base import ActionCall
from agent.task.flow.steps import (
    ActionFlowStep,
    CollectFlowStep,
    EndFlowStep,
    StartFlowStep,
)

if TYPE_CHECKING:
    from agent.domain.state import DialogueState
    from agent.task.action.runner import ActionRunner
    from agent.task.flow.flows import FlowsList


class FlowExecutor:
    """通用流程执行引擎。

    约定：
    - 外层循环 execute_flow：执行 action + 收集结果，直到 action_listen。
    - 内层循环 _advance_flow_until_action：推进 step，直到遇到 action 或 end。
    """

    async def execute_flow(
        self,
        state: DialogueState,
        flow_list: FlowsList,
        action_runner: ActionRunner,
    ) -> list[BotMessage]:
        final_messages: list[BotMessage] = []

        while True:
            action_call = self._advance_flow_until_action(state, flow_list)
            if action_call is None or action_call.action_name == "action_listen":
                break

            result = await action_runner.run(action_call, state)
            final_messages.extend(result.messages)
            state.set_slots(result.slot_updates)

        return final_messages

    # ── 内层循环 ────────────────────────────────────────────────

    def _advance_flow_until_action(
        self, state: DialogueState, flow_list: FlowsList
    ) -> ActionCall | None:
        """推进 step 直到遇到 action 或无法继续。"""
        while True:
            task = state.current_activating_task()
            if task is None:
                return ActionCall(action_name="action_listen")

            flow = flow_list.get_flow_by_id(task.flow_id)
            if flow is None:
                return ActionCall(action_name="action_listen")

            step = flow.get_step_by_id(task.step_id)
            if step is None:
                return ActionCall(action_name="action_listen")

            action_call = self._run_step(state, step, flow_list)
            if action_call is not None:
                return action_call

    # ── step 分发 ───────────────────────────────────────────────

    def _run_step(
        self, state: DialogueState, step, flow_list: FlowsList
    ) -> ActionCall | None:
        """按 step.type 分发处理。"""

        if isinstance(step, StartFlowStep):
            return self._handle_start(state, step)

        elif isinstance(step, EndFlowStep):
            return self._handle_end(state)

        elif isinstance(step, ActionFlowStep):
            return self._handle_action(state, step)

        elif isinstance(step, CollectFlowStep):
            return self._handle_collect(state, step, flow_list)

        return None

    # ── start ───────────────────────────────────────────────────

    def _handle_start(self, state: DialogueState, step: StartFlowStep) -> ActionCall | None:
        self._advance_step(state, step)
        return None

    # ── end ─────────────────────────────────────────────────────

    def _handle_end(self, state: DialogueState) -> ActionCall | None:
        # 系统流程结束→仅结束系统任务；业务任务继续
        if state.active_system_task is not None:
            state.end_activating_system_task()
            if state.resumed_interrupted_business_task():
                return None
            if state.current_activating_task() is not None:
                return None
            return ActionCall(action_name="action_listen")

        # 业务流程结束→结束业务任务并尝试恢复
        state.end_activating_task()
        if state.resumed_interrupted_business_task():
            return None
        if state.current_activating_task() is not None:
            return None
        return ActionCall(action_name="action_listen")

    # ── action ──────────────────────────────────────────────────

    def _handle_action(self, state: DialogueState, step: ActionFlowStep) -> ActionCall | None:
        # args 如果是 context.response 引用，需要解析
        args = step.args
        if isinstance(args, dict) and args.get("_ref") == "context.response":
            if state.active_system_task and isinstance(
                state.active_system_task, CollectedSystemContext
            ):
                args = state.active_system_task.response
        self._advance_step(state, step)
        return ActionCall(action_name=step.action, action_kwargs=args if isinstance(args, dict) else None)

    # ── collect ─────────────────────────────────────────────────

    def _handle_collect(
        self, state: DialogueState, step: CollectFlowStep, flow_list: FlowsList
    ) -> ActionCall | None:
        task = state.current_activating_task()
        if not isinstance(task, TaskContext):
            return ActionCall(action_name="action_listen")

        # 槽位已有值 → 校验
        if step.slot_name in task.slots and task.slots[step.slot_name]:
            if step.validate and not self._eval_condition(state, step.validate.get("condition", "")):
                state.remove_slot(step.slot_name)
                failure_resp = step.validate.get("failure_response", step.response)
                return ActionCall(action_name="action_response", action_kwargs=failure_resp)
            self._advance_step(state, step)
            return None

        # 槽位无值 → 激活收集系统流程
        ctx = CollectedSystemContext(
            step_id="ask",
            response=step.response,
            slot_name=step.slot_name,
        )
        state.start_active_system_task(ctx)
        # 重新获取当前 flow 并推进系统流程
        sys_flow = flow_list.get_flow_by_id(ctx.flow_id)
        if sys_flow:
            state.active_system_task.step_id = sys_flow.steps[0].id  # start step
        return None

    # ── 条件评估（契约 D）──────────────────────────────────────

    def _eval_condition(self, state: DialogueState, condition: str) -> bool:
        if not condition:
            return True
        data = {
            "slots": state.active_task.slots if state.active_task else {},
            "context": (
                asdict(state.active_system_task) if state.active_system_task else {}
            ),
        }
        try:
            return bool(eval(condition, {"__builtins__": {}}, data))
        except Exception as e:
            import logging
            logging.getLogger("FlowExecutor").warning(
                "Condition eval failed: %r — %s", condition, e
            )
            return False

    # ── step 推进 ──────────────────────────────────────────────

    def _advance_step(self, state: DialogueState, step) -> None:
        """根据 step.next 中的 Link 判断下一步 step_id。"""
        task = state.current_activating_task()
        if task is None:
            return

        target = self._resolve_next_step(state, step.next)
        if target:
            task.step_id = target

    def _resolve_next_step(self, state: DialogueState, links: list) -> str | None:
        """按优先级评估 Link：条件边 → 兜底边 → 静态边。"""
        if not links:
            return None

        for link in links:
            from agent.task.flow.links import FlowStepConditionLink
            if isinstance(link, FlowStepConditionLink):
                if self._eval_condition(state, link.condition):
                    return link.target

        for link in links:
            from agent.task.flow.links import FlowStepFallbackLink
            if isinstance(link, FlowStepFallbackLink):
                return link.target

        for link in links:
            from agent.task.flow.links import FlowStepStaticLink
            if isinstance(link, FlowStepStaticLink):
                return link.target

        return None
