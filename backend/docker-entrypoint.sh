#!/bin/sh
set -e

if [ ! -f /app/data/items.json ]; then
    echo "[init] items.json 없음 → PDF 파싱 시작..." >&2
    python parse_pdf.py docs/list.pdf data/items.json
    echo "[init] 파싱 완료." >&2
else
    echo "[init] items.json 이미 존재, 파싱 건너뜀." >&2
fi

exec uvicorn main:app --host 0.0.0.0 --port 8000
