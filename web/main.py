"""PLA 구조설계 조회기 — FastAPI 서버.

실행:
    pip install -r requirements.txt
    uvicorn main:app --reload --port 8000
그 다음 http://127.0.0.1:8000 접속.

데이터 출처는 docs/07-dataset.md, 값은 data.py 에 있다.
"""
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

import data

BASE = Path(__file__).parent
STATIC = BASE / "static"

app = FastAPI(
    title="PLA 구조설계 조회기",
    description="공개 문헌의 FDM PLA 실측 데이터를 조회하고 크리프·피로·필렛 한계를 검증한다.",
    version="0.1.0",
)


@app.get("/api/dataset", tags=["data"])
def dataset() -> dict:
    """전체 데이터셋. 프런트엔드가 이걸 읽어 계산한다."""
    return data.as_dict()


@app.get("/api/health", tags=["data"])
def health() -> dict:
    return {
        "ok": True,
        "infill_points": len(data.INFILL),
        "wall_points": len(data.WALL),
        "gaps": len(data.GAPS),
    }


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(STATIC / "index.html")


app.mount("/static", StaticFiles(directory=STATIC), name="static")
