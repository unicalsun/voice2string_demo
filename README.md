# voice2txt - 语音转文字 API 服务

基于 **deepagents 0.7.7** 框架的语音转文字工具，提供 RESTful API 接口。

## 功能特性

- ✅ 音频文件上传与转写
- ✅ 多种 ASR provider 支持（mimo, ali, openai_whisper）
- ✅ 多种 LLM provider 支持（deepseek, openai）
- ✅ 任务状态跟踪
- ✅ 异步处理大文件
- ✅ PostgreSQL 数据持久化
- ✅ Swagger/ReDoc API 文档
- ✅ 完整的输出接口供前端展示

## 快速开始

### 1. 环境准备

```bash
# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env 填写 API Keys
```

### 2. 初始化数据库

```bash
python init_db.py
```

### 3. 启动服务

```bash
# 开发模式（支持热重载）
python run.py

# 或使用 uvicorn 直接启动
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 4. 访问 API 文档

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

---

## API 接口

### 上传音频文件

```bash
# 方式一：根路径（兼容 WebUI）
curl -X POST http://localhost:8000/api/transcription \
  -F "file=@/path/to/audio.wav"

# 方式二：标准路径
curl -X POST http://localhost:8000/api/transcription/upload \
  -F "file=@/path/to/audio.wav"
```

**响应示例：**
```json
{
  "id": 1,
  "task_id": "550e8400-e29b-41d4-a716-446655440000",
  "filename": "audio.wav",
  "file_size": 1024000,
  "status": "pending",
  "created_at": "2026-08-22T10:00:00"
}
```

### 获取完整输出结果（推荐）

```bash
curl http://localhost:8000/api/transcription/tasks/{task_id}/output
```

**响应示例：**
```json
{
  "task_id": "550e8400-e29b-41d4-a716-446655440000",
  "filename": "audio.wav",
  "file_size": 1024000,
  "status": "completed",
  "error_message": null,
  "transcription": {
    "raw_text": "ASR原始识别文本...",
    "corrected_text": "LLM纠正后的文本...",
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
  },
  "config": {
    "asr_provider": "mimo",
    "asr_model": "mimo-v2.5-asr",
    "llm_provider": "deepseek",
    "llm_model": "deepseek-v4-flash"
  }
}
```

### 获取任务列表

```bash
curl http://localhost:8000/api/transcription/tasks
```

### 获取任务详情

```bash
curl http://localhost:8000/api/transcription/tasks/{task_id}
```

### 获取转写结果

```bash
curl http://localhost:8000/api/transcription/tasks/{task_id}/result
```

### 重试失败任务

```bash
curl -X POST http://localhost:8000/api/transcription/tasks/{task_id}/process
```

### 删除任务

```bash
curl -X DELETE http://localhost:8000/api/transcription/tasks/{task_id}
```

---

## 前端集成示例

### JavaScript/TypeScript

```javascript
// 上传音频并获取转写结果
async function transcribeAudio(audioFile) {
  // 1. 上传音频
  const formData = new FormData();
  formData.append('file', audioFile);
  
  const uploadRes = await fetch('/api/transcription', {
    method: 'POST',
    body: formData
  });
  const { task_id } = await uploadRes.json();
  
  // 2. 轮询结果
  while (true) {
    const res = await fetch(`/api/transcription/tasks/${task_id}/output`);
    const data = await res.json();
    
    if (data.status === 'completed') {
      return data;  // 返回完整结果
    } else if (data.status === 'failed') {
      throw new Error(data.error_message);
    }
    
    // 等待 2 秒后继续轮询
    await new Promise(r => setTimeout(r, 2000));
  }
}

