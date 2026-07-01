"""领域模型层 —— 阶段 2 实现。

核心数据结构：
- messages.py  消息模型（FocusedObject, UserMessage, BotMessage 等）
- contexts.py  流程上下文模型（TaskContext, SystemContext + 6 子类）
- state.py     对话状态聚合根（Turn, Session, DialogueState）
- turn_plan.py TurnPlan 路由决策模型（TurnPlan, TaskRouting 等）
"""

from agent.domain.contexts import (
    CanceledSystemContext,
    CannotHandleSystemContext,
    CollectedSystemContext,
    InterruptedSystemContext,
    ResumedSystemContext,
    StartedSystemContext,
    SystemContext,
    TaskContext,
)
from agent.domain.messages import (
    BotMessage,
    ChatHistoryMessage,
    FocusedObject,
    MessageType,
    ProcessResult,
    UserMessage,
)
from agent.domain.state import DialogueState, Session, Turn
from agent.domain.turn_plan import (
    ClarifyReason,
    CommandRef,
    KnowledgeRouting,
    TaskRouting,
    TurnPlan,
    ValidateResult,
)

__all__ = [
    # messages
    "BotMessage",
    "ChatHistoryMessage",
    "FocusedObject",
    "MessageType",
    "ProcessResult",
    "UserMessage",
    # contexts
    "CanceledSystemContext",
    "CannotHandleSystemContext",
    "CollectedSystemContext",
    "InterruptedSystemContext",
    "ResumedSystemContext",
    "StartedSystemContext",
    "SystemContext",
    "TaskContext",
    # state
    "DialogueState",
    "Session",
    "Turn",
    # turn_plan
    "ClarifyReason",
    "CommandRef",
    "KnowledgeRouting",
    "TaskRouting",
    "TurnPlan",
    "ValidateResult",
]
