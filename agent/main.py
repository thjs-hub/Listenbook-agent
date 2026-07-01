"""客服服务入口。

启动方式：uv run -m agent.main
"""

from __future__ import annotations

import uvicorn

from agent.api.app import create_app
from agent.config.settings import settings

app = create_app()

if __name__ == "__main__":
    uvicorn.run(app, host=settings.APP_HOST, port=settings.AGENT_PORT)
