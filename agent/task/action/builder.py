"""Action 注册构建器 —— 阶段 4.5 实现。

build_action_runner() 注册所有内置和业务 Action 并返回 ActionRunner。
"""

from __future__ import annotations

from agent.task.action.register import ActionRegister
from agent.task.action.runner import ActionRunner
from agent.task.action.builtin.listener import ActionListener
from agent.task.action.builtin.response import ActionResponse
from agent.task.action.customer.lookup_order import ActionLookupOrder
from agent.task.action.customer.lookup_playback import ActionLookupPlayback
from agent.task.action.customer.lookup_membership import ActionLookupMembership
from agent.task.action.customer.verify_refundable import ActionVerifyRefundable
from agent.task.action.customer.submit_refund import ActionSubmitRefund
from agent.task.action.customer.map_ticket_type import ActionMapTicketType
from agent.task.action.customer.check_order_context import ActionCheckOrderContext
from agent.task.action.customer.resolve_order_id import ActionResolveOrderId
from agent.task.action.customer.submit_ticket import ActionSubmitTicket


def build_action_runner() -> ActionRunner:
    registry = ActionRegister()

    # 内置 Action
    registry.register("action_response", ActionResponse())
    registry.register("action_listen", ActionListener())

    # 业务 Action
    registry.register("action_lookup_order", ActionLookupOrder())
    registry.register("action_lookup_playback", ActionLookupPlayback())
    registry.register("action_lookup_membership", ActionLookupMembership())
    registry.register("action_verify_refundable", ActionVerifyRefundable())
    registry.register("action_submit_refund", ActionSubmitRefund())
    registry.register("action_map_ticket_type", ActionMapTicketType())
    registry.register("action_check_order_context", ActionCheckOrderContext())
    registry.register("action_resolve_order_id", ActionResolveOrderId())
    registry.register("action_submit_ticket", ActionSubmitTicket())

    return ActionRunner(registry)
