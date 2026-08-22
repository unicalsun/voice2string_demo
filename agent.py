"""
deepagents 语音转文字智能体
基于 deepagents 框架实现语音转文字功能
"""

from pathlib import Path
from typing import Optional

from langchain_core.messages import HumanMessage
from langchain_core.tools import tool
from rich.console import Console

from config import get_config

console = Console()


@tool
def transcribe_audio(audio_path: str) -> str:
    """
    识别音频文件并返回转写文本

    Args:
        audio_path: 音频文件路径

    Returns:
        识别出的文本
    """
    from asr import transcribe
    return transcribe(audio_path)


@tool
def read_file(file_path: str) -> str:
    """
    读取文件内容

    Args:
        file_path: 文件路径

    Returns:
        文件内容
    """
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()
    except Exception as e:
        return f"读取文件失败: {e}"


@tool
def write_file(file_path: str, content: str) -> str:
    """
    写入文件内容

    Args:
        file_path: 文件路径
        content: 文件内容

    Returns:
        操作结果
    """
    try:
        Path(file_path).parent.mkdir(parents=True, exist_ok=True)
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)
        return f"文件已保存: {file_path}"
    except Exception as e:
        return f"写入文件失败: {e}"


@tool
def ls_directory(dir_path: str = ".") -> str:
    """
    列出目录内容

    Args:
        dir_path: 目录路径，默认为当前目录

    Returns:
        目录内容列表
    """
    try:
        path = Path(dir_path)
        if not path.exists():
            return f"目录不存在: {dir_path}"

        items = []
        for item in path.iterdir():
            if item.is_file():
                items.append(f"📄 {item.name}")
            elif item.is_dir():
                items.append(f"📁 {item.name}/")

        return "\n".join(items) if items else "目录为空"
    except Exception as e:
        return f"列出目录失败: {e}"


class Voice2TxtAgent:
    """语音转文字智能体"""

    def __init__(self):
        self.config = get_config()
        self._agent = None

    def _get_agent(self):
        """
        获取 deepagents 智能体实例

        Returns:
            deepagents 智能体
        """
        if self._agent is None:
            from deepagents import create_deep_agent

            system_prompt = """你是一个语音转文字纠错助手。你的任务是：
1. 使用 transcribe_audio 工具识别音频文件，获取原始转写文本
2. 分析转写文本，找出可能的识别错误（如错别字、同音字、漏字、多字等）
3. 基于上下文逻辑，纠正这些错误，使文本通顺、准确
4. 使用 write_file 工具保存纠正后的文本到指定路径

输出格式要求：
1. 正文部分：直接输出纠正后的完整文本
2. 在末尾添加"纠正记录"部分，列出你做的关键纠正
3. 在最底部添加"概要总结"部分，对语音内容进行简短总结（100字以内，音频短的话一句话总结）

纠正记录格式示例：
---
## 纠正记录

- "原始文本" → "纠正后文本"（说明）
- "原始文本" → "纠正后文本"（说明）
...

概要总结格式示例：
---
## 概要总结

[用一两句话概括这段语音的核心内容，100字以内]

注意：
- 只列出关键的、明显的纠正，不要列出所有小改动
- 如果没有明显错误，可以不添加纠正记录
- 保持原文的完整内容，不要删减
- 只纠正明显的识别错误，不要改变原意
- 保持原文的段落结构和格式
"""

            self._agent = create_deep_agent(
                model=self.config.get_llm_model_string(),
                system_prompt=system_prompt,
                tools=[transcribe_audio, read_file, write_file, ls_directory],
                name="voice2txt-agent",
            )

        return self._agent

    def process(self, audio_path: str, output_path: Optional[str] = None) -> dict:
        """
        处理音频文件

        Args:
            audio_path: 音频文件路径
            output_path: 输出文件路径（可选）

        Returns:
            处理结果字典
        """
        audio_path = Path(audio_path)
        if not audio_path.exists():
            raise FileNotFoundError(f"音频文件不存在: {audio_path}")

        # 确定输出路径
        if output_path is None:
            output_dir = self.config.output_dir
            output_dir.mkdir(exist_ok=True)

            # 使用时间戳命名
            from datetime import datetime
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = output_dir / f"transcription_{timestamp}.{self.config.output_format}"

        # 构建提示词
        prompt = f"""请识别音频文件并纠正转写错误。

音频文件: {audio_path.absolute()}
输出路径: {output_path}

请执行以下步骤：
1. 使用 transcribe_audio 工具识别音频文件，获取原始转写文本
2. 分析转写文本，找出可能的识别错误（如错别字、同音字、漏字、多字等）
3. 基于上下文逻辑，纠正这些错误，使文本通顺、准确
4. 使用 write_file 工具保存纠正后的文本到指定路径

输出格式要求：
1. 正文部分：直接输出纠正后的完整文本
2. 在末尾添加"纠正记录"部分，列出你做的关键纠正
3. 在最底部添加"概要总结"部分，对语音内容进行简短总结（100字以内，音频短的话一句话总结）

纠正记录格式示例：
---
## 纠正记录

- "原始文本" → "纠正后文本"（说明）
- "原始文本" → "纠正后文本"（说明）
...

概要总结格式示例：
---
## 概要总结

[用一两句话概括这段语音的核心内容，100字以内]

注意：
- 只列出关键的、明显的纠正，不要列出所有小改动
- 如果没有明显错误，可以不添加纠正记录
- 保持原文的完整内容，不要删减
- 只纠正明显的识别错误，不要改变原意

请开始处理。"""

        # 调用智能体
        agent = self._get_agent()
        result = agent.invoke({"messages": [HumanMessage(content=prompt)]})

        # 提取结果
        messages = result.get("messages", [])
        final_message = messages[-1] if messages else None

        return {
            "audio_path": str(audio_path.absolute()),
            "output_path": str(output_path),
            "success": True,
            "agent_response": final_message.content if final_message else "",
            "usage": final_message.usage_metadata if final_message else None,
        }


def process_audio(audio_path: str, output_path: Optional[str] = None) -> dict:
    """
    便捷函数：处理音频文件

    Args:
        audio_path: 音频文件路径
        output_path: 输出文件路径（可选）

    Returns:
        处理结果字典
    """
    agent = Voice2TxtAgent()
    return agent.process(audio_path, output_path)
