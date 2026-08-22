# voice2txt - 语音转文字工具

基于 **deepagents 0.7.7** 框架的语音转文字工具，支持多种 ASR 和 LLM provider。

## 功能特性

- 🎯 **多种 ASR 支持**：MiMo（小米）、阿里通义千问、OpenAI Whisper
- 🤖 **多种 LLM 支持**：DeepSeek、OpenAI
- 🔧 **智能纠错**：LLM 自动纠正语音转写中的识别错误（错别字、漏字、多字等）
- 📁 **大文件自动分片**：超过 7MB 自动分割处理
- ⚡ **限流处理**：自动重试和退避策略
- 🎨 **友好界面**：tkinter 文件选择 + rich 控制台输出

## 核心原理

本工具的工作流程：
1. **ASR 语音识别**：将音频文件转换为文本（可能存在识别错误）
2. **LLM 智能纠错**：基于上下文逻辑，自动纠正识别错误
3. **输出结果**：保存纠正后的准确文本

**重要说明**：LLM 的作用是**纠正转写错误**，而不是做内容概要或总结。它会保持原文的完整内容，只纠正明显的识别错误。

## 输出格式

输出为 Markdown (.md) 格式，包含：

1. **正文**：纠正后的完整转写文本
2. **纠正记录**：LLM 做的关键纠正列表

### 输出示例

```markdown
来来来，采访一下胡柳英女士，今天晚上做的饭好不好吃？...

---
## 纠正记录

- "是你吃好吃不好吃" → "是你吃着好吃不好吃"（补充"着"，使语句通顺自然）
- "你说了半天没回答点子上" → "你说了半天没回答到点子上"（补充"到"，符合口语习惯）
- "胡柳胡柳英女士" → "胡柳英女士"（删除重复的"胡柳"，疑为语音识别重复错误）
```

## 快速开始

### 1. 安装依赖

```bash
# 创建虚拟环境
python -m venv .venv

# 激活虚拟环境
# Windows PowerShell
.\.venv\Scripts\Activate.ps1

# 安装依赖
pip install -r requirements.txt
```

### 2. 配置 API Key

复制 `.env.example` 为 `.env`，并填写对应的 API Key：

```bash
cp .env.example .env
```

根据使用的 provider 填写：

- **DeepSeek**（LLM）：`DEEPSEEK_API_KEY`
- **MiMo**（ASR - 小米）：`MIMO_API_KEY`
- **阿里通义千问**（ASR）：`DASHSCOPE_API_KEY`
- **OpenAI**（LLM/ASR）：`OPENAI_API_KEY`

### 3. 配置模型

编辑 `config.yaml` 文件，选择要使用的 LLM 和 ASR provider：

```yaml
# LLM 配置
llm:
  provider: "deepseek"  # 支持: deepseek, openai
  model: "deepseek-v4-flash"  # 模型名称

# ASR 配置
asr:
  provider: "mimo"  # 支持: mimo, ali, openai_whisper
```

### 4. 运行

```bash
# 弹出文件选择框
python main.py

# 直接指定音频文件
python main.py path/to/audio.wav
```

## 项目结构

```
voice2txt/
├── config.yaml         # 模型配置（LLM/ASR 可自定义切换）
├── config.py           # 配置加载（dotenv + yaml）
├── asr.py              # ASR 模块（支持多种 provider，大文件自动分片）
├── agent.py            # deepagents 语音转文字智能体
├── main.py             # 主入口（tkinter 文件选择 + rich 控制台输出）
├── output/             # 生成的转写结果
├── .env                # API Keys
├── .env.example        # 环境变量模板
├── requirements.txt    # 依赖清单
└── README.md           # 本文档
```

## ASR Provider 说明

| Provider | 模型名 | 环境变量 | 说明 |
|----------|--------|---------|------|
| `mimo` | `mimo-v2.5-asr` | `MIMO_API_KEY` | 小米 MiMo ASR，支持中文 |
| `ali` | `qwen-audio-3.0-asr-flash` | `DASHSCOPE_API_KEY` | 阿里通义千问 ASR |
| `openai_whisper` | `whisper-1` | `OPENAI_API_KEY` | OpenAI Whisper |

## LLM Provider 说明

LLM 在本项目中的作用是**纠正语音转写中的识别错误**，而不是做内容概要或总结。

| Provider | 模型名 | 环境变量 | 说明 |
|----------|--------|---------|------|
| `deepseek` | `deepseek-v4-flash` | `DEEPSEEK_API_KEY` | DeepSeek V4 Flash |
| `openai` | `gpt-4o` | `OPENAI_API_KEY` | OpenAI GPT-4o |

### LLM 纠错功能

语音识别（ASR）可能会产生以下错误：
- 错别字（如同音字识别错误）
- 漏字或多字
- 标点符号错误
- 逻辑不通顺的句子

LLM 会基于上下文逻辑，自动纠正这些错误，使转写文本更加准确通顺。

## 大文件处理

当音频文件超过 7MB 时，会自动分片处理：

1. 使用 `ffprobe` 获取音频时长
2. 按大小比例计算每片时长（最大 900 秒）
3. 使用 `ffmpeg` 分割音频
4. 逐片调用 ASR API 识别
5. 拼接所有片段结果

**依赖 ffmpeg**：`winget install ffmpeg`

## 限流处理

MiMo API 对音频请求限流较严，项目内置了以下策略：

- 片间延时 20 秒
- 遇 429 自动重试（最多 4 次）
- 指数退避（60s/120s/240s/480s）

## 自定义配置

### 切换 ASR Provider

只需修改 `config.yaml` 中的 `asr.provider` 字段：

```yaml
asr:
  provider: "ali"  # 改为其他 provider
```

### 切换 LLM Provider

```yaml
llm:
  provider: "openai"  # 改为其他 provider
  model: "gpt-4o"     # 指定模型
```

### 自定义 API 端点

如果使用第三方兼容 API，可以显式指定 `base_url`：

```yaml
asr:
  provider: "mimo"
  base_url: "https://your-custom-api.com/v1"
```

## 常见问题

### Q: 提示 "未找到环境变量" 怎么办？

A: 确保在 `.env` 文件中配置了对应的 API Key。

### Q: 大文件处理失败？

A: 确保已安装 ffmpeg：`winget install ffmpeg`

### Q: 429 限流错误？

A: 项目已内置限流处理，如果仍然频繁出现，可以增加 `config.yaml` 中的 `chunk_delay_sec` 值。

## 许可证

MIT License
