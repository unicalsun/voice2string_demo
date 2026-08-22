# 语音转文字工具 — 项目说明

## 项目概述

基于 **deepagents 0.7.7** 框架的语音转文字工具。

**流程：** 选择音频文件 → ASR 语音转写 → LLM 整理文本 → 保存结果 → 输出耗时/Token/费用

## 技术栈

| 组件 | 技术 |
|------|------|
| Web 框架 | `FastAPI` (RESTful API) |
| Agent 框架 | `deepagents 0.7.7` (LangGraph 状态图) |
| ORM | `SQLAlchemy` 2.0 |
| 数据库 | `PostgreSQL` |
| LLM | DeepSeek V4 Flash (`deepseek:deepseek-v4-flash`) |
| ASR | 多 provider 支持（见下方） |
| Python | 3.11.0 |

## 项目结构

```
voice2txt/
├── app/                          # FastAPI 应用
│   ├── core/                     # 核心配置
│   │   ├── config.py            # 应用配置（数据库、服务等）
│   │   └── database.py          # SQLAlchemy 数据库连接
│   ├── models/                   # SQLAlchemy 模型
│   │   └── task.py              # 任务和结果模型
│   ├── routers/                  # API 路由
│   │   └── transcription.py     # 转写 API 端点
│   ├── schemas/                  # Pydantic 模型
│   │   └── task.py              # 请求/响应模型
│   ├── services/                 # 业务逻辑
│   │   └── transcription.py     # 转写服务
│   └── main.py                   # FastAPI 应用入口
├── config.yaml                   # 模型配置（LLM/ASR 可自定义切换）
├── config.py                     # 配置加载（dotenv + yaml）
├── asr.py                        # ASR 模块（mimo / ali / openai_whisper）
├── agent.py                      # deepagents 语音转文字智能体
├── main.py                       # 原 CLI 入口（保留，兼容 tkinter）
├── run.py                        # FastAPI 启动脚本
├── init_db.py                    # 数据库初始化脚本
├── output/                       # 生成的转写结果
├── uploads/                      # 上传的音频文件
├── .env                          # 环境变量配置
├── .env.example                  # 环境变量模板
├── AGENTS.md                     # 本文档
├── README.md                     # 使用文档
└── requirements.txt              # 依赖清单
```

## ASR Provider 支持

支持三种 ASR provider，**只需改 `config.yaml` 的 `provider` 字段**，model 和 base_url 自动取默认值：

| Provider | 模型名 | 端点 | 环境变量 | API 格式 |
|----------|--------|------|---------|---------|
| `mimo` | `mimo-v2.5-asr` | `https://api.xiaomimimo.com/v1` | `MIMO_API_KEY` | chat completions + base64 audio |
| `ali` | `qwen-audio-3.0-asr-flash` | `https://dashscope.aliyuncs.com/compatible-mode/v1` | `DASHSCOPE_API_KEY` | OpenAI 兼容 multipart/form-data |
| `openai_whisper` | `whisper-1` | `https://api.openai.com/v1` | `OPENAI_API_KEY` | OpenAI 兼容 multipart/form-data |

> ⚠️ **ali provider 注意：** 必须使用标准 DashScope 端点（`dashscope.aliyuncs.com`），token-plan 端点没有 ASR 模型

### 自动默认值机制

`config.py` 中 `_ASR_PROVIDERS` 字典定义了每个 provider 的默认 model 和 base_url：

```python
_ASR_PROVIDERS = {
    "mimo":           {"env_key": "MIMO_API_KEY",      "default_base_url": "...", "default_model": "mimo-v2.5-asr"},
    "ali":            {"env_key": "DASHSCOPE_API_KEY",  "default_base_url": "...", "default_model": "qwen-audio-3.0-asr-flash"},
    "openai_whisper": {"env_key": "OPENAI_API_KEY",     "default_base_url": "...", "default_model": "whisper-1"},
}
```

config.yaml 中 `model` 和 `base_url` 字段**可选**，不写则自动取 provider 对应的默认值。如需自定义（比如用第三方兼容 API），显式写出来即可覆盖。

