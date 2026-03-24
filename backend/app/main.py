from __future__ import annotations

import os
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, RedirectResponse

from app.schemas import ParseVocabResponse, PreviewRequest, PreviewResponse, TransformRequest, TransformResult
from app.services.transform import transform_text
from app.services.vocab import parse_vocab_upload


app = FastAPI(title="Immersive Reader API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/vocab/parse", response_model=ParseVocabResponse)
async def parse_vocab(file: UploadFile = File(...)) -> ParseVocabResponse:
    if not file.filename:
        raise HTTPException(status_code=400, detail="文件名不能为空")

    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="上传文件为空")

    parsed = parse_vocab_upload(filename=file.filename, content=raw)
    return ParseVocabResponse(entries=parsed.entries, warnings=parsed.warnings)


@app.post("/api/text/transform", response_model=TransformResult)
def transform(req: TransformRequest) -> TransformResult:
    if len(req.text) > 200000:
        raise HTTPException(status_code=400, detail="文本过长，请按章节处理。")

    return transform_text(req)


@app.post("/api/text/preview", response_model=PreviewResponse)
def preview(req: PreviewRequest) -> PreviewResponse:
    result = transform_text(req)
    ranked = sorted(result.replacements, key=lambda item: item.score, reverse=True)
    return PreviewResponse(replacements=ranked[: req.limit], stats=result.stats, notices=result.notices)


# Bundle Frontend
FRONTEND_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "..", "frontend", "dist")

if os.path.exists(FRONTEND_PATH):
    app.mount("/assets", StaticFiles(directory=os.path.join(FRONTEND_PATH, "assets")), name="assets")

    @app.get("/")
    async def serve_index():
        return FileResponse(os.path.join(FRONTEND_PATH, "index.html"))

    @app.get("/{rest_of_path:path}")
    async def serve_static_or_index(rest_of_path: str):
        file_path = os.path.join(FRONTEND_PATH, rest_of_path)
        if os.path.isfile(file_path):
            return FileResponse(file_path)
        return FileResponse(os.path.join(FRONTEND_PATH, "index.html"))


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)
