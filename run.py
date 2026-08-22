"""
启动脚本
用于开发环境快速启动
"""

import uvicorn

from app.core.config import get_settings

settings = get_settings()


def main():
    """启动服务"""
    print(f"[START] Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    print(f"[DOCS] API 文档: http://{settings.HOST}:{settings.PORT}/docs")
    print(f"[REDOC] ReDoc: http://{settings.HOST}:{settings.PORT}/redoc")
    print()

    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level="info",
    )


if __name__ == "__main__":
    main()
