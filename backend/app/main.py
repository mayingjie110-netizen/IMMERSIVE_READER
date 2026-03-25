from __future__ import annotations

import os
import mimetypes
import sys
from fastapi import FastAPI, File, HTTPException, UploadFile, Response
from fastapi.middleware.cors import CORSMiddleware

# Fix for Windows: ensure mimetypes are correctly identified
mimetypes.init()
mimetypes.add_type('application/javascript', '.js')
mimetypes.add_type('text/css', '.css')
mimetypes.add_type('text/html', '.html')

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


# Bundle Frontend Logic
def get_frontend_path():
    # If running in a PyInstaller bundle, use _MEIPASS
    if getattr(sys, 'frozen', False):
        return os.path.join(sys._MEIPASS, "frontend", "dist")
    # If running in development, use relative path
    return os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "..", "frontend", "dist"))

FRONTEND_PATH = get_frontend_path()

def get_static_response(file_path: str) -> Response:
    if not os.path.isfile(file_path):
        # Fallback to index.html for SPA
        file_path = os.path.join(FRONTEND_PATH, "index.html")
    
    mime_type, _ = mimetypes.guess_type(file_path)
    if not mime_type:
        mime_type = "application/octet-stream"
        
    # Read as bytes to avoid encoding issues with FileResponse on some Windows setups
    with open(file_path, "rb") as f:
        content = f.read()
    
    # Force UTF-8 for text-based files
    if mime_type.startswith("text/") or mime_type == "application/javascript":
        media_type = f"{mime_type}; charset=utf-8"
    else:
        media_type = mime_type
        
    return Response(content=content, media_type=media_type)

if os.path.exists(FRONTEND_PATH):
    @app.get("/")
    async def serve_index():
        return get_static_response(os.path.join(FRONTEND_PATH, "index.html"))

    @app.get("/{rest_of_path:path}")
    async def serve_static(rest_of_path: str):
        # Prevent accessing outside dist
        safe_path = os.path.join(FRONTEND_PATH, rest_of_path)
        if not safe_path.startswith(FRONTEND_PATH):
             return get_static_response(os.path.join(FRONTEND_PATH, "index.html"))
             
        return get_static_response(safe_path)
else:
    print(f"Warning: Frontend dist not found at {FRONTEND_PATH}")


if __name__ == "__main__":
    import uvicorn
    import webbrowser
    import traceback
    from threading import Timer

    # When frozen, we must disable reload
    is_frozen = getattr(sys, "frozen", False)

    # Fix for --noconsole mode: redirect stdout/stderr
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w")

    host = "127.0.0.1"
    port = 8000
    url = f"http://{host}:{port}"

    def open_browser():
        try:
            webbrowser.open(url)
        except:
            pass

    try:
        if is_frozen:
            # Open browser after a short delay to ensure server is up
            Timer(1.5, open_browser).start()
            uvicorn.run(
                app, 
                host=host, 
                port=port, 
                log_level="info",
                workers=1 # Ensure single process in frozen mode
            )
        else:
            uvicorn.run(
                "app.main:app", 
                host=host, 
                port=port, 
                reload=True,
                log_level="info"
            )
    except Exception:
        if is_frozen:
            # Write error to file if frozen and it crashes
            with open("error.log", "w") as f:
                traceback.print_exc(file=f)
        raise
