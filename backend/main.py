# backend/main.py
import json
import os
import threading
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="수출통제 품목 조회 API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)

DATA_NOT_READY = "데이터가 준비되지 않았습니다."
DEFAULT_DATA_PATH = Path(__file__).parent / "data" / "items.json"

_index: dict[str, dict] | None = None
_sorted_numbers: list[str] = []
_build_lock = threading.Lock()


def _reset_cache() -> None:
    global _index, _sorted_numbers
    _index = None
    _sorted_numbers = []


def _flatten(items: list[dict]) -> dict[str, dict]:
    index: dict[str, dict] = {}
    for item in items:
        index[item["control_number"]] = item
        if item.get("children"):
            index.update(_flatten(item["children"]))
    return index


def get_index() -> dict[str, dict] | None:
    global _index, _sorted_numbers
    if _index is not None:
        return _index
    # Double-checked locking: concurrent first requests must not each rebuild.
    with _build_lock:
        if _index is None:
            data_path = Path(os.environ.get("DATA_PATH", DEFAULT_DATA_PATH))
            if not data_path.exists():
                return None
            with open(data_path, encoding="utf-8") as f:
                items = json.load(f)
            idx = _flatten(items)
            # Publish _sorted_numbers before _index: any reader that sees a
            # non-None _index (the fast-path guard) is then guaranteed a
            # populated _sorted_numbers.
            _sorted_numbers = sorted(idx)
            _index = idx
    return _index


def require_index() -> dict:
    index = get_index()
    if index is None:
        raise HTTPException(status_code=503, detail=DATA_NOT_READY)
    return index


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/items")
def list_items():
    require_index()
    return _sorted_numbers


@app.get("/api/items/{control_number:path}")
def get_item(control_number: str):
    index = require_index()
    item = index.get(control_number)
    if item is None:
        raise HTTPException(
            status_code=404,
            detail=f"통제번호 '{control_number}'를 찾을 수 없습니다.",
        )
    return item