// 使用示例
try {
  const result = await transcribeAudio(audioFile);
  console.log('转写文本:', result.transcription.corrected_text);
  console.log('Token用量:', result.usage.total_tokens);
  console.log('处理时长:', result.timing.duration_seconds, '秒');
} catch (error) {
  console.error('转写失败:', error.message);
}
```

---

## 项目结构

```
voice2txt/
├── app/                          # FastAPI 应用
│   ├── core/                     # 核心配置
│   │   ├── config.py            # 应用配置
│   │   └── database.py          # 数据库连接
│   ├── models/                   # SQLAlchemy 模型
│   │   └── task.py              # 任务和结果模型
│   ├── routers/                  # API 路由
│   │   └── transcription.py     # 转写 API
│   ├── schemas/                  # Pydantic 模型
│   │   └── task.py              # 请求/响应模型
│   ├── services/                 # 业务逻辑
│   │   └── transcription.py     # 转写服务
│   └── main.py                   # FastAPI 应用入口
├── config.py                     # 原有配置加载（保留）
├── agent.py                      # 原有 agent 逻辑（保留）
├── asr.py                        # ASR 语音识别模块（保留）
├── run.py                        # 启动脚本
├── init_db.py                    # 数据库初始化脚本
├── requirements.txt              # 依赖清单
├── .env                          # 环境变量配置
└── .env.example                  # 环境变量模板
```

---

## 配置说明

### 数据库配置

在 `.env` 文件中配置 PostgreSQL 连接：

```
DATABASE_URL=postgresql://postgres:123456@192.168.3.12:1921/voice2txt
```

### API Keys

根据使用的 provider 配置对应的 API Key：

- **ASR**: `MIMO_API_KEY`, `DASHSCOPE_API_KEY`, `OPENAI_API_KEY`
- **LLM**: `DEEPSEEK_API_KEY`, `OPENAI_API_KEY`

---

## 数据库表结构

### tasks 表

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键 |
| task_id | VARCHAR(36) | UUID 任务标识 |
| filename | VARCHAR(255) | 原始文件名 |
| file_path | VARCHAR(500) | 文件存储路径 |
| file_size | INTEGER | 文件大小（字节） |
| status | VARCHAR(20) | 状态: pending, processing, completed, failed |
| error_message | TEXT | 错误信息 |
| created_at | DATETIME | 创建时间 |
| updated_at | DATETIME | 更新时间 |
| completed_at | DATETIME | 完成时间 |
| asr_provider | VARCHAR(50) | ASR provider |
| asr_model | VARCHAR(100) | ASR 模型 |
| llm_provider | VARCHAR(50) | LLM provider |
| llm_model | VARCHAR(100) | LLM 模型 |

### transcription_results 表

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键 |
| task_id | INTEGER | 外键关联 tasks |
| raw_text | TEXT | ASR 原始识别文本 |
| corrected_text | TEXT | LLM 纠正后文本 |
| output_path | VARCHAR(500) | 输出文件路径 |
| input_tokens | INTEGER | 输入 tokens |
| output_tokens | INTEGER | 输出 tokens |
| total_tokens | INTEGER | 总 tokens |
| created_at | DATETIME | 创建时间 |

---

## 启停命令

### 启动服务

```bash
# 方式一：使用启动脚本
python run.py

# 方式二：使用 uvicorn
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 方式三：生产环境（后台运行）
nohup uvicorn app.main:app --host 0.0.0.0 --port 8000 > app.log 2>&1 &
```

### 停止服务

```bash
# Windows
netstat -ano | findstr :8000 | findstr LISTENING
taskkill /PID <PID> /F

# Linux/macOS
ps aux | grep uvicorn
kill <PID>
```

---

## API 接口汇总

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

---

## 注意事项

- 确保 PostgreSQL 数据库已创建并可访问
- 音频文件支持格式：wav, mp3, m4a, ogg, flac, aac
- 大文件处理会自动分片，需要安装 ffmpeg
- 任务处理为异步操作，上传后返回任务 ID，可轮询查询状态
- Windows 终端需设置 UTF-8 编码：`chcp 65001`

## 相关文档

- [AGENTS.md](./AGENTS.md) - 项目架构和 ASR/LLM provider 详细说明
