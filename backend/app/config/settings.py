# -*- coding: utf-8 -*-
"""
系统配置管理
使用pydantic-settings管理环境变量和配置
"""

from functools import lru_cache
from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """系统配置类"""
    
    # ========== 应用配置 ==========
    app_name: str = Field(default="智能分诊决策系统", description="应用名称")
    app_env: str = Field(default="development", description="运行环境")
    debug: bool = Field(default=True, description="调试模式")
    secret_key: str = Field(default="your-secret-key", description="密钥")
    
    # ========== 服务器配置 ==========
    host: str = Field(default="0.0.0.0", description="监听地址")
    port: int = Field(default=8000, description="监听端口")
    
    # ========== 数据库配置 ==========
    database_url: str = Field(
        default="postgresql+asyncpg://postgres:password@localhost:5432/triage_db",
        description="数据库连接URL"
    )
    database_pool_size: int = Field(default=10, description="数据库连接池大小")
    
    # ========== Redis配置 ==========
    redis_url: str = Field(default="redis://localhost:6379/0", description="Redis连接URL")
    redis_max_connections: int = Field(default=20, description="Redis最大连接数")
    
    # ========== 大模型配置 ==========
    default_llm_provider: str = Field(default="openai", description="默认LLM提供商")
    
    # OpenAI
    openai_api_key: Optional[str] = Field(default=None, description="OpenAI API密钥")
    openai_model: str = Field(default="gpt-4", description="OpenAI模型")
    openai_base_url: str = Field(default="https://api.openai.com/v1", description="OpenAI API地址")
    
    # Anthropic
    anthropic_api_key: Optional[str] = Field(default=None, description="Anthropic API密钥")
    anthropic_model: str = Field(default="claude-3-sonnet-20240229", description="Anthropic模型")
    
    # 通义千问
    qwen_api_key: Optional[str] = Field(default=None, description="通义千问API密钥")
    qwen_model: str = Field(default="qwen-max", description="通义千问模型")
    qwen_base_url: str = Field(
        default="https://dashscope.aliyuncs.com/compatible-mode/v1",
        description="通义千问API地址"
    )
    
    # 本地模型
    local_model_url: str = Field(default="http://localhost:11434", description="本地模型地址")
    local_model_name: str = Field(default="qwen:7b", description="本地模型名称")
    
    # ========== 向量检索配置 ==========
    faiss_index_path: str = Field(default="./data/faiss_index", description="FAISS索引路径")
    embedding_model: str = Field(default="BAAI/bge-base-zh-v1.5", description="Embedding模型")
    embedding_dim: int = Field(default=768, description="Embedding维度")
    
    # ========== 分诊业务配置 ==========
    confidence_high: float = Field(default=0.85, description="高置信度阈值")
    confidence_low: float = Field(default=0.5, description="低置信度阈值")
    
    # 响应时间限制(秒)
    p1_response_timeout: int = Field(default=3, description="P1响应超时")
    p2_response_timeout: int = Field(default=15, description="P2响应超时")
    p3_response_timeout: int = Field(default=5, description="P3响应超时")
    
    # 限流配置
    rate_limit_p1: int = Field(default=0, description="P1限流(0表示不限)")
    rate_limit_p2_per_patient: int = Field(default=10, description="P2每患者限流")
    rate_limit_p3_per_patient: int = Field(default=5, description="P3每患者限流")
    rate_limit_global: int = Field(default=1000, description="全局限流")
    
    # ========== 日志配置 ==========
    log_level: str = Field(default="INFO", description="日志级别")
    log_path: str = Field(default="./logs", description="日志路径")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    """获取配置单例"""
    return Settings()


# 全局配置实例
settings = get_settings()
