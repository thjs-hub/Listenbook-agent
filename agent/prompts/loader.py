"""Prompt 模板加载器 —— 阶段 3.4 实现。

从 Jinja2 模板文件加载 Prompt，支持 lru_cache 缓存。
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

PROMPT_DIR = Path(__file__).parent / "jinja2"


@lru_cache(maxsize=16)
def load_prompt_template(name: str) -> str:
    """按名称加载 Prompt 模板。

    Args:
        name: 模板文件名（不含 .jinja2 后缀），如 "turn_plan"

    Returns:
        模板原始字符串，可被 Jinja2 Template() 或 LangChain PromptTemplate 使用。
    """
    file_path = PROMPT_DIR / f"{name}.jinja2"
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        available = [p.stem for p in PROMPT_DIR.glob("*.jinja2")]
        raise FileNotFoundError(
            f"Prompt template '{name}.jinja2' not found at {file_path}. "
            f"Available templates: {available}"
        ) from None
