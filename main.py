"""
voice2txt 主入口
语音转文字工具

使用方式:
  python main.py                          # 弹出文件选择框
  python main.py path/to/audio.wav        # 直接指定音频文件
"""

import sys
import tkinter as tk
from tkinter import filedialog
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from config import get_config
from agent import process_audio

console = Console()


def select_audio_file() -> str | None:
    """
    使用 tkinter 弹出文件选择框

    Returns:
        选择的文件路径，取消则返回 None
    """
    root = tk.Tk()
    root.withdraw()  # 隐藏主窗口

    file_path = filedialog.askopenfilename(
        title="选择音频文件",
        filetypes=[
            ("音频文件", "*.wav *.mp3 *.m4a *.ogg *.flac *.aac"),
            ("所有文件", "*.*"),
        ],
    )

    root.destroy()
    return file_path if file_path else None


def display_result(result: dict):
    """
    显示处理结果

    Args:
        result: 处理结果字典
    """
    # 创建结果表格
    table = Table(title="处理结果")
    table.add_column("项目", style="cyan")
    table.add_column("值", style="green")

    table.add_row("输入文件", result["audio_path"])
    table.add_row("输出文件", result["output_path"])
    table.add_row("状态", "[green]成功[/green]" if result["success"] else "[red]失败[/red]")

    if result.get("usage"):
        usage = result["usage"]
        table.add_row("输入 tokens", str(usage.get("input_tokens", 0)))
        table.add_row("输出 tokens", str(usage.get("output_tokens", 0)))
        table.add_row("总 tokens", str(usage.get("total_tokens", 0)))

    console.print(table)

    # 显示转写结果预览
    if result.get("agent_response"):
        console.print("\n[bold]智能体响应:[/bold]")
        # 移除emoji避免编码问题
        response_text = result["agent_response"]
        # 简单替换常见emoji
        response_text = response_text.replace("✅", "[OK]").replace("❌", "[FAIL]")
        console.print(Panel(response_text[:500] + "..." if len(response_text) > 500 else response_text))


def main():
    """主函数"""
    # 显示欢迎信息
    console.print(
        Panel(
            "[bold green]voice2txt - 语音转文字工具[/bold green]\n\n"
            "基于 deepagents 框架，支持多种 ASR 和 LLM provider",
            title="欢迎",
            border_style="blue",
        )
    )

    # 加载配置
    config = get_config()
    console.print(f"[blue]当前配置:[/blue]")
    console.print(f"  LLM: {config.llm_provider} / {config.llm_model}")
    console.print(f"  ASR: {config.asr_provider} / {config.asr_model}")
    console.print()

    # 获取音频文件路径
    if len(sys.argv) > 1:
        # 命令行参数
        audio_path = sys.argv[1]
    else:
        # 弹出文件选择框
        console.print("[yellow]请选择音频文件...[/yellow]")
        audio_path = select_audio_file()

    if not audio_path:
        console.print("[red]未选择文件，退出。[/red]")
        return

    # 检查文件是否存在
    if not Path(audio_path).exists():
        console.print(f"[red]文件不存在: {audio_path}[/red]")
        return

    console.print(f"[green]选择的文件: {audio_path}[/green]")
    console.print()

    # 处理音频
    try:
        console.print("[cyan]开始处理...[/cyan]")
        result = process_audio(audio_path)

        # 显示结果
        console.print()
        display_result(result)

        # 显示输出文件路径
        console.print(f"\n[green]转写结果已保存到: {result['output_path']}[/green]")

    except Exception as e:
        console.print(f"[red]处理失败: {e}[/red]")
        import traceback
        console.print("[red]" + traceback.format_exc() + "[/red]")


if __name__ == "__main__":
    main()
