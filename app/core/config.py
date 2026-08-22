"""
应用配置模块
"""

import os
from pathlib import Path
from typing import Optional

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """应用配置"""

    # 应用配置
    APP_NAME: str = "voice2txt"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    # PostgreSQL 数据库配置
    DATABASE_URL: str = "postgresql://postgres:123456@192.168.3.12:1921/voice2txt"

    # 上传文件配置
    UPLOAD_DIR: Path = Path("uploads")
    MAX_UPLOAD_SIZE: int = 100 * 1024 * 1024  # 100MB

    # 输出配置
    OUTPUT_DIR: Path = Path("output")
    OUTPUT_FORMAT: str = "txt"

    # 服务配置
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "allow"  # 允许额外的环境变量


def get_settings() -> Settings:
    """获取配置实例"""
    return Settings()
