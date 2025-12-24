# -*- coding: utf-8 -*-
"""
配置模块
包含系统配置和大模型配置
"""

from .settings import settings
from .llm_config import LLMConfig, get_llm_client

__all__ = ["settings", "LLMConfig", "get_llm_client"]
