"""退款提交 Action —— 阶段 4.5 实现。"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from agent.infrastructure.http_client import api_client
from agent.task.action.base import ActionResult, BaseAction

if TYPE_CHECKING:
    from agent.domain.state import DialogueState


class ActionSubmitRefund(BaseAction):
    """提交退款申请。"""

    async def run(self, state: DialogueState, action_kwargs: dict | None = None) -> ActionResult:
        payment_id = state.active_task.slots.get("payment_id")
        refund_reason = state.active_task.slots.get("refund_reason", "")
        items_json = state.active_task.slots.get("order_item_list_json", "[]")

        try:
            items = json.loads(items_json) if isinstance(items_json, str) else items_json
        except json.JSONDecodeError:
            items = []

        refund_items = [
            {"orderItemId": i.get("orderItemId"), "refundQuantity": 1, "refundAmount": i.get("payableAmount", 0)}
            for i in items
        ]

        r = await api_client.post("/refunds", json_data={
            "paymentId": payment_id,
            "refundReason": refund_reason,
            "items": refund_items,
        }, user_id=state.sender_id)

        if r.status_code not in (200, 201):
            return ActionResult(messages=[], slot_updates={
                "refund_error": f"退款提交失败(HTTP {r.status_code})"
            })

        data = r.json().get("data", {})
        return ActionResult(messages=[], slot_updates={
            "refund_no": data.get("refundNo", ""),
            "refund_status": data.get("refundStatus", "requested"),
            "refund_amount": data.get("refundAmount", 0),
        })
