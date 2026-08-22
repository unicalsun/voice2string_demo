"""
Pydantic 数据模型（请求/响应）
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class TaskBase(BaseModel):
    """任务基础模型"""
    filename: str


class TaskCreate(TaskBase):
    """创建任务请求"""
    pass


class TaskResponse(TaskBase):
    """任务响应"""
    id: int
    task_id: str
    file_size: Optional[int] = None
    status: str
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    asr_provider: Optional[str] = None
    asr_model: Optional[str] = None
    llm_provider: Optional[str] = None
    llm_model: Optional[str] = None

    class Config:
        from_attributes = True


class TranscriptionResultResponse(BaseModel):
    """转写结果响应"""
    id: int
    task_id: int
    raw_text: Optional[str] = None
    corrected_text: Optional[str] = None
    output_path: Optional[str] = None
    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None
    total_tokens: Optional[int] = None
    created_at: datetime

    class Config:
        from_attributes = True


class TaskDetailResponse(TaskResponse):
    """任务详情响应（包含结果）"""
    result: Optional[TranscriptionResultResponse] = None


class MessageResponse(BaseModel):
    """通用消息响应"""
    message: str
    success: bool = True
