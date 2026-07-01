"""TaskHandler 任务处理器 —— 阶段 4.8 实现。

串联 CommandProcessor 和 FlowExecutor：命令处理 → 流程推进。
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from agent.domain.state import DialogueState
    from agent.domain.messages import BotMessage
    from agent.task.command.commands import Command
    from agent.task.command.processor import CommandProcessor
    from agent.task.flow.executor import FlowExecutor
    from agent.task.flow.flows import FlowsList
    from agent.task.action.runner import ActionRunner


class TaskHandler:
    """任务处理器 —— 命令处理 → 流程推进。

    流程：
    1. CommandProcessor.run() 更新 DialogueState
    2. FlowExecutor.execute_flow() 推进 step 并产生 BotMessage
    """

    def __init__(
        self,
        flow_list: FlowsList,
        command_processor: CommandProcessor,
        executor: FlowExecutor,
        action_runner: ActionRunner,
    ) -> None:
        self.flow_list = flow_list
        self.command_processor = command_processor
        self.flow_executor = executor
        self.action_runner = action_runner

    async def hand(
        self, state: DialogueState, commands: list[Command]
    ) -> list[BotMessage]:
        """处理一批 Command → 推进流程 → 返回 BotMessage 列表。"""
        self.command_processor.run(state, self.flow_list, commands)
        return await self.flow_executor.execute_flow(
            state, self.flow_list, self.action_runner
        )
