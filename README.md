# Immersive Reader MVP

本地 Web 应用：把中文章节中与词表释义语义相近的词/短语替换为英文，用于沉浸式阅读记忆。

## 技术栈

- 前端：React + TypeScript + Vite
- 后端：FastAPI + Python
- NLP：jieba + scikit-learn (TF-IDF + cosine similarity)

## 功能

- 上传词表（CSV/TXT，推荐 `英文,词性,中文释义`）
- 输入小说文本（推荐 1k-10k 字/章）
- 语义替换（词+短语，最长优先，冲突消解）
- 替换强度切换（保守/平衡/激进）
- 学习显示模式切换（英文(中文)/纯英文/中文高亮）
- 点击替换词查看释义并临时还原中文
- 一键还原原文

## API

- `POST /api/vocab/parse`
- `POST /api/text/transform`
- `POST /api/text/preview`
- `GET /health`

## 本地运行

### 1) 后端

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### 2) 前端

```powershell
cd frontend
npm install
npm run dev
```

默认前端使用 `http://127.0.0.1:8000`，可通过环境变量 `VITE_API_BASE` 覆盖。

## 测试

```powershell
cd backend
pytest -q
```

测试覆盖：词表解析、语义命中、冲突消解、API 集成。