## 关键 API 信息

### MiMo ASR（小米）

- **端点：** `POST https://api.xiaomimimo.com/v1/chat/completions`
- **认证：** `api-key: <MIMO_API_KEY>` header
- **格式：** chat completions，audio 以 `input_audio` content part 传入（base64 data URL）
- **实际限制（实测）：**
  1. base64 后 **10MB**，超过返回 400（`input_audio.data exceeds maximum size of 10MB`）
  2. 单片时长约 **950 秒**（约 6000 audio tokens），超过返回 400（`Invalid request parameters`）
  3. **429 限流很激进**：短窗口内连续请求会触发，需较长退避
- **大文件处理：** 超过 7MB 自动分片（见下方分片机制）
- **响应：** `choices[0].message.content` 为转写文本，`usage.prompt_tokens_details.audio_tokens` 为音频 token

### 阿里通义千问 ASR（ali）

- **端点：** `POST https://dashscope.aliyuncs.com/compatible-mode/v1/audio/transcriptions`
- **认证：** `Authorization: Bearer <DASHSCOPE_API_KEY>` header
- **格式：** OpenAI 兼容 multipart/form-data，file 字段上传音频文件
- **模型名：** `qwen-audio-3.0-asr-flash`

### OpenAI Whisper（openai_whisper）

- **端点：** `POST https://api.openai.com/v1/audio/transcriptions`
- **认证：** `Authorization: Bearer <OPENAI_API_KEY>` header
- **格式：** OpenAI 兼容 multipart/form-data
- **模型名：** `whisper-1`

### DeepSeek V4 Flash（LLM）

- **端点：** `https://api.deepseek.com` (OpenAI 兼容)
- **模型名：** `deepseek-v4-flash`（当前版本别名 → DeepSeek-V4-Flash-0731）
- **上下文窗口：** 1M tokens
- **定价（2026-08）：** 峰值输入 $0.44/1M，输出 $1.32/1M；离峰半价

## 大文件自动分片机制

当音频文件超过 `max_audio_size_mb`（默认 7MB）时自动触发：

1. 用 `ffprobe` 获取音频总时长
2. 按 `总时长 × 7MB / 文件大小` 计算每片时长，并与 900 秒上限取较小值
3. 再乘 0.9 留 10% 余量（约 810 秒/片，实测 950 秒才超限）
4. 用 `ffmpeg -f segment` 切割成多个小片
5. 每片独立调用 ASR API 识别，片间延时 20 秒规避限流
6. 拼接所有片段的识别结果
7. 临时分片文件用完自动清理

**依赖 ffmpeg：** `winget install ffmpeg`

### 429 限流应对

MiMo API 对音频请求限流很严（约 4 片/短窗口），历史踩坑：分片过多（6 片）时第 5 片必 429。修复策略：

- **减少请求数：** 单片上限 750s → 900s，余量 0.8 → 0.9，把 3100s 文件从 6 片降到 4 片
- **片间延时：** 20 秒（`_CHUNK_DELAY_SEC`）
- **重试退避：** 遇 429 优先读 `Retry-After` 头，否则按 60s/120s/240s/480s 退避，最多重试 4 次
- 重试耗尽后报错会带上响应头里的限流信息（`ratelimit`/`retry` 相关头）方便定位真实限额

## deepagents 使用要点

```python
from deepagents import create_deep_agent

# model 支持 "provider:model" 字符串格式
agent = create_deep_agent(
    model="deepseek:deepseek-v4-flash",
    system_prompt="...",
    tools=[],           # 内置 write_file, read_file, ls 等工具
    name="voice2txt-agent",
)

# invoke 返回 LangGraph CompiledStateGraph 的 state dict
result = agent.invoke({"messages": [HumanMessage(content="...")]})
# result["messages"] 列表，最后的 AIMessage 包含 usage_metadata
```

## 模型自定义

编辑 `config.yaml` 即可切换，无需改代码：

- **LLM：** `provider: "deepseek"` → `"openai"`，`model:` 改模型名
- **ASR：** 只改 `provider:` 字段，model 和 base_url 自动取默认值

