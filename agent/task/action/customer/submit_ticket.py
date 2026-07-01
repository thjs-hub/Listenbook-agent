"""工单提交 Action —— 阶段 4.5 实现。"""

from __future__ import annotations

from typing import TYPE_CHECKING

from agent.infrastructure.http_client import api_client
from agent.task.action.base import ActionResult, BaseAction

if TYPE_CHECKING:
    from agent.domain.state import DialogueState


class ActionSubmitTicket(BaseAction):
    """提交客服工单。"""

    async def run(self, state: DialogueState, action_kwargs: dict | None = None) -> ActionResult:
        ticket_type_api = state.active_task.slots.get("ticket_type_api", "other")
        related_order_id = state.active_task.slots.get("related_order_id")
        problem = state.active_task.slots.get("problem_description", "")
        ticket_type_name = state.active_task.slots.get("ticket_type", "")

        body: dict = {
            "ticketType": ticket_type_api,
            "ticketTitle": f"{ticket_type_name} - {problem[:30]}",
            "ticketContent": problem,
        }

        if related_order_id:
            body["relatedType"] = "content_order"
            body["relatedId"] = related_order_id
        else:
            body["relatedType"] = "none"

        r = await api_client.post("/support-tickets", json_data=body, user_id=state.sender_id)

        if r.status_code not in (200, 201):
            return ActionResult(messages=[], slot_updates={
                "ticket_error": f"工单提交失败(HTTP {r.status_code})"
            })

        data = r.json().get("data", {})
        return ActionResult(messages=[], slot_updates={
            "ticket_no": data.get("ticketNo", ""),
            "ticket_status": data.get("ticketStatus", "submitted"),
        })
