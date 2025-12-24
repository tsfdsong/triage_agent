# -*- coding: utf-8 -*-
"""
日志配置
使用loguru进行日志管理
"""

import sys
from pathlib import Path
from loguru import logger

from ..config import settings


def setup_logger():
    """配置日志"""
    # 移除默认handler
    logger.remove()
    
    # 日志格式
    log_format = (
        "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
        "<level>{level: <8}</level> | "
        "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
        "<level>{message}</level>"
    )
    
    # 添加控制台输出
    logger.add(
        sys.stdout,
        format=log_format,
        level=settings.log_level,
        colorize=True,
    )
    
    # 创建日志目录
    log_path = Path(settings.log_path)
    log_path.mkdir(parents=True, exist_ok=True)
    
    # 添加文件输出 - 普通日志
    logger.add(
        log_path / "triage_{time:YYYY-MM-DD}.log",
        format=log_format,
        level=settings.log_level,
        rotation="00:00",  # 每天轮转
        retention="30 days",  # 保留30天
        compression="gz",  # 压缩
        encoding="utf-8",
    )
    
    # 添加文件输出 - 错误日志
    logger.add(
        log_path / "error_{time:YYYY-MM-DD}.log",
        format=log_format,
        level="ERROR",
        rotation="00:00",
        retention="90 days",  # 错误日志保留更久
        compression="gz",
        encoding="utf-8",
    )
    
    # 添加文件输出 - 危重症日志(用于审计)
    logger.add(
        log_path / "critical_{time:YYYY-MM-DD}.log",
        format=log_format,
        level="WARNING",
        rotation="00:00",
        retention="365 days",  # 保留1年
        compression="gz",
        encoding="utf-8",
        filter=lambda record: "危重" in record["message"] or "P1" in record["message"],
    )
    
    logger.info("日志系统初始化完成")


def get_logger(name: str = None):
    """获取logger实例"""
    if name:
        return logger.bind(name=name)
    return logger
