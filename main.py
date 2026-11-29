import json
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from src.pipeline import processing_stream
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI()

@app.get("/api/stream")
def stream(theory: str):
    def gen():
        for ev in processing_stream(theory):
            yield f"data: {json.dumps(ev)}\n\n"
    return StreamingResponse(
        gen(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )

app.mount("/", StaticFiles(directory=BASE_DIR / "static", html=True), name="static")