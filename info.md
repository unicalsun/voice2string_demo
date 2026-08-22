# 项目创建完成！以下是 voice2txt 项目的完整结构和说明：

项目结构
```
voice2txt/
├── config.yaml         # 模型配置（LLM/ASR 可自定义切换）
├── config.py           # 配置加载（dotenv + yaml）
├── asr.py              # ASR 模块（mimo/ali/openai_whisper，大文件自动分片）
├── agent.py            # deepagents 语音转文字智能体
├── main.py             # 主入口（tkinter 文件选择 + rich 控制台输出）
├── test_project.py     # 测试脚本
├── output/             # 生成的转写结果
├── .env.example        # 环境变量模板
├── requirements.txt    # 依赖清单
├── README.md           # 项目说明
└── AGENTS.md           # 项目文档
```

核心功能

1. 多种 ASR 支持：
   - mimo：小米 MiMo ASR（默认）
   - ali：阿里通义千问 ASR
   - openai_whisper：OpenAI Whisper
2. 多种 LLM 支持：
   - deepseek：DeepSeek V4 Flash（默认）
   - openai：OpenAI GPT-4o
3. 大文件自动分片：超过 7MB 自动分割处理
4. 限流处理：自动重试和退避策略


<br>
<br>
<br>
<br>
<br>


# 使用方式

## 1. 激活虚拟环境
.\.venv\Scripts\Activate.ps1

## 2. 配置 API Key（复制 .env.example 为 .env 并填写）
cp .env.example .env

## 3. 运行
python main.py                          # 弹出文件选择框
python main.py path/to/audio.wav        # 直接指定音频文件


# 自定义配置
```
只需修改 config.yaml 即可切换 LLM 和 ASR provider：

llm:
  provider: "deepseek"  # 或 "openai"
  model: "deepseek-v4-flash"

asr:
  provider: "mimo"  # 或 "ali", "openai_whisper"
```
✻ Cooked for 11m 19s · 1 shell still running




```


在本地文件夹实现一个语音转文字的功能。
实现逻辑参考 参考 C:\oc_workspace\deepagents\meeting_summary\AGENTS.md 
使用deepagents框架。
LLM使用 Deepseek
ASR使用小米
但需要做成可以自定义的LLM和ASR。


```

