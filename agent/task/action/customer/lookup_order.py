"""订单查询 Action —— 阶段 4.5 实现。"""

from __future__ import annotations

from typing import TYPE_CHECKING

from agent.infrastructure.http_client import api_client
from agent.task.action.base import ActionResult, BaseAction
from agent.task.action.customer.shared import match_order_by_identifier

if TYPE_CHECKING:
    from agent.domain.state import DialogueState


class ActionLookupOrder(BaseAction):
    """查订单：匹配订单号 → 获取详情 → 回填槽位。"""

    async def run(self, state: DialogueState, action_kwargs: dict | None = None) -> ActionResult:
        identifier = state.active_task.slots.get("order_identifier", "")

        matched = await match_order_by_identifier(identifier, state.sender_id)
        if not matched:
            return ActionResult(messages=[], slot_updates={
                "order_query_error": f"未找到订单 {identifier}"
            })

        order_id = matched.get("orderId") or matched.get("order_id")
        detail = await api_client.get(f"/orders/{order_id}", user_id=state.sender_id)
        if detail.status_code != 200:
            return ActionResult(messages=[], slot_updates={
                "order_query_error": f"无法获取订单详情: {identifier}"
            })

        data = detail.json().get("data", {})
        order = data.get("order", data)
        items = data.get("items", [])
        payments = data.get("payments", [])
        refunds = data.get("refunds", [])

        return ActionResult(messages=[], slot_updates={
            "order_id": order.get("orderId", order_id),
            "order_no": order.get("orderNo", identifier),
            "order_type": order.get("orderType", ""),
            "order_status": order.get("orderStatus", ""),
            "payable_amount": order.get("payableAmount", 0),
            "paid_at": order.get("paidAt", ""),
            "created_at": order.get("createdAt", ""),
            "item_list": ", ".join(i.get("itemName", "") for i in items),
            "payment_channel": payments[0].get("paymentChannel", "") if payments else "",
            "payment_status": payments[0].get("paymentStatus", "") if payments else "",
            "refund_no": refunds[0].get("refundNo", "") if refunds else "",
            "refund_status": refunds[0].get("refundStatus", "") if refunds else "",
        })
