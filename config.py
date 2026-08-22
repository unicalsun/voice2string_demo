"""
配置加载模块
支持 dotenv + yaml 配置，provider 自动映射默认值
"""

import os
from pathlib import Path
from typing import Optional

import yaml
from dotenv import load_dotenv

# 项目根目录
PROJECT_ROOT = Path(__file__).parent

# ASR Provider 默认配置
_ASR_PROVIDERS = {
    "mimo": {
        "env_key": "MIMO_API_KEY",
        "default_base_url": "https://api.xiaomimimo.com/v1",
        "default_model": "mimo-v2.5-asr",
    },
    "ali": {
        "env_key": "DASHSCOPE_API_KEY",
        "default_base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "default_model": "qwen-audio-3.0-asr-flash",
    },
    "openai_whisper": {
        "env_key": "OPENAI_API_KEY",
        "default_base_url": "https://api.openai.com/v1",
        "default_model": "whisper-1",
    },
}

# LLM Provider 默认配置
_LLM_PROVIDERS = {
    "deepseek": {
        "env_key": "DEEPSEEK_API_KEY",
        "default_base_url": "https://api.deepseek.com",
        "default_model": "deepseek-v4-flash",
    },
    "openai": {
        "env_key": "OPENAI_API_KEY",
        "default_base_url": "https://api.openai.com/v1",
        "default_model": "gpt-4o",
    },
}


class Config:
    """配置管理类"""

    def __init__(self, config_path: Optional[str] = None):
        """
        初始化配置

        Args:
            config_path: 配置文件路径，默认为项目根目录下的 config.yaml
        """
        # 加载 .env 文件
        load_dotenv(PROJECT_ROOT / ".env")

        # 加载 yaml 配置
        if config_path is None:
            config_path = PROJECT_ROOT / "config.yaml"

        with open(config_path, "r", encoding="utf-8") as f:
            self._config = yaml.safe_load(f)

        # 解析配置
        self._parse_config()

    def _parse_config(self):
        """解析配置，填充默认值"""
        # LLM 配置
        llm_config = self._config.get("llm", {})
        self.llm_provider = llm_config.get("provider", "deepseek")
        self.llm_model = llm_config.get("model", "")
        self.llm_base_url = llm_config.get("base_url", "")

        # 填充 LLM 默认值
        if self.llm_provider in _LLM_PROVIDERS:
            provider_info = _LLM_PROVIDERS[self.llm_provider]
            if not self.llm_model:
                self.llm_model = provider_info["default_model"]
            if not self.llm_base_url:
                self.llm_base_url = provider_info["default_base_url"]
            self.llm_env_key = provider_info["env_key"]
        else:
            raise ValueError(f"不支持的 LLM provider: {self.llm_provider}")

        # ASR 配置
        asr_config = self._config.get("asr", {})
        self.asr_provider = asr_config.get("provider", "mimo")
        self.asr_model = asr_config.get("model", "")
        self.asr_base_url = asr_config.get("base_url", "")

        # 填充 ASR 默认值
        if self.asr_provider in _ASR_PROVIDERS:
            provider_info = _ASR_PROVIDERS[self.asr_provider]
            if not self.asr_model:
                self.asr_model = provider_info["default_model"]
            if not self.asr_base_url:
                self.asr_base_url = provider_info["default_base_url"]
            self.asr_env_key = provider_info["env_key"]
        else:
            raise ValueError(f"不支持的 ASR provider: {self.asr_provider}")

        # 分片配置
        chunking_config = self._config.get("chunking", {})
        self.max_audio_size_mb = chunking_config.get("max_audio_size_mb", 7)
        self.chunk_delay_sec = chunking_config.get("chunk_delay_sec", 20)
        self.max_chunk_duration_sec = chunking_config.get("max_chunk_duration_sec", 900)

        # 输出配置
        output_config = self._config.get("output", {})
        self.output_dir = PROJECT_ROOT / output_config.get("save_dir", "output")
        self.output_format = output_config.get("format", "txt")

        # 确保输出目录存在
        self.output_dir.mkdir(exist_ok=True)

    def get_llm_model_string(self) -> str:
        """
        获取 LLM 模型字符串（deepagents 格式）

        Returns:
            格式为 "provider:model" 的字符串
        """
        return f"{self.llm_provider}:{self.llm_model}"

    def get_api_key(self, provider_type: str = "llm") -> str:
        """
        获取 API Key

        Args:
            provider_type: "llm" 或 "asr"

        Returns:
            API Key 字符串
        """
        if provider_type == "llm":
            env_key = self.llm_env_key
        elif provider_type == "asr":
            env_key = self.asr_env_key
        else:
            raise ValueError(f"不支持的 provider_type: {provider_type}")

        api_key = os.getenv(env_key)
        if not api_key:
            raise ValueError(f"未找到环境变量 {env_key}，请在 .env 文件中配置")
        return api_key


# 全局配置实例
_config: Optional[Config] = None


def get_config(config_path: Optional[str] = None) -> Config:
    """
    获取配置实例（单例模式）

    Args:
        config_path: 配置文件路径

    Returns:
        Config 实例
    """
    global _config
    if _config is None:
        _config = Config(config_path)
    return _config
