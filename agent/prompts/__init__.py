"""Prompt 模板管理 —— 阶段 3.4 实现。

包含：
- loader.py Prompt 加载器（lru_cache 缓存）
- jinja2/    Jinja2 模板文件
"""

from agent.prompts.loader import load_prompt_template

__all__ = ["load_prompt_template"]
