"""
数据模型定义

没有独立的 SQL 文件，全部通过 SQLAlchemy ORM 模型定义，位于：
定义了两张表的结构
"""

from datetime import datetime
from typing import Optional

from sqlalchemy import Column, DateTime, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.core.database import Base


class Task(Base):
    """转写任务表"""

    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    task_id = Column(String(36), unique=True, index=True, nullable=False)  # UUID
    filename = Column(String(255), nullable=False)  # 原始文件名
    file_path = Column(String(500), nullable=False)  # 存储路径
    file_size = Column(Integer, nullable=True)  # 文件大小（字节）
    status = Column(
        String(20), default="pending", index=True
    )  # pending, processing, completed, failed
    error_message = Column(Text, nullable=True)  # 错误信息
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)  # 完成时间

    # ASR 配置
    asr_provider = Column(String(50), nullable=True)
    asr_model = Column(String(100), nullable=True)

    # LLM 配置
    llm_provider = Column(String(50), nullable=True)
    llm_model = Column(String(100), nullable=True)

    # 关联结果
    result = relationship("TranscriptionResult", back_populates="task", uselist=False)


class TranscriptionResult(Base):
    """转写结果表"""

    __tablename__ = "transcription_results"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    task_id = Column(
        Integer, ForeignKey("tasks.id"), unique=True, nullable=False
    )

    # ASR 原始识别文本
    raw_text = Column(Text, nullable=True)

    # LLM 纠正后文本
    corrected_text = Column(Text, nullable=True)

    # 输出文件路径
    output_path = Column(String(500), nullable=True)

    # Token 使用情况
    input_tokens = Column(Integer, nullable=True)
    output_tokens = Column(Integer, nullable=True)
    total_tokens = Column(Integer, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # 关联任务
    task = relationship("Task", back_populates="result")
