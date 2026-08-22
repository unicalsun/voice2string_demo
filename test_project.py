"""
voice2txt 测试脚本
用于验证项目配置和模块是否正常工作
"""

import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent))


def test_config():
    """测试配置模块"""
    print("=== 测试配置模块 ===")
    try:
        from config import get_config
        config = get_config()

        print(f"✅ 配置加载成功")
        print(f"   LLM Provider: {config.llm_provider}")
        print(f"   LLM Model: {config.llm_model}")
        print(f"   LLM Base URL: {config.llm_base_url}")
        print(f"   ASR Provider: {config.asr_provider}")
        print(f"   ASR Model: {config.asr_model}")
        print(f"   ASR Base URL: {config.asr_base_url}")
        print(f"   Output Dir: {config.output_dir}")

        # 测试模型字符串
        model_str = config.get_llm_model_string()
        print(f"   LLM Model String: {model_str}")

        return True
    except Exception as e:
        print(f"❌ 配置加载失败: {e}")
        return False


def test_asr_import():
    """测试 ASR 模块导入"""
    print("\n=== 测试 ASR 模块导入 ===")
    try:
        from asr import ASR, transcribe
        print("✅ ASR 模块导入成功")
        return True
    except Exception as e:
        print(f"❌ ASR 模块导入失败: {e}")
        return False


def test_agent_import():
    """测试 Agent 模块导入"""
    print("\n=== 测试 Agent 模块导入 ===")
    try:
        from agent import Voice2TxtAgent, process_audio
        print("✅ Agent 模块导入成功")
        return True
    except Exception as e:
        print(f"❌ Agent 模块导入失败: {e}")
        return False


def test_deepagents_import():
    """测试 deepagents 导入"""
    print("\n=== 测试 deepagents 导入 ===")
    try:
        from deepagents import create_deep_agent
        print("✅ deepagents 导入成功")
        return True
    except Exception as e:
        print(f"❌ deepagents 导入失败: {e}")
        return False


def main():
    """运行所有测试"""
    print("voice2txt 项目测试\n")

    results = []
    results.append(test_config())
    results.append(test_asr_import())
    results.append(test_agent_import())
    results.append(test_deepagents_import())

    print("\n=== 测试总结 ===")
    passed = sum(results)
    total = len(results)

    if passed == total:
        print(f"✅ 所有测试通过 ({passed}/{total})")
        print("\n项目已准备就绪！")
        print("使用方式：")
        print("  1. 配置 .env 文件中的 API Key")
        print("  2. 编辑 config.yaml 选择 LLM 和 ASR provider")
        print("  3. 运行 python main.py")
    else:
        print(f"❌ 部分测试失败 ({passed}/{total})")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
