# -*- coding: utf-8 -*-
"""
大模型配置管理
支持多种大模型提供商的统一接口
"""

from typing import Optional, Dict, Any, Union
from enum import Enum
from dataclasses import dataclass
from functools import lru_cache

from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain_community.chat_models import ChatOllama
from langchain_core.language_models import BaseChatModel

from .settings import settings


class LLMProvider(str, Enum):
    """大模型提供商枚举"""
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    QWEN = "qwen"
    LOCAL = "local"


@dataclass
class LLMConfig:
    """大模型配置类"""
    provider: LLMProvider
    api_key: Optional[str] = None
    model: str = ""
    base_url: Optional[str] = None
    temperature: float = 0.7
    max_tokens: int = 2000
    timeout: int = 30
    
    @classmethod
    def from_provider(cls, provider: Union[str, LLMProvider]) -> "LLMConfig":
        """根据提供商创建配置"""
        if isinstance(provider, str):
            provider = LLMProvider(provider)
        
        if provider == LLMProvider.OPENAI:
            return cls(
                provider=provider,
                api_key=settings.openai_api_key,
                model=settings.openai_model,
                base_url=settings.openai_base_url,
            )
        elif provider == LLMProvider.ANTHROPIC:
            return cls(
                provider=provider,
                api_key=settings.anthropic_api_key,
                model=settings.anthropic_model,
            )
        elif provider == LLMProvider.QWEN:
            return cls(
                provider=provider,
                api_key=settings.qwen_api_key,
                model=settings.qwen_model,
                base_url=settings.qwen_base_url,
            )
        elif provider == LLMProvider.LOCAL:
            return cls(
                provider=provider,
                model=settings.local_model_name,
                base_url=settings.local_model_url,
            )
        else:
            raise ValueError(f"不支持的LLM提供商: {provider}")


def create_llm_client(config: LLMConfig) -> BaseChatModel:
    """
    根据配置创建LLM客户端
    
    Args:
        config: LLM配置
        
    Returns:
        LangChain Chat模型实例
    """
    if config.provider == LLMProvider.OPENAI:
        return ChatOpenAI(
            api_key=config.api_key,
            model=config.model,
            base_url=config.base_url,
            temperature=config.temperature,
            max_tokens=config.max_tokens,
            timeout=config.timeout,
        )
    
    elif config.provider == LLMProvider.ANTHROPIC:
        return ChatAnthropic(
            api_key=config.api_key,
            model=config.model,
            temperature=config.temperature,
            max_tokens=config.max_tokens,
            timeout=config.timeout,
        )
    
    elif config.provider == LLMProvider.QWEN:
        # 通义千问使用OpenAI兼容接口
        return ChatOpenAI(
            api_key=config.api_key,
            model=config.model,
            base_url=config.base_url,
            temperature=config.temperature,
            max_tokens=config.max_tokens,
            timeout=config.timeout,
        )
    
    elif config.provider == LLMProvider.LOCAL:
        return ChatOllama(
            model=config.model,
            base_url=config.base_url,
            temperature=config.temperature,
        )
    
    else:
        raise ValueError(f"不支持的LLM提供商: {config.provider}")


@lru_cache()
def get_llm_client(
    provider: Optional[str] = None,
    temperature: float = 0.7,
    max_tokens: int = 2000,
) -> BaseChatModel:
    """
    获取LLM客户端（带缓存）
    
    Args:
        provider: 提供商名称，为空则使用默认配置
        temperature: 温度参数
        max_tokens: 最大token数
        
    Returns:
        LangChain Chat模型实例
    """
    if provider is None:
        provider = settings.default_llm_provider
    
    config = LLMConfig.from_provider(provider)
    config.temperature = temperature
    config.max_tokens = max_tokens
    
    return create_llm_client(config)


def get_llm_for_task(task_type: str) -> BaseChatModel:
    """
    根据任务类型获取合适的LLM
    
    不同任务可能需要不同的模型配置:
    - P1危重: 不使用LLM
    - P2疑难: 使用高端模型 (GPT-4/Claude)
    - P3/P4标准: 可使用轻量模型
    
    Args:
        task_type: 任务类型 ("p1", "p2", "p3", "p4", "embedding")
        
    Returns:
        LangChain Chat模型实例
    """
    if task_type in ["p2", "complex"]:
        # 复杂任务使用高端模型
        return get_llm_client(
            provider=settings.default_llm_provider,
            temperature=0.3,  # 降低随机性
            max_tokens=2000,
        )
    
    elif task_type in ["p3", "p4", "simple"]:
        # 简单任务可使用轻量模型
        # 如果有本地模型则优先使用
        try:
            return get_llm_client(
                provider="local",
                temperature=0.5,
                max_tokens=1000,
            )
        except Exception:
            # 本地模型不可用则使用默认模型
            return get_llm_client(temperature=0.5, max_tokens=1000)
    
    else:
        # 默认配置
        return get_llm_client()


class LLMClientManager:
    """
    LLM客户端管理器
    支持动态切换模型和故障转移
    """
    
    def __init__(self):
        self._clients: Dict[str, BaseChatModel] = {}
        self._fallback_order = [
            LLMProvider.OPENAI,
            LLMProvider.QWEN,
            LLMProvider.ANTHROPIC,
            LLMProvider.LOCAL,
        ]
    
    def get_client(self, provider: Optional[str] = None) -> BaseChatModel:
        """获取指定提供商的客户端"""
        if provider is None:
            provider = settings.default_llm_provider
        
        if provider not in self._clients:
            self._clients[provider] = get_llm_client(provider)
        
        return self._clients[provider]
    
    async def invoke_with_fallback(
        self,
        messages: list,
        preferred_provider: Optional[str] = None,
    ) -> Any:
        """
        带故障转移的调用
        如果首选模型失败，自动尝试其他模型
        """
        providers = [preferred_provider] if preferred_provider else []
        providers.extend([p.value for p in self._fallback_order if p.value != preferred_provider])
        
        last_error = None
        for provider in providers:
            try:
                client = self.get_client(provider)
                return await client.ainvoke(messages)
            except Exception as e:
                last_error = e
                continue
        
        raise last_error if last_error else RuntimeError("所有LLM提供商都不可用")


# 全局客户端管理器
llm_manager = LLMClientManager()
