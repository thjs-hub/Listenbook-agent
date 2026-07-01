"""Agent 模块配置管理。

通过 python-dotenv 加载 .env 文件中的环境变量，提供全局 settings 单例。
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent.parent

load_dotenv(ROOT_DIR / ".env")

FLOW_CONFIG_DIR = ROOT_DIR / "flow_config"
STATIC_DIR = ROOT_DIR / "static"


class Settings:
    """Agent 全局配置。"""

    # ---- LLM ----
    LLM_API_KEY: str = os.getenv("LLM_API_KEY", "")
    LLM_BASE_URL: str = os.getenv(
        "LLM_BASE_URL", "https://api.openai.com/v1"
    )
    LLM_MODEL: str = os.getenv("LLM_MODEL", "qwen-plus")
    LLM_TEMPERATURE: float = 0.1

    # ---- 业务 API ----
    BUSINESS_API_BASE_URL: str = os.getenv(
        "BUSINESS_API_BASE_URL", "http://127.0.0.1:8000/api/v1"
    )

    # ---- 服务 ----
    APP_HOST: str = "0.0.0.0"
    AGENT_PORT: int = int(os.getenv("AGENT_PORT", "8001"))
    APP_PORT: int = AGENT_PORT  # 向后兼容别名

    # ---- 数据库 ----
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        f"mysql+asyncmy://{os.getenv('DB_USER', 'root')}:{os.getenv('DB_PASSWORD', '')}"
        f"@{os.getenv('DB_HOST', '127.0.0.1')}:{os.getenv('DB_PORT', '3306')}"
        f"/{os.getenv('DB_NAME', 'audio')}",
    )

    # ---- 会话超时（秒） ----
    SESSION_TIMEOUT: int = int(os.getenv("SESSION_TIMEOUT", "3600"))


settings = Settings()
