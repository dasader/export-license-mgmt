# 수출통제 품목 조회 시스템

수출통제 품목표(PDF)를 파싱하여 통제번호 기반으로 검색·조회할 수 있는 웹 서비스입니다.

## 빠른 시작

```bash
# 최초 실행 (items.json 없으면 자동 파싱 후 기동, 1~2분 소요)
docker compose up -d
```

- 프론트엔드: http://localhost:8099
- 백엔드 API: http://localhost:8020

## 사전 준비

`docs/list.pdf` 파일을 프로젝트 루트의 `docs/` 디렉터리에 위치시켜야 합니다.

## 실행 방법

### Docker (권장)

```bash
# 전체 서비스 실행
docker compose up -d

# 개발 서버(Vite) 포함 실행
docker compose --profile dev up -d

# 백엔드 이미지 재빌드
docker compose build backend

# PDF 재파싱 (items.json 삭제 후 재시작)
rm backend/data/items.json && docker compose restart backend
```

### 로컬 개발

**백엔드**

```bash
cd backend
pip install -r requirements.txt -r requirements-dev.txt

# 수동 PDF 파싱
python parse_pdf.py                                  # ../docs/list.pdf → data/items.json
python parse_pdf.py /path/to/list.pdf data/items.json  # 경로 명시

# 서버 실행
uvicorn main:app --reload --port 8000

# 테스트
pytest
pytest tests/test_parser.py -v
pytest tests/test_api.py -v
```

**프론트엔드**

```bash
cd frontend
npm install
npm run dev    # http://localhost:5188 (Vite dev, /api → localhost:8020 프록시)
npm run build  # 프로덕션 빌드
```

## 아키텍처

### 데이터 파이프라인

```
docs/list.pdf → parse_pdf.py → backend/data/items.json
```

PDF는 3열 레이아웃을 가정합니다.
- 왼쪽(x0 ≤ 130): 통제번호
- 가운데(130 < x0 < 440): 한국어 설명
- 오른쪽(x0 ≥ 440): 영어 설명 (무시)

`items.json`은 통제번호의 `.` 깊이로 부모-자식 관계를 결정하는 계층 트리 구조입니다.

```
1A002 → 1A002.a → 1A002.a.1
```

### 컨테이너 구조

```
docker-compose.yml
├── backend      (8020→8000) — uvicorn, docs/list.pdf 마운트, data/ 볼륨
├── frontend     (8099→80)   — Nginx: 정적 서빙 + /api/ 프록시 → backend:8000
└── frontend-dev (5188→5173, profiles: dev) — Vite dev 서버
```

### API 엔드포인트

| 메서드 | 경로 | 설명 |
|--------|------|------|
| GET | `/health` | 헬스체크 |
| GET | `/api/items` | 전체 통제번호 목록 (자동완성용) |
| GET | `/api/items/{control_number}` | 해당 번호 + 하위 항목 반환 |

## 포트

| 서비스 | 호스트 포트 | 컨테이너 포트 |
|--------|------------|--------------|
| backend | 8020 | 8000 |
| frontend (prod) | 8099 | 80 |
| frontend (dev) | 5188 | 5173 |
