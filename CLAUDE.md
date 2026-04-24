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
python parse_pdf.py                                    # ../docs/list.pdf → data/items.json
python parse_pdf.py /path/to/list.pdf data/items.json  # 경로 명시

# 서버 실행
uvicorn main:app --reload --port 8000

# 전체 테스트 (backend/ 디렉터리에서 실행)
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

### 핵심 데이터 흐름

```
docs/list.pdf → parse_pdf.py → backend/data/items.json → FastAPI _index → React UI
```

`items.json`의 각 항목 형태 (프론트엔드 `ControlItem` 인터페이스와 동일):
```json
{
  "control_number": "1A002.a",
  "description": "한국어 설명",
  "children": [ /* 동일 구조 재귀 */ ]
}
```

부모-자식 관계는 `.` 깊이로만 결정 (`1A002` → `1A002.a` → `1A002.a.1`).

### PDF 파서 (`backend/parse_pdf.py`)

3열 레이아웃 기준 (페이지 폭 841pt; 다른 크기면 `scale` 비율로 자동 보정):
- 왼쪽 (x0 ≤ `CN_X_MAX=130`): 통제번호
- 가운데 (`130 < x0 < DESC_X_MAX=440`): 한국어 설명
- 오른쪽 (x0 ≥ 440): 영어 설명 (무시)

`_extract_page_pairs`는 두 포인터 방식으로 y좌표를 비교하여 통제번호와 한국어 설명을 매칭. 통제번호 정규식: `^\d[A-Z]\d{3}([.][a-z0-9]+)*$`

### 백엔드 (`backend/main.py`)

`_index`는 지연 로드(lazy-loaded) 전역 싱글턴. 첫 요청 시 `items.json`을 읽어 `{control_number: item}` 평탄화 딕셔너리로 구축. `DATA_PATH` 환경변수로 JSON 경로 오버라이드.

- `GET /api/items` — 전체 통제번호 목록 (자동완성용)
- `GET /api/items/{control_number:path}` — 해당 번호 + 모든 하위 항목 반환; 미존재 시 404, JSON 미생성 시 503

**테스트 격리:** `_reset_cache()`로 `_index`를 None으로 초기화 + `DATA_PATH` 환경변수를 `tmp_path`로 설정. `test_api.py`의 fixture 참고.

### 프론트엔드 (`frontend/src/`)

`LookupPage`가 상태를 소유하고 `SearchPanel`(입력·자동완성) + `ResultTree`(재귀 트리 렌더링)에 props로 전달.

- `SearchPanel`: 마운트 시 `/api/items`로 전체 목록 fetch → startsWith 필터(최대 10개), ↑↓/Enter/Esc 네비게이션
- `ResultTree`: 기본 펼침, 클릭으로 접기
- `/api` 경로는 `VITE_API_TARGET`(기본 `http://localhost:8020`)으로 프록시

### 컨테이너 구조

```
docker-compose.yml
├── backend      (8020→8000) — uvicorn, docs/list.pdf 마운트, data/ 볼륨
├── frontend     (8099→80)   — Nginx: 정적 서빙 + /api/ 프록시 → backend:8000
└── frontend-dev (5188→5173, profiles: dev) — Vite dev 서버
```

최초 기동 시 `docker-entrypoint.sh`가 `items.json` 존재 여부를 확인하고 없으면 자동 파싱.

## 포트

| 서비스 | 호스트 | 컨테이너 |
|--------|-------|---------|
| backend | 8020 | 8000 |
| frontend (prod) | 8099 | 80 |
| frontend (dev) | 5188 | 5173 |
