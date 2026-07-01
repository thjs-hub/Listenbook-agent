"""业务 API HTTP 客户端。

封装对听书平台业务 API（端口 8000）的异步 HTTP 调用，
自动注入 X-User-Id 请求头传递用户身份。
"""

from __future__ import annotations

import httpx

from agent.config.settings import settings


class BusinessAPIClient:
    """听书平台业务 API 客户端。"""

    def __init__(self, base_url: str | None = None) -> None:
        self.base_url = base_url or settings.BUSINESS_API_BASE_URL
        self.client = httpx.AsyncClient(timeout=10.0)

    async def get(
        self, path: str, params: dict | None = None, user_id: str | None = None
    ) -> httpx.Response:
        headers = {"X-User-Id": user_id} if user_id else {}
        return await self.client.get(
            f"{self.base_url}{path}", params=params, headers=headers
        )

    async def post(
        self,
        path: str,
        json_data: dict | None = None,
        user_id: str | None = None,
    ) -> httpx.Response:
        headers = {"X-User-Id": user_id} if user_id else {}
        return await self.client.post(
            f"{self.base_url}{path}", json=json_data, headers=headers
        )

    async def close(self) -> None:
        await self.client.aclose()


api_client = BusinessAPIClient()
