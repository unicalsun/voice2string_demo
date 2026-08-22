"""
转写 API 路由
"""

import asyncio
import os
import uuid
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.schemas.task import (
    TaskResponse,
    TaskDetailResponse,
    TranscriptionResultResponse,
    MessageResponse,
)
from app.services.transcription import TranscriptionService

settings = get_settings()

router = APIRouter(prefix="/api/transcription", tags=["transcription"])


@router.post("", response_model=TaskResponse)
@router.post("/", response_model=TaskResponse)
async def upload_audio_root(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """
    上传音频文件（根路径，兼容 WebUI）
    """
    return await _upload_audio_impl(background_tasks, file, db)


@router.post("/upload", response_model=TaskResponse)
async def upload_audio(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """
    上传音频文件并创建转写任务

    支持的音频格式：wav, mp3, m4a, ogg, flac, aac
    """
    return await _upload_audio_impl(background_tasks, file, db)


async def _upload_audio_impl(
    background_tasks: BackgroundTasks,
    file: UploadFile,
    db: Session,
):
    """
    上传音频文件实现
    """
    # 验证文件类型
    allowed_extensions = {".wav", ".mp3", ".m4a", ".ogg", ".flac", ".aac"}
    file_ext = Path(file.filename).suffix.lower()
    if file_ext not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的音频格式: {file_ext}，支持的格式: {', '.join(allowed_extensions)}",
        )

    # 确保上传目录存在
    upload_dir = settings.UPLOAD_DIR
    upload_dir.mkdir(parents=True, exist_ok=True)

    # 保存文件
    file_path = upload_dir / f"{uuid.uuid4()}{file_ext}"
    content = await file.read()

    # 检查文件大小
    if len(content) > settings.MAX_UPLOAD_SIZE:
        raise HTTPException(
            status_code=400,
            detail=f"文件大小超过限制: {len(content) / 1024 / 1024:.1f}MB，最大支持: {settings.MAX_UPLOAD_SIZE / 1024 / 1024:.0f}MB",
        )

    with open(file_path, "wb") as f:
        f.write(content)

    # 创建任务
    service = TranscriptionService(db)
    task = service.create_task(
        filename=file.filename,
        file_path=str(file_path),
        file_size=len(content),
    )

    # 后台执行转写
    background_tasks.add_task(process_task, task.task_id)

    return task


@router.post("/tasks/{task_id}/process", response_model=MessageResponse)
async def process_task_manually(
    task_id: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    """
    手动触发任务处理（用于重试失败的任务）
    """
    service = TranscriptionService(db)
    task = service.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    if task.status not in ("pending", "failed"):
        raise HTTPException(status_code=400, detail="任务状态不允许重新处理")

    # 更新状态为 pending
    service.update_task_status(task_id, "pending")

    # 后台执行转写
    background_tasks.add_task(process_task, task_id)

    return MessageResponse(message="任务已重新提交处理")


@router.get("/tasks", response_model=list[TaskResponse])
async def list_tasks(
    skip: int = 0,
    limit: int = 100,
    status: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """
    获取任务列表

    Args:
        skip: 跳过数量（分页）
        limit: 限制数量（分页）
        status: 按状态筛选 (pending, processing, completed, failed)
    """
    service = TranscriptionService(db)
    return service.list_tasks(skip=skip, limit=limit, status=status)


@router.get("/tasks/{task_id}", response_model=TaskDetailResponse)
async def get_task(task_id: str, db: Session = Depends(get_db)):
    """
    获取任务详情（包含转写结果）
    """
    service = TranscriptionService(db)
    task = service.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    return task


@router.delete("/tasks/{task_id}", response_model=MessageResponse)
async def delete_task(task_id: str, db: Session = Depends(get_db)):
    """
    删除任务
    """
    service = TranscriptionService(db)
    success = service.delete_task(task_id)
    if not success:
        raise HTTPException(status_code=404, detail="任务不存在")
    return MessageResponse(message="任务已删除")


@router.get("/tasks/{task_id}/result", response_model=TranscriptionResultResponse)
async def get_result(task_id: str, db: Session = Depends(get_db)):
    """
    获取转写结果
    """
    service = TranscriptionService(db)
    task = service.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    if not task.result:
        raise HTTPException(status_code=404, detail="转写结果不存在")

    return task.result


@router.get("/tasks/{task_id}/output")
async def get_output(task_id: str, db: Session = Depends(get_db)):
    """
    获取完整转写输出（供前端展示）

    返回格式:
    {
        "task_id": "xxx",
        "filename": "audio.wav",
        "status": "completed",
        "transcription": {
            "raw_text": "ASR原始文本",
            "corrected_text": "LLM纠正后文本",
            "output_path": "/path/to/output.txt"
        },
        "usage": {
            "input_tokens": 1000,
            "output_tokens": 500,
            "total_tokens": 1500
        },
        "timing": {
            "created_at": "2026-08-22T10:00:00",
            "completed_at": "2026-08-22T10:05:00",
            "duration_seconds": 300
        }
    }
    """
    service = TranscriptionService(db)
    task = service.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    # 计算处理时长
    duration_seconds = None
    if task.created_at and task.completed_at:
        duration_seconds = int((task.completed_at - task.created_at).total_seconds())

    output = {
        "task_id": task.task_id,
        "filename": task.filename,
        "file_size": task.file_size,
        "status": task.status,
        "error_message": task.error_message,
        "transcription": None,
        "usage": None,
        "timing": {
            "created_at": task.created_at.isoformat() if task.created_at else None,
            "completed_at": task.completed_at.isoformat() if task.completed_at else None,
            "duration_seconds": duration_seconds,
        },
        "config": {
            "asr_provider": task.asr_provider,
            "asr_model": task.asr_model,
            "llm_provider": task.llm_provider,
            "llm_model": task.llm_model,
        },
    }

    # 添加转写结果
    if task.result:
        output["transcription"] = {
            "raw_text": task.result.raw_text,
            "corrected_text": task.result.corrected_text,
            "output_path": task.result.output_path,
        }
        output["usage"] = {
            "input_tokens": task.result.input_tokens,
            "output_tokens": task.result.output_tokens,
            "total_tokens": task.result.total_tokens,
        }

    return output


async def process_task(task_id: str):
    """
    处理转写任务（后台任务）

    Args:
        task_id: 任务 ID
    """
    from app.core.database import SessionLocal
    from agent import process_audio

    db = SessionLocal()
    service = TranscriptionService(db)

    try:
        # 更新状态为 processing
        service.update_task_status(task_id, "processing")

        task = service.get_task(task_id)
        if not task:
            return

        # 执行转写
        result = process_audio(task.file_path)

        # 保存结果
        service.save_result(
            task_id=task_id,
            raw_text=result.get("agent_response", ""),
            corrected_text=result.get("agent_response", ""),
            output_path=result.get("output_path", ""),
            input_tokens=result.get("usage", {}).get("input_tokens") if result.get("usage") else None,
            output_tokens=result.get("usage", {}).get("output_tokens") if result.get("usage") else None,
            total_tokens=result.get("usage", {}).get("total_tokens") if result.get("usage") else None,
        )

        # 更新任务状态为完成
        service.update_task_status(task_id, "completed")

    except Exception as e:
        # 更新任务状态为失败
        service.update_task_status(task_id, "failed", error_message=str(e))
    finally:
        db.close()
