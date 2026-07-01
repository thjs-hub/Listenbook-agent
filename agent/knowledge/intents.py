"""知识意图清单 —— 阶段 5.4 实现。

定义 BookMate 听书平台的 7 个知识意图及其关联的知识提供者。
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class KnowledgeIntent:
    id: str
    description: str  # 给 LLM 看，用于意图匹配
    provider_ids: list[str]  # 关联的知识提供者 ID


KNOWLEDGE_INTENTS: dict[str, KnowledgeIntent] = {
    "content_info": KnowledgeIntent(
        id="content_info",
        description="用户咨询有声书、广播剧、知识课程、播客等内容信息",
        provider_ids=["content_api"],
    ),
    "membership_info": KnowledgeIntent(
        id="membership_info",
        description="用户咨询会员权益、会员等级、VIP有效期、积分余额等",
        provider_ids=["membership_api"],
    ),
    "order_info": KnowledgeIntent(
        id="order_info",
        description="用户咨询订单状态、支付情况、购买内容等",
        provider_ids=["order_api"],
    ),
    "playback_info": KnowledgeIntent(
        id="playback_info",
        description="用户咨询播放记录、收听进度等",
        provider_ids=["playback_api"],
    ),
    "refund_policy": KnowledgeIntent(
        id="refund_policy",
        description="用户咨询退款规则、退款条件、到账时间等",
        provider_ids=["faq"],
    ),
    "platform_rules": KnowledgeIntent(
        id="platform_rules",
        description="用户咨询使用指南、下载规则、版权说明等",
        provider_ids=["faq"],
    ),
    "general_help": KnowledgeIntent(
        id="general_help",
        description="用户咨询通用帮助",
        provider_ids=["faq"],
    ),
}
