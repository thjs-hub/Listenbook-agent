"""业务 Action 公共辅助函数 —— 阶段 4.5 实现。"""

from __future__ import annotations

from agent.infrastructure.http_client import api_client


async def match_order_by_identifier(identifier: str, user_id: str) -> dict | None:
    """通过订单号或数字 ID 匹配用户订单，返回订单概要 dict 或 None。"""
    r = await api_client.get("/orders", params={"pageSize": 100}, user_id=user_id)
    if r.status_code != 200:
        return None
    orders = r.json().get("data", {}).get("list", [])
    for o in orders:
        if o["orderNo"] == identifier:
            return o
    if identifier.isdigit():
        r = await api_client.get(f"/orders/{identifier}", user_id=user_id)
        if r.status_code == 200:
            data = r.json().get("data", {})
            return data.get("order", data)
    return None


async def get_order_detail(order_id: int, user_id: str) -> dict | None:
    """获取订单完整详情。"""
    r = await api_client.get(f"/orders/{order_id}", user_id=user_id)
    if r.status_code != 200:
        return None
    return r.json().get("data", {})
