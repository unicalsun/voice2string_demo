"""
voice2txt FastAPI 应用
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.database import init_db
from app.routers import transcription

settings = get_settings()


def create_app() -> FastAPI:
    """创建 FastAPI 应用"""
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="语音转文字 API 服务，支持多种 ASR 和 LLM provider",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # 配置 CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # 允许所有来源，生产环境应限制
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 注册路由
    app.include_router(transcription.router)

    # 启动事件
    @app.on_event("startup")
    async def startup():
        """应用启动时初始化数据库"""
        init_db()

    # 健康检查端点
    @app.get("/health")
    async def health_check():
        """健康检查"""
        return {"status": "healthy", "version": settings.APP_VERSION}

    # 根路径
    @app.get("/")
    async def root():
        """根路径"""
        return {
            "message": f"欢迎使用 {settings.APP_NAME} API",
            "version": settings.APP_VERSION,
            "docs": "/docs",
        }

    return app


# 创建应用实例
app = create_app()
