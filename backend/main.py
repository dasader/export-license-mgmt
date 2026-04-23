# backend/main.py
import json
import os
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="수출통제 품목 조회 API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)

_index: Optional[dict] = None


def _reset_cache() -> None:
    global _index
    _index = None


def _build_index(items: list, index: dict) -> None:
    for item in items:
        index[item["control_number"]] = item
        if item.get("children"):
            _build_index(item["children"], index)


def get_index() -> Optional[dict]:
    global _index
    if _index is None:
        data_path = Path(os.environ.get("DATA_PATH", Path(__file__).parent / "data" / "items.json"))
        if not data_path.exists():
            return None
        with open(data_path, encoding="utf-8") as f:
            items = json.load(f)
        _index = {}
        _build_index(items, _index)
    return _index


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/items")
def list_items():
    index = get_index()
    if index is None:
        raise HTTPException(status_code=503, detail="데이터가 준비되지 않았습니다.")
    return sorted(index.keys())


@app.get("/api/items/{control_number:path}")
def get_item(control_number: str):
    index = get_index()
    if index is None:
        raise HTTPException(status_code=503, detail="데이터가 준비되지 않았습니다.")
    item = index.get(control_number)
    if item is None:
        raise HTTPException(
            status_code=404,
            detail=f"통제번호 '{control_number}'를 찾을 수 없습니다."
        )
    return item
