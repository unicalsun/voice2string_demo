"""
ASR 语音识别模块
支持多种 provider: mimo, ali, openai_whisper
大文件自动分片处理
"""

import base64
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Optional

import httpx
from rich.console import Console

from config import get_config

console = Console()

# 分片延时（秒）
_CHUNK_DELAY_SEC = 20

# 重试配置
_MAX_RETRIES = 4
_RETRY_BACKOFF = [60, 120, 240, 480]  # 退避时间（秒）


class ASRError(Exception):
    """ASR 识别错误"""
    pass


class ASR:
    """ASR 语音识别类"""

    def __init__(self):
        self.config = get_config()
        self.provider = self.config.asr_provider
        self.model = self.config.asr_model
        self.base_url = self.config.asr_base_url
        self.api_key = self.config.get_api_key("asr")

    def transcribe(self, audio_path: str) -> str:
        """
        识别音频文件

        Args:
            audio_path: 音频文件路径

        Returns:
            识别出的文本
        """
        audio_path = Path(audio_path)
        if not audio_path.exists():
            raise FileNotFoundError(f"音频文件不存在: {audio_path}")

        # 检查文件大小，决定是否分片
        file_size_mb = audio_path.stat().st_size / (1024 * 1024)
        max_size_mb = self.config.max_audio_size_mb

        if file_size_mb > max_size_mb:
            console.print(f"[yellow]文件大小 {file_size_mb:.1f}MB 超过 {max_size_mb}MB，自动分片处理...[/yellow]")
            return self._transcribe_chunked(audio_path)
        else:
            return self._transcribe_single(audio_path)

    def _transcribe_single(self, audio_path: Path) -> str:
        """
        识别单个音频文件

        Args:
            audio_path: 音频文件路径

        Returns:
            识别出的文本
        """
        if self.provider == "mimo":
            return self._transcribe_mimo(audio_path)
        elif self.provider == "ali":
            return self._transcribe_ali(audio_path)
        elif self.provider == "openai_whisper":
            return self._transcribe_openai_whisper(audio_path)
        else:
            raise ValueError(f"不支持的 ASR provider: {self.provider}")

    def _transcribe_mimo(self, audio_path: Path) -> str:
        """
        MiMo ASR 识别

        Args:
            audio_path: 音频文件路径

        Returns:
            识别出的文本
        """
        # 读取音频文件并编码为 base64
        with open(audio_path, "rb") as f:
            audio_data = f.read()

        # 检查 base64 后大小
        base64_data = base64.b64encode(audio_data).decode("utf-8")
        base64_size_mb = len(base64_data) / (1024 * 1024)
        if base64_size_mb > 10:
            raise ASRError(f"base64 编码后大小 {base64_size_mb:.1f}MB 超过 10MB 限制")

        # 构建请求
        url = f"{self.base_url}/chat/completions"
        headers = {
            "api-key": self.api_key,
            "Content-Type": "application/json",
        }

        # 获取音频格式
        suffix = audio_path.suffix.lower().lstrip(".")
        audio_format = f"audio/{suffix}" if suffix in ["wav", "mp3", "m4a", "ogg", "flac"] else "audio/wav"

        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "input_audio",
                            "input_audio": {
                                "data": f"data:{audio_format};base64,{base64_data}",
                                "format": suffix if suffix in ["wav", "mp3", "m4a", "ogg", "flac"] else "wav",
                            },
                        },
                    ],
                }
            ],
        }

        # 发送请求（带重试）
        for attempt in range(_MAX_RETRIES):
            try:
                with httpx.Client(timeout=300) as client:
                    response = client.post(url, json=payload, headers=headers)

                    if response.status_code == 429:
                        # 限流，读取 Retry-After 头
                        retry_after = response.headers.get("Retry-After")
                        if retry_after:
                            wait_time = int(retry_after)
                        else:
                            wait_time = _RETRY_BACKOFF[min(attempt, len(_RETRY_BACKOFF) - 1)]

                        console.print(f"[yellow]触发限流，等待 {wait_time} 秒后重试...[/yellow]")
                        time.sleep(wait_time)
                        continue

                    if response.status_code != 200:
                        error_detail = response.text
                        raise ASRError(f"MiMo API 错误 ({response.status_code}): {error_detail}")

                    result = response.json()
                    return result["choices"][0]["message"]["content"]

            except httpx.TimeoutException:
                if attempt < _MAX_RETRIES - 1:
                    console.print(f"[yellow]请求超时，重试 {attempt + 2}/{_MAX_RETRIES}...[/yellow]")
                    time.sleep(10)
                else:
                    raise ASRError("请求超时，已达最大重试次数")

        raise ASRError("已达最大重试次数")

    def _transcribe_ali(self, audio_path: Path) -> str:
        """
        阿里通义千问 ASR 识别

        Args:
            audio_path: 音频文件路径

        Returns:
            识别出的文本
        """
        url = f"{self.base_url}/audio/transcriptions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
        }

        with open(audio_path, "rb") as f:
            files = {"file": (audio_path.name, f, "audio/wav")}
            data = {"model": self.model}

            with httpx.Client(timeout=300) as client:
                response = client.post(url, headers=headers, files=files, data=data)

                if response.status_code != 200:
                    error_detail = response.text
                    raise ASRError(f"Ali ASR 错误 ({response.status_code}): {error_detail}")

                result = response.json()
                return result.get("text", "")

    def _transcribe_openai_whisper(self, audio_path: Path) -> str:
        """
        OpenAI Whisper ASR 识别

        Args:
            audio_path: 音频文件路径

        Returns:
            识别出的文本
        """
        url = f"{self.base_url}/audio/transcriptions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
        }

        with open(audio_path, "rb") as f:
            files = {"file": (audio_path.name, f, "audio/wav")}
            data = {"model": self.model}

            with httpx.Client(timeout=300) as client:
                response = client.post(url, headers=headers, files=files, data=data)

                if response.status_code != 200:
                    error_detail = response.text
                    raise ASRError(f"OpenAI Whisper 错误 ({response.status_code}): {error_detail}")

                result = response.json()
                return result.get("text", "")

    def _transcribe_chunked(self, audio_path: Path) -> str:
        """
        分片识别大音频文件

        Args:
            audio_path: 音频文件路径

        Returns:
            识别出的文本（所有片段拼接）
        """
        # 获取音频总时长
        duration = self._get_audio_duration(audio_path)
        if duration <= 0:
            raise ASRError("无法获取音频时长")

        # 计算每片时长
        file_size_mb = audio_path.stat().st_size / (1024 * 1024)
        chunk_duration = min(
            int(duration * self.config.max_audio_size_mb / file_size_mb),
            self.config.max_chunk_duration_sec,
        )
        # 留 10% 余量
        chunk_duration = int(chunk_duration * 0.9)

        console.print(f"[blue]音频总时长: {duration:.0f}秒，每片时长: {chunk_duration}秒[/blue]")

        # 分片
        chunks = self._split_audio(audio_path, duration, chunk_duration)
        console.print(f"[blue]共分为 {len(chunks)} 片[/blue]")

        # 逐片识别
        results = []
        for i, chunk_path in enumerate(chunks):
            console.print(f"[cyan]识别第 {i + 1}/{len(chunks)} 片段...[/cyan]")
            try:
                text = self._transcribe_single(chunk_path)
                results.append(text)
            except Exception as e:
                console.print(f"[red]第 {i + 1} 片识别失败: {e}[/red]")
                results.append(f"[第 {i + 1} 片识别失败: {e}]")

            # 片间延时
            if i < len(chunks) - 1:
                time.sleep(self.config.chunk_delay_sec)

        # 清理临时文件
        for chunk_path in chunks:
            chunk_path.unlink(missing_ok=True)

        # 拼接结果
        return "\n".join(results)

    def _get_audio_duration(self, audio_path: Path) -> float:
        """
        获取音频时长（秒）

        Args:
            audio_path: 音频文件路径

        Returns:
            时长（秒）
        """
        try:
            cmd = [
                "ffprobe",
                "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                str(audio_path),
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            return float(result.stdout.strip())
        except (subprocess.CalledProcessError, ValueError) as e:
            console.print(f"[red]获取音频时长失败: {e}[/red]")
            return 0

    def _split_audio(self, audio_path: Path, duration: float, chunk_duration: int) -> list[Path]:
        """
        分割音频文件

        Args:
            audio_path: 音频文件路径
            duration: 总时长（秒）
            chunk_duration: 每片时长（秒）

        Returns:
            分片文件路径列表
        """
        # 创建临时目录
        temp_dir = Path(tempfile.mkdtemp())
        output_pattern = str(temp_dir / f"chunk_%03d{audio_path.suffix}")

        try:
            cmd = [
                "ffmpeg",
                "-i", str(audio_path),
                "-f", "segment",
                "-segment_time", str(chunk_duration),
                "-c", "copy",
                output_pattern,
            ]
            subprocess.run(cmd, capture_output=True, check=True)

            # 返回分片文件列表
            chunks = sorted(temp_dir.glob(f"chunk_*{audio_path.suffix}"))
            return chunks
        except subprocess.CalledProcessError as e:
            # 清理临时目录
            import shutil
            shutil.rmtree(temp_dir, ignore_errors=True)
            raise ASRError(f"音频分割失败: {e}")


def transcribe(audio_path: str) -> str:
    """
    便捷函数：识别音频文件

    Args:
        audio_path: 音频文件路径

    Returns:
        识别出的文本
    """
    asr = ASR()
    return asr.transcribe(audio_path)
