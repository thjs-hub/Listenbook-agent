"""会员信息查询 Action —— 阶段 4.5 实现。"""

from __future__ import annotations

from typing import TYPE_CHECKING

from agent.infrastructure.http_client import api_client
from agent.task.action.base import ActionResult, BaseAction

if TYPE_CHECKING:
    from agent.domain.state import DialogueState


class ActionLookupMembership(BaseAction):
    """查会员信息：获取用户概要 + 拼接摘要文本。"""

    async def run(self, state: DialogueState, action_kwargs: dict | None = None) -> ActionResult:
        r = await api_client.get("/me", user_id=state.sender_id)
        if r.status_code != 200:
            return ActionResult(messages=[], slot_updates={
                "membership_summary": "暂无法获取会员信息，请稍后重试。"
            })

        data = r.json().get("data", {})
        member = data.get("member", {})
        wallet = data.get("wallet", {})

        level = member.get("memberLevel", "normal")
        status = member.get("memberStatus", "inactive")
        valid_from = member.get("validFrom", "")
        valid_to = member.get("validTo", "")
        balance = wallet.get("availableAmount", 0)

        summary = f"""会员信息：
等级：{level}
状态：{status}
有效期：{valid_from} 至 {valid_to}
账户余额：{balance} 元"""

        return ActionResult(messages=[], slot_updates={
            "member_level": level,
            "member_status": status,
            "valid_from": valid_from,
            "valid_to": valid_to,
            "wallet_balance": balance,
            "membership_summary": summary,
        })
