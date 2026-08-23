
# ✅ 改造完成

已将 voice2txt 项目从 python main.py 改造为 FastAPI 应用，支持 HTTP API 请求。

---

# 📁 新增项目结构
```
voice2txt/
├── app/
│   ├── core/
│   │   ├── config.py          # 应用配置（数据库、服务等）
│   │   └── database.py        # SQLAlchemy 数据库连接
│   ├── models/
│   │   └── task.py            # 数据模型（tasks, transcription_results）
│   ├── routers/
│   │   └── transcription.py   # API 路由端点
│   ├── schemas/
│   │   └── task.py            # Pydantic 请求/响应模型
│   ├── services/
│   │   └── transcription.py   # 业务逻辑服务
│   └── main.py                # FastAPI 应用入口
├── run.py                     # 启动脚本
├── init_db.py                 # 数据库初始化脚本
├── .env                       # 环境变量配置
└── requirements.txt           # 更新的依赖清单
```
---

# 🗄️ 数据库表结构
```
┌───────────────────────┬─────────────────────────────────────────────┐
│         表名          │                    用途                     │
├───────────────────────┼─────────────────────────────────────────────┤
│ tasks                 │ 转写任务（ID、文件名、状态、ASR/LLM配置等） │
├───────────────────────┼─────────────────────────────────────────────┤
│ transcription_results │ 转写结果（原文、纠正文本、token用量等）     │
└───────────────────────┴─────────────────────────────────────────────┘
```
---

# 🚀 启停命令

## 1. 安装依赖
pip install -r requirements.txt

## 2. 配置 .env（数据库连接、API Keys）

# 3. 初始化数据库
python init_db.py

## 4. 启动服务
python run.py

## 或 uvicorn 启动
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

## 停止服务: Ctrl+C 或 kill <PID>

---

# 📚 API 接口
```
┌────────────────────────────────────────────┬────────┬──────────────┐
│                    端点
├────────────────────────────────────────────┼────────┼──────────────┤
│ /api/transcription/upload                  │ POST   │ 上传音频文件 │
├───────────────────────────────────────────
│ /api/transcription/tasks                   │ GET    │ 获取任务列表 │
├────────────────────────────────────────────┼────────┼──────────────┤
│ /api/transcription/tasks/{task_id}
├────────────────────────────────────────────┼────────┼──────────────┤
│ /api/transcription/tasks/{task_id}/result  │ GET    │ 获取转写结果 │
├────────────────────────────────────────────┼────────┼──────────────┤
│ /api/transcription/tasks/{task_id}/process │ POST   │ 重试失败任务 │
├────────────────────────────────────────────┼────────┼──────────────┤
│ /api/transcription/tasks/{task_id}
└────────────────────────────────────────────┴────────┴──────────────┘
```
API 文档: http://localhost:8000/docs (Swagge

---
# 💡 使用示例
```

# 上传音频
curl -X POST http://localhost:8000/api/transcription/upload \
  -F "file=@audio.wav"

# 查询任务
curl http://localhost:8000/api/transcription/tasks/{task_id}

```
