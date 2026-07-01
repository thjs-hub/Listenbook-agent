"""BookMate 听书知识提供者 —— 阶段 5.4 实现。

通过业务 API 检索信息。
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from agent.infrastructure.http_client import api_client
from agent.knowledge.providers.base import BaseKnowledgeProvider

if TYPE_CHECKING:
    from agent.domain.state import DialogueState


class ContentAPIProvider(BaseKnowledgeProvider):
    provider_id = "content_api"

    async def retrieve(self, state: DialogueState) -> list[str]:
        user_text = state.pending_turn.user_message.text if state.pending_turn else ""
        chunks: list[str] = []
        if user_text:
            try:
                r = await api_client.get("/search", params={
                    "keyword": user_text, "searchType": "album", "pageSize": 5
                })
                items = r.json().get("data", {}).get("list", [])
                for item in items[:3]:
                    title = item.get("title", item.get("albumTitle", ""))
                    summary = item.get("summary", "")
                    rating = item.get("ratingScore", item.get("rating", ""))
                    chunks.append(f"《{title}》评分{rating}：{summary}" if rating else f"《{title}》：{summary}")
            except Exception:
                pass
        return chunks


class MembershipAPIProvider(BaseKnowledgeProvider):
    provider_id = "membership_api"

    async def retrieve(self, state: DialogueState) -> list[str]:
        try:
            r = await api_client.get("/me", user_id=state.sender_id)
            data = r.json().get("data", {})
            member = data.get("member", {})
            wallet = data.get("wallet", {})
            return [
                f"会员等级：{member.get('memberLevel', 'normal')}，"
                f"状态：{member.get('memberStatus', 'inactive')}，"
                f"到期：{member.get('validTo', '')}，"
                f"账户余额：{wallet.get('availableAmount', 0)}元"
            ]
        except Exception:
            return []


class OrderAPIProvider(BaseKnowledgeProvider):
    provider_id = "order_api"

    async def retrieve(self, state: DialogueState) -> list[str]:
        try:
            r = await api_client.get("/orders", params={"pageSize": 5}, user_id=state.sender_id)
            items = r.json().get("data", {}).get("list", [])
            return [
                f"订单 {o.get('orderNo', '')}：{o.get('orderStatus', '')}，"
                f"金额{o.get('payableAmount', 0)}元"
                for o in items[:5]
            ]
        except Exception:
            return []


class PlaybackAPIProvider(BaseKnowledgeProvider):
    provider_id = "playback_api"

    async def retrieve(self, state: DialogueState) -> list[str]:
        try:
            r = await api_client.get("/listening-progress", params={
                "pageSize": 5
            }, user_id=state.sender_id)
            items = r.json().get("data", {}).get("list", [])
            return [
                f"《{i.get('albumTitle', '')}》- {i.get('trackTitle', '')}，"
                f"进度{i.get('positionSeconds', 0)}秒，{i.get('lastPlayedAt', '')}"
                for i in items
            ]
        except Exception:
            return []


class FAQProvider(BaseKnowledgeProvider):
    provider_id = "faq"

    _FAQ_ENTRIES: dict[str, str] = {
        "退款": "付费内容在购买后7天内且未听完可申请退款，款项3-5个工作日退回。",
        "会员": "VIP会员可免费收听会员专区全部内容，SVIP额外享受高清音质和免广告权益。",
        "下载": "VIP会员可下载内容离线收听，下载有效期与会员有效期一致。",
        "版权": "BookMate 平台所有内容均已取得正版授权，未经授权不得转载或二次传播。",
        "播放": "如果遇到播放问题，请检查网络连接或尝试切换音质。iOS/Android用户请确保App为最新版本。",
    }

    async def retrieve(self, state: DialogueState) -> list[str]:
        user_text = state.pending_turn.user_message.text if state.pending_turn else ""
        results: list[str] = []
        for keyword, answer in self._FAQ_ENTRIES.items():
            if keyword in user_text:
                results.append(answer)
        return results[:3]
