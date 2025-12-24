# -*- coding: utf-8 -*-
"""
API路由模块
"""

from fastapi import APIRouter
from .triage import router as triage_router
from .registration import router as registration_router
from .websocket import router as websocket_router

# 创建主路由
api_router = APIRouter()

# 注册子路由
api_router.include_router(triage_router, prefix="/triage", tags=["分诊"])
api_router.include_router(registration_router, prefix="/registration", tags=["挂号"])
api_router.include_router(websocket_router, prefix="/ws", tags=["WebSocket"])
