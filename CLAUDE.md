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

부모-자식 관계는 `.` 깊이로만 결정 (`1A002` → `1A002.a` → `1A002.a.1`). 파싱 전 `docs/list.pdf`가 프로젝트 루트 `docs/`에 있어야 함(컨테이너에 마운트).

### PDF 파서 (`backend/parse_pdf.py`)

3열 레이아웃 기준 (기준 페이지 폭 `REFERENCE_PAGE_WIDTH=841`; 다른 크기면 `scale` 비율로 모든 x 임계값 자동 보정):
- 왼쪽 (x0 ≤ `CN_X_MAX`): 통제번호
- 가운데 (`DESC_X_MIN < x0 < DESC_X_MAX=440`): 한국어 설명
- 오른쪽 (x0 ≥ 440): 영어 설명 (무시)

`CN_X_MAX`·`DESC_X_MIN`은 단일 소스 `CN_DESC_BOUNDARY=130`에서 파생(drift 방지). `_extract_page_pairs`는 두 포인터 방식으로 y좌표를 비교(`Y_TOLERANCE` slack)하여 통제번호와 한국어 설명을 매칭하며, `NOTE_RE`(`주:`/`주의:` 등)에 걸리는 블록부터는 설명에서 제외. 통제번호 정규식: `^\d[A-Z]\d{3}(?:\.[a-z0-9]+)*$`

### 백엔드 (`backend/main.py`)

`_index`(+ `_sorted_numbers` 정렬 캐시)는 지연 로드 전역 싱글턴. 첫 요청 시 `items.json`을 읽어 `_flatten`이 `{control_number: item}` 평탄화 딕셔너리를 구축. 빌드는 `threading.Lock` double-checked locking으로 보호(동시 첫 요청의 중복 빌드 방지). `_sorted_numbers`는 `_index`보다 **먼저** 발행되어, fast-path에서 `_index`를 본 reader는 항상 채워진 정렬 리스트를 보장받음. `DATA_PATH` 환경변수로 JSON 경로 오버라이드(기본 `DEFAULT_DATA_PATH`).

- `GET /health` — 헬스체크
- `GET /api/items` — 전체 통제번호 목록 (정렬 캐시 반환, 자동완성용)
- `GET /api/items/{control_number:path}` — 해당 번호 + 모든 하위 항목 반환

데이터 가드는 `require_index()` 헬퍼로 일원화: JSON 미생성 시 `DATA_NOT_READY`(503), 번호 미존재 시 404.

**테스트 격리:** `backend/tests/conftest.py`의 `make_client` fixture가 `DATA_PATH`를 지정 경로로 설정(기존 값 저장/복원) + `_reset_cache()` 호출. `test_api.py`는 이 fixture 위에 `client_with_data`/`client_no_data`를 빌드. `conftest.py`가 `sys.path` 부트스트랩도 담당하므로 테스트 모듈은 `from parse_pdf/main import …`을 그대로 사용.

### 프론트엔드 (`frontend/src/`)

`LookupPage`가 모든 상태(`allNumbers`/`loading`/`result`/`error`)를 소유하고 `SearchPanel`(입력·자동완성) + `ResultTree`(재귀 트리 렌더링)에 props로 전달.

- `LookupPage`: 마운트 시 `fetchAllNumbers()`로 전체 목록 fetch(`AbortController`로 cleanup — StrictMode 이중 fetch 방지). `handleSearch`는 새 조회 전 직전 in-flight 요청을 abort하여 응답 순서 역전 차단.
- `SearchPanel`: `allNumbers`를 받아 `useMemo`로 startsWith 필터(최대 `MAX_SUGGESTIONS=10`), ↑↓/Enter/Esc 네비게이션. dropdown 표시는 effect가 아닌 `handleChange`에서 직접 관리.
- `api/client.ts`: 에러 메시지는 백엔드 응답 `detail`을 읽어 단일 출처 유지(`errorMessage`). `fetchItem`/`fetchAllNumbers`는 `AbortSignal` 옵션 수용.
- `ResultTree`: 기본 펼침, 클릭으로 접기
- `/api` 경로는 `VITE_API_TARGET`(기본 `http://localhost:8020`)으로 프록시

**스타일 규약:** 색상은 `src/index.css`의 Tailwind v4 `@theme` 블록(`--color-ink`, `--color-paper` 등)에 정의 → `text-ink`·`bg-paper`·`border-border` 등 **생성된 유틸리티**를 사용. `[var(--color-*)]` arbitrary 값은 쓰지 말 것.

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