## 运行方式

### 方式一：FastAPI API 服务（推荐）

```bash
cd C:\oc_workspace\deepagents\voice2txt

# 初始化数据库
python init_db.py

# 启动 API 服务
python run.py
# 或
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### 方式二：CLI 模式（tkinter 文件选择）

```bash
python main.py                          # 弹出文件选择框
python main.py path/to/audio.wav        # 直接指定音频文件
```

## FastAPI API 接口

### 核心接口

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/transcription` | POST | 上传音频（兼容 WebUI） |
| `/api/transcription/upload` | POST | 上传音频（标准） |
| `/api/transcription/tasks` | GET | 任务列表 |
| `/api/transcription/tasks/{task_id}` | GET | 任务详情 |
| `/api/transcription/tasks/{task_id}/output` | GET | **完整输出**（推荐前端使用） |
| `/api/transcription/tasks/{task_id}/result` | GET | 转写结果 |
| `/api/transcription/tasks/{task_id}/process` | POST | 重试任务 |
| `/api/transcription/tasks/{task_id}` | DELETE | 删除任务 |

### 输出接口响应格式

```json
{
  "task_id": "550e8400-e29b-41d4-a716-446655440000",
  "filename": "audio.wav",
  "status": "completed",
  "transcription": {
    "raw_text": "ASR原始文本",
    "corrected_text": "LLM纠正后文本",
    "output_path": "output/transcription_20260822.txt"
  },
  "usage": {
    "input_tokens": 1500,
    "output_tokens": 800,
    "total_tokens": 2300
  },
  "timing": {
    "created_at": "2026-08-22T10:00:00",
    "completed_at": "2026-08-22T10:02:30",
    "duration_seconds": 150
  }
}
```

### 前端集成流程

```
1. 上传音频 → POST /api/transcription → 获取 task_id
2. 轮询结果 → GET /api/transcription/tasks/{task_id}/output
3. 等待 status=completed → 获取完整转写结果
```

## 依赖

```
# Core
deepagents>=0.7.0
langchain-deepseek>=1.0.0
langchain-openai>=0.3.0
python-dotenv>=1.0.0
pyyaml>=6.0
httpx>=0.27.0
rich>=13.0

# FastAPI
fastapi>=0.109.0
uvicorn[standard]>=0.27.0
python-multipart>=0.0.6

# Database
sqlalchemy>=2.0.0
psycopg2-binary>=2.9.0
alembic>=1.13.0

# Validation
pydantic>=2.0.0
pydantic-settings>=2.0.0
```

## 注意事项

- `.env` 中按 provider 填写对应 Key（MIMO_API_KEY / DASHSCOPE_API_KEY / OPENAI_API_KEY）
- `init_chat_model("deepseek:deepseek-v4-flash")` 返回 `ChatDeepSeek` 实例
- AIMessage 的 `usage_metadata` 包含 `input_tokens` / `output_tokens` / `total_tokens`
- 400 错误时会输出 API 返回的具体错误详情，方便排查
- 多片识别时控制台显示 "识别第 N/M 片段..." 进度
- **ali provider 必须用标准 DashScope 端点**，token-plan 端点无 ASR 模型
- 工作区约定：requirements.txt、中文 README、output/ 时间戳命名

<!-- mnemo:start -->
## Mnemo - Persistent Memory

You have a persistent memory system (Mnemo). It preserves high-value long-term context across conversations — not transcripts.

### Core Rules
- **Save selectively**: A memory must meet ≥2 of: (1) useful across sessions, (2) affects future work, (3) would need re-alignment if forgotten.
- **Always specify type** when saving: preference, profile, goal, continuity, fact, decision, rule, or experience.
- **Dedup before saving**: Check if similar memory exists. Prefer updating/replacing over creating duplicates.
- **Distill, don't dump**: Save the essence, not raw conversation. No routine output or one-off debugging noise.
- **Lifecycle**: Memories evolve — continuity→decision (resolved), decision→rule (becomes convention), continuity→fact (answered). Close stale continuity threads.
<!-- mnemo:end -->
