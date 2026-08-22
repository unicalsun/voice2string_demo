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
---

# 解说

## 在webui自己的fastapi中存session？还是在这个项目中实现session保存？ 为啥
建议：WebUI 自己的 FastAPI 存 session，voice2txt 这边不加。
原因：
职责分离——voice2txt 是一个纯粹的转写 API 服务，只管"接收音频 → 转写 → 返回结果"。加上 session/认证就变成了一个混合体，违反了你定的 MVC 分层原则。WebUI 是面向用户的交互层，session（登录态、权限、用户偏好）天然是它的职责。
可复用性——voice2txt 保持无状态，将来可以被任何客户端调用（WebUI、命令行、其他服务、CI 流水线），不用绑定某个特定的用户系统。
安全性——API key 和用户认证放在 WebUI 层处理，voice2txt 只通过内网地址被 WebUI 调用，不需要直接暴露给终端用户。当前 allow_origins=["*"] 在生产环境本身也该收紧。
简单性——当前 voice2txt 的数据库已经存了 tasks 和 transcription_results，加 session 表会让 schema 变复杂，而且 WebUI 的 session 模型和转写任务是两个完全不同的领域。

一句话总结：voice2txt 负责"做什么"，WebUI 负责"谁在用"，各管各的。



## uploads   文件夹在哪儿？
uploads 文件夹当前还不存在。
根据 [app/core/config.py](C:\\oc_workspace\\deepagents\\voice2txt\\app\\core\\config.py) 中的默认配置：
UPLOAD_DIR: Path = Path("uploads")  # 相对路径
这是一个相对路径，所以它的实际位置取决于运行服务时的工作目录（cwd）：
- 如果在 C:\oc_workspace\deepagents\voice2txt 下启动服务 → uploads/ 会创建在该目录下
- 代码里有 upload_dir.mkdir(parents=True, exist_ok=True)，第一次上传时会自动创建
目前还没有上传过任何音频，所以这个文件夹还没被生成。


## 通过API调用上传音频，上传后的路径在哪儿？执行完后，音频如何处理？
上传后文件保存在 uploads/ 目录（由 settings.UPLOAD_DIR 配置，当前默认就是项目下的 uploads/），文件名会被重命名为 {UUID}.{原始扩展名}，例如 uploads/550e8400-e29b-41d4-a716-446655440000.wav。
完整流程
```
POST /api/transcription/upload（带音频文件）
│
├─ 1. 验证扩展名（wav/mp3/m4a/ogg/flac/aac）
├─ 2. 检查文件大小（上限 100MB）
├─ 3. 保存到 uploads/{uuid}.{ext}
├─ 4. 写入 tasks 表（status=pending）
└─ 5. 后台任务触发 process_task()
        │
        ├─ status → processing
        ├─ 调用 agent.process_audio(file_path)
        │     └─ ASR 转写 → LLM 整理 → 保存 output/
        ├─ 结果写入 transcription_results 表
        ├─ status → completed
        └─ 出错时 status → failed（记录 error_message）
```
处理后音频如何处理
音频文件本身没有任何删除或清理逻辑，处理完成后 uploads/ 里的原始音频会一直保留，除非手动删除或后续加清理逻辑。




## 



## 







