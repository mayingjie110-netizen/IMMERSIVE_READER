# Immersive Reader MVP

一个本地 Web 应用：把中文章节中与词表释义语义相近的词或短语替换为英文，帮助进行沉浸式阅读记忆。

## 功能

- 上传词表，支持 `CSV` 和 `TXT`
- 输入中文文本并生成学习版结果
- 支持词和短语替换，包含冲突消解
- 支持保守、平衡、激进三档替换强度
- 支持三种显示模式：`英文(中文)`、`纯英文`、`中文高亮`
- 点击替换词可临时还原中文并查看释义
- 提供预览接口和完整替换接口

## 技术栈

- 前端：React + TypeScript + Vite
- 后端：FastAPI + Python (极致轻量化，移除 sklearn/numpy)
- NLP：jieba + 自研轻量级 TF-IDF 匹配引擎

## 优势 (2.0 轻量版)

- **零依赖运行**：移除了 500MB+ 的机器学习库，后端环境极其精简。
- **前后端合一**：后端直接托管前端打包后的 `dist` 目录，单进程启动。
- **高性能**：自研匹配算法针对中文沉浸式阅读优化，响应更快。

## 仓库结构

```text
.
├─ backend/    FastAPI API 和文本替换逻辑
├─ frontend/   React 前端
├─ scripts/    一键安装与启动脚本
└─ docker-compose.yml
```

## 最低门槛运行方式

要求：

- Python 3.11
- Node.js 20+

### Windows

首次安装依赖：

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\setup.ps1
```

一键启动前后端：

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\dev.ps1
```

### macOS / Linux

首次安装依赖：

```bash
bash ./scripts/setup.sh
```

一键启动前后端：

```bash
bash ./scripts/dev.sh
```

启动完成后访问：

- 前端：[http://127.0.0.1:5173](http://127.0.0.1:5173)
- 后端健康检查：[http://127.0.0.1:8000/health](http://127.0.0.1:8000/health)

## Docker 方式

如果你不想在本机安装 Python 和 Node，也可以直接使用 Docker：

```bash
docker compose up --build
```

停止：

```bash
docker compose down
```

## 手动启动

### 后端

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### 前端

```powershell
cd frontend
npm ci
npm run dev
```

默认前端会请求 `http://127.0.0.1:8000`。

如果你想改后端地址，可以设置环境变量：

```powershell
$env:VITE_API_BASE="http://127.0.0.1:8000"
npm run dev
```

## API

- `POST /api/vocab/parse`
- `POST /api/text/preview`
- `POST /api/text/transform`
- `GET /health`

## 测试与构建

### 后端测试

```powershell
cd backend
pytest -q
```

### 前端构建

```powershell
cd frontend
npm ci
npm run build
```

## GitHub 友好约定

- 不提交 `frontend/node_modules`、`frontend/dist`、`backend/.venv`
- 不提交本地运行目录，例如 `.run`、`.tmp`
- 保留 `frontend/package-lock.json`，确保依赖安装结果稳定
- 已包含基础 GitHub Actions CI：推送后会自动跑后端测试和前端构建