# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

### Docker (권장 — 전체 서비스)

```bash
# 최초 실행 (items.json 없으면 자동 파싱 후 기동, 1~2분 소요)
docker compose up -d

# 개발 서버 포함 실행
docker compose --profile dev up -d

# 백엔드 이미지 재빌드
docker compose build backend

# 파싱 재실행 (items.json 삭제 후 재시작)
rm backend/data/items.json && docker compose restart backend
```

### 로컬 개발 (백엔드)

```bash
cd backend
pip install -r requirements.txt -r requirements-dev.txt

# 수동 PDF 파싱
python parse_pdf.py                        # ../docs/a.pdf → data/items.json
python parse_pdf.py /path/to/a.pdf data/items.json  # 경로 명시

# 서버 실행
uvicorn main:app --reload --port 8000

# 전체 테스트
pytest

# 특정 테스트
pytest tests/test_parser.py::test_build_tree_with_children -v
pytest tests/test_api.py -v
```

### 로컬 개발 (프론트엔드)

```bash
cd frontend
npm install
npm run dev    # http://localhost:5188 (Vite dev, /api → localhost:8020 프록시)
npm run build  # 프로덕션 빌드
```

## 아키텍처

### 데이터 파이프라인

`docs/a.pdf` (585페이지 수출통제 품목표) → `parse_pdf.py` → `backend/data/items.json`

PDF는 3열 레이아웃: 왼쪽(통제번호, x0 ≤ 130), 가운데(한국어 설명, 130 < x0 < 440), 오른쪽(영어, 무시). 페이지 너비가 841pt 기준이며 다른 크기면 스케일 자동 보정.

`items.json`은 계층 트리 구조 (통제번호의 `.` 깊이로 부모-자식 결정):
```
1A002 → 1A002.a → 1A002.a.1
```

### 백엔드 (`backend/main.py`)

FastAPI 서버. 시작 시 `items.json`을 메모리 인덱스(`_index: dict`)에 로드. `DATA_PATH` 환경변수로 JSON 경로 오버라이드 가능(테스트 격리에 활용).

- `GET /health` — 헬스체크
- `GET /api/items` — 전체 통제번호 목록 (자동완성용)
- `GET /api/items/{control_number:path}` — 해당 번호 + 모든 하위 항목 반환; 미존재 시 404, JSON 미생성 시 503

### 프론트엔드 (`frontend/src/`)

`LookupPage` → `SearchPanel` + `ResultTree` 구조.

- `SearchPanel`: startsWith 자동완성(최대 10개), ↑↓/Enter/Esc 키보드 네비게이션
- `ResultTree`: 재귀 트리 렌더링, 기본 펼침, 클릭으로 접기

Vite dev 서버에서 `/api` 경로는 `VITE_API_TARGET`(기본 `http://localhost:8020`)으로 프록시.

### 컨테이너 구조

```
docker-compose.yml
├── backend (8020→8000) — uvicorn, docs/a.pdf 마운트, data/ 볼륨
├── frontend (8099→80)  — Nginx: 정적 서빙 + /api/ 프록시 → backend:8000
└── frontend-dev (5188→5173, profiles: dev) — Vite dev 서버
```

최초 기동 시 `docker-entrypoint.sh`가 `items.json` 존재 여부를 확인하고 없으면 자동 파싱.

### 테스트

- `tests/test_parser.py` — `parse_pdf.py`의 `has_korean`, `is_control_number`, `build_tree` 유닛 테스트
- `tests/test_api.py` — `DATA_PATH` 환경변수 + `_reset_cache()`로 파일시스템 격리, `TestClient` 사용

## 주요 상수

`parse_pdf.py`의 레이아웃 임계값: `CN_X_MAX=130`, `DESC_X_MIN=130`, `DESC_X_MAX=440`. PDF 레이아웃 변경 시 이 값을 조정.

## 포트

| 서비스 | 호스트 | 컨테이너 |
|--------|-------|---------|
| backend | 8020 | 8000 |
| frontend (prod) | 8099 | 80 |
| frontend (dev) | 5188 | 5173 |
