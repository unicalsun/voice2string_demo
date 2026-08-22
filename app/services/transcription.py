"""
转写服务
处理音频转写的业务逻辑
"""

import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.task import Task, TranscriptionResult

settings = get_settings()


class TranscriptionService:
    """转写服务类"""

    def __init__(self, db: Session):
        self.db = db

    def create_task(self, filename: str, file_path: str, file_size: Optional[int] = None) -> Task:
        """
        创建转写任务

        Args:
            filename: 原始文件名
            file_path: 文件存储路径
            file_size: 文件大小

        Returns:
            创建的任务对象
        """
        task = Task(
            task_id=str(uuid.uuid4()),
            filename=filename,
            file_path=file_path,
            file_size=file_size,
            status="pending",
            created_at=datetime.utcnow(),
            asr_provider=settings.ASR_PROVIDER if hasattr(settings, 'ASR_PROVIDER') else None,
            asr_model=settings.ASR_MODEL if hasattr(settings, 'ASR_MODEL') else None,
            llm_provider=settings.LLM_PROVIDER if hasattr(settings, 'LLM_PROVIDER') else None,
            llm_model=settings.LLM_MODEL if hasattr(settings, 'LLM_MODEL') else None,
        )
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        return task

    def get_task(self, task_id: str) -> Optional[Task]:
        """
        获取任务详情

        Args:
            task_id: 任务 ID

        Returns:
            任务对象，不存在则返回 None
        """
        return self.db.query(Task).filter(Task.task_id == task_id).first()

    def update_task_status(
        self,
        task_id: str,
        status: str,
        error_message: Optional[str] = None,
    ) -> Optional[Task]:
        """
        更新任务状态

        Args:
            task_id: 任务 ID
            status: 新状态
            error_message: 错误信息

        Returns:
            更新后的任务对象
        """
        task = self.get_task(task_id)
        if not task:
            return None

        task.status = status
        if error_message:
            task.error_message = error_message
        if status == "completed":
            task.completed_at = datetime.utcnow()
        task.updated_at = datetime.utcnow()

        self.db.commit()
        self.db.refresh(task)
        return task

    def save_result(
        self,
        task_id: str,
        raw_text: Optional[str] = None,
        corrected_text: Optional[str] = None,
        output_path: Optional[str] = None,
        input_tokens: Optional[int] = None,
        output_tokens: Optional[int] = None,
        total_tokens: Optional[int] = None,
    ) -> TranscriptionResult:
        """
        保存转写结果

        Args:
            task_id: 任务 ID
            raw_text: ASR 原始文本
            corrected_text: LLM 纠正后文本
            output_path: 输出文件路径
            input_tokens: 输入 tokens
            output_tokens: 输出 tokens
            total_tokens: 总 tokens

        Returns:
            结果对象
        """
        task = self.get_task(task_id)
        if not task:
            raise ValueError(f"任务不存在: {task_id}")

        result = TranscriptionResult(
            task_id=task.id,
            raw_text=raw_text,
            corrected_text=corrected_text,
            output_path=output_path,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=total_tokens,
            created_at=datetime.utcnow(),
        )
        self.db.add(result)
        self.db.commit()
        self.db.refresh(result)
        return result

    def list_tasks(
        self,
        skip: int = 0,
        limit: int = 100,
        status: Optional[str] = None,
    ) -> list[Task]:
        """
        获取任务列表

        Args:
            skip: 跳过数量
            limit: 限制数量
            status: 筛选状态

        Returns:
            任务列表
        """
        query = self.db.query(Task)
        if status:
            query = query.filter(Task.status == status)
        return query.order_by(Task.created_at.desc()).offset(skip).limit(limit).all()

    def delete_task(self, task_id: str) -> bool:
        """
        删除任务

        Args:
            task_id: 任务 ID

        Returns:
            是否删除成功
        """
        task = self.get_task(task_id)
        if not task:
            return False

        # 删除关联的结果
        self.db.query(TranscriptionResult).filter(TranscriptionResult.task_id == task.id).delete()

        # 删除文件（如果存在）
        if task.file_path and Path(task.file_path).exists():
            Path(task.file_path).unlink()

        # 删除任务
        self.db.delete(task)
        self.db.commit()
        return True
