# -*- coding: utf-8 -*-
"""
智能分诊决策系统 - FastAPI主入口
基于LangGraph的三级分诊自动化模型
"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import time
from loguru import logger

from .config import settings
from .api import api_router
from .utils import setup_logger


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时
    setup_logger()
    logger.info(f"🏥 {settings.app_name} 启动中...")
    logger.info(f"环境: {settings.app_env}")
    logger.info(f"默认LLM: {settings.default_llm_provider}")
    
    # 初始化资源(如数据库连接、Redis等)
    # await init_database()
    # await init_redis()
    # await init_vector_store()
    
    logger.info("✅ 系统初始化完成")
    
    yield
    
    # 关闭时
    logger.info("🔴 系统关闭中...")
    # await close_database()
    # await close_redis()


# 创建FastAPI应用
app = FastAPI(
    title=settings.app_name,
    description="""
## 智能分诊决策系统 API

基于LangGraph的智能分诊系统，实现三级分诊自动化模型：

### 分诊级别
- **P1 危重症**: 立即人工介入，<3秒响应
- **P2 疑难症状**: AI多选 + 患者确认，<15秒响应  
- **P3/P4 标准症状**: 完全自动化，<5秒响应

### 核心功能
- 🚨 危重症快速筛查（规则引擎）
- 🔍 标准症状匹配（知识库）
- 🤖 AI智能问诊与诊断（LLM）
- ✅ 患者确权机制（法律合规）
- 📊 完整证据链记录
    """,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境应限制
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# 请求耗时中间件
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = (time.time() - start_time) * 1000
    response.headers["X-Process-Time-Ms"] = str(int(process_time))
    
    # 记录慢请求
    if process_time > 3000:
        logger.warning(f"慢请求: {request.url.path} 耗时 {process_time:.0f}ms")
    
    return response


# 全局异常处理
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"未处理异常: {request.url.path} - {exc}")
    return JSONResponse(
        status_code=500,
        content={
            "error": "内部服务器错误",
            "detail": str(exc) if settings.debug else "请联系管理员",
        },
    )


# 注册路由
app.include_router(api_router, prefix="/api/v1")


# 健康检查
@app.get("/health", tags=["系统"])
async def health_check():
    """健康检查接口"""
    return {
        "status": "healthy",
        "version": "1.0.0",
        "service": settings.app_name,
        "environment": settings.app_env,
    }


# 系统信息
@app.get("/info", tags=["系统"])
async def system_info():
    """系统信息接口"""
    return {
        "name": settings.app_name,
        "version": "1.0.0",
        "description": "基于LangGraph的智能分诊决策系统",
        "features": {
            "triage_levels": ["P1-危重", "P2-疑难", "P3-标准", "P4-简单"],
            "llm_provider": settings.default_llm_provider,
            "response_targets": {
                "P1": "<3秒",
                "P2": "<15秒",
                "P3/P4": "<5秒",
            },
        },
        "endpoints": {
            "docs": "/docs",
            "redoc": "/redoc",
            "health": "/health",
            "api": "/api/v1",
        },
    }


# 根路径
@app.get("/", tags=["系统"])
async def root():
    """API根路径"""
    return {
        "message": f"欢迎使用{settings.app_name}",
        "docs": "/docs",
        "health": "/health",
    }


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level="info",
    )
