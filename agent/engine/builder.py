"""EngineBuilder 依赖组装 —— 阶段 5.7 实现。

将 DialogueEngine 的所有依赖组件组装在一起。
"""

from __future__ import annotations

from agent.chitchat.handler import ChitChatHandler
from agent.chitchat.responder import ChitChatResponder
from agent.clarify.responder import ClarifyResponder
from agent.config.settings import FLOW_CONFIG_DIR
from agent.engine.dialogue_engine import DialogueEngine
from agent.knowledge.handler import KnowledgeHandler
from agent.knowledge.intents import KNOWLEDGE_INTENTS
from agent.knowledge.providers.bookmate_knowledge import (
    ContentAPIProvider,
    FAQProvider,
    MembershipAPIProvider,
    OrderAPIProvider,
    PlaybackAPIProvider,
)
from agent.knowledge.providers.registry import KnowledgeProviderRegistry
from agent.knowledge.responder import KnowledgeResponder
from agent.plan.planner import TurnPlanner
from agent.plan.validator import TurnPlanValidator
from agent.task.action.builder import build_action_runner
from agent.task.command.processor import CommandProcessor
from agent.task.flow.executor import FlowExecutor
from agent.task.flow.loader import FlowLoader
from agent.task.handler import TaskHandler


def build_dialogue_engine() -> DialogueEngine:
    """组装完整的 DialogueEngine 及其所有依赖。"""

    # Flow 配置
    flow_list = FlowLoader().load_many_yaml([
        FLOW_CONFIG_DIR / "system_flows.yml",
        FLOW_CONFIG_DIR / "user_flows.yml",
    ])

    # Action
    action_runner = build_action_runner()

    # Task 轨道
    task_handler = TaskHandler(
        flow_list=flow_list,
        command_processor=CommandProcessor(),
        executor=FlowExecutor(),
        action_runner=action_runner,
    )

    # Knowledge 轨道
    knowledge_registry = KnowledgeProviderRegistry([
        ContentAPIProvider(),
        MembershipAPIProvider(),
        OrderAPIProvider(),
        PlaybackAPIProvider(),
        FAQProvider(),
    ])

    knowledge_handler = KnowledgeHandler(
        intents=KNOWLEDGE_INTENTS,
        registry=knowledge_registry,
        responder=KnowledgeResponder(),
    )

    # Chitchat 轨道
    chitchat_handler = ChitChatHandler(responder=ChitChatResponder())

    # 组装引擎
    return DialogueEngine(
        planner=TurnPlanner(),
        turn_plan_validator=TurnPlanValidator(),
        task_handler=task_handler,
        knowledge_handler=knowledge_handler,
        chitchat_handler=chitchat_handler,
        clarify_responder=ClarifyResponder(),
        flow_list=flow_list,
        intents=KNOWLEDGE_INTENTS,
    )
