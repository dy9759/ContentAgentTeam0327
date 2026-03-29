"""FastAPI server wrapping the content production pipeline.

IMPORTANT: Start this server manually (not via preview_start) so the Claude CLI
subprocess inherits your authenticated session:

    uvicorn server:app --reload --port 8001

Then open http://localhost:8001 in your browser.
"""

import json
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, StreamingResponse
from pydantic import BaseModel

from orchestrator import run_pipeline, run_pipeline_stream

load_dotenv()

app = FastAPI(title="Content Agent Team", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ContentRequest(BaseModel):
    theme: str


class ContentResponse(BaseModel):
    theme: str
    result: str


@app.get("/", response_class=HTMLResponse)
async def root():
    html_path = Path(__file__).parent / "index.html"
    return HTMLResponse(content=html_path.read_text(encoding="utf-8"))


@app.post("/generate", response_model=ContentResponse)
async def generate(req: ContentRequest):
    try:
        result = await run_pipeline(req.theme)
    except Exception as e:
        result = f"❌ Pipeline 执行出错: {type(e).__name__}: {e}"
    return ContentResponse(theme=req.theme, result=result)


@app.post("/generate-stream")
async def generate_stream(req: ContentRequest):
    """SSE streaming endpoint — sends real-time progress events."""

    async def event_generator():
        async for event in run_pipeline_stream(req.theme):
            yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.get("/health")
async def health():
    return {"status": "healthy"}
