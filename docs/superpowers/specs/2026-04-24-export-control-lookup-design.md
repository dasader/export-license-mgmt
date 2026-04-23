# 수출통제 품목 조회 서비스 설계

**날짜:** 2026-04-24  
**프로젝트:** `20_export-license-mgmt`

---

## 1. 개요

`docs/a.pdf`에 수록된 수출통제 품목 목록을 파싱하여, 통제번호 입력 시 해당 항목과 모든 하위 항목의 한국어 설명을 반환하는 서비스.

---

## 2. 아키텍처

### 구성 요소

| 구성 요소 | 역할 |
|-----------|------|
| `parse_pdf.py` | PDF → `data/items.json` 변환 (1회 실행 스크립트) |
| FastAPI 백엔드 | JSON을 로드하여 검색 API 제공 |
| React(Vite) 프론트엔드 | 통제번호 입력 및 결과 표시 UI |
| Nginx | 프론트엔드 정적 파일 서빙 + 백엔드 API 프록시 |
| docker-compose | 전체 서비스 오케스트레이션 |

### 디렉터리 구조

```
20_export-license-mgmt/
├── backend/
│   ├── parse_pdf.py          # PDF 파싱 스크립트 (1회 실행)
│   ├── main.py               # FastAPI 앱
│   ├── data/
│   │   └── items.json        # 파싱 결과 (parse_pdf.py 실행 후 생성)
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── App.tsx
│   │   ├── index.css
│   │   ├── api/
│   │   │   └── client.ts
│   │   ├── components/
│   │   │   ├── SearchPanel.tsx
│   │   │   └── ResultTree.tsx
│   │   ├── pages/
│   │   │   └── LookupPage.tsx
│   │   └── types.ts
│   ├── nginx.conf
│   ├── package.json
│   ├── vite.config.ts
│   └── Dockerfile
├── docs/
│   ├── a.pdf
│   └── superpowers/specs/
│       └── 2026-04-24-export-control-lookup-design.md
└── docker-compose.yml
```

### 포트 배정

| 서비스 | 호스트 포트 | 컨테이너 포트 | 기술 |
|--------|-----------|-------------|------|
| backend | **8020** | 8000 | FastAPI |
| frontend (prod) | **8099** | 80 | Nginx (정적 빌드 + API 프록시) |
| frontend (dev) | **5188** | 5173 | Vite dev 서버 |

---

## 3. 데이터 모델

### PDF 파싱 규칙

- 통제번호 패턴: `^\d[A-Z]\d{3}(\.[a-z0-9]+)*$` (예: `1A002`, `1A002.a`, `1A002.a.1`)
- 괄호로 표현되는 통제체제 코드는 무시: `(IL1.A.1)`, `(MT6A.1)` 등
- 설명은 한국어 텍스트만 추출: PDF 각 페이지에서 한글 유니코드 범위(가-힣)를 포함하는 줄을 한국어 설명으로 판단
- 영어 설명 블록(모두 ASCII인 줄의 연속)은 파싱 시 건너뜀
- 계층 구조: 통제번호의 점(`.`) 깊이로 부모-자식 관계 결정

### items.json 구조

```json
[
  {
    "control_number": "1A002",
    "description": "\"복합재료\" 구조물 또는 적층물(laminates)로서...",
    "children": [
      {
        "control_number": "1A002.a",
        "description": "다음 중 하나로 만들어진 것:",
        "children": [
          {
            "control_number": "1A002.a.1",
            "description": "유기 \"매트릭스\"와 1C010.c. 또는 1C010.d.에...",
            "children": []
          }
        ]
      }
    ]
  }
]
```

---

## 4. API 설계

### 엔드포인트

| 메서드 | 경로 | 설명 |
|--------|------|------|
| `GET` | `/api/items/{control_number}` | 해당 번호 + 모든 하위 항목 반환 (계층적 매칭) |
| `GET` | `/api/items` | 전체 통제번호 목록 반환 (자동완성용, 번호만 포함) |
| `GET` | `/health` | 헬스체크 |

### 응답 예시

**`GET /api/items/1A002`**
```json
{
  "control_number": "1A002",
  "description": "\"복합재료\" 구조물 또는 적층물...",
  "children": [
    {
      "control_number": "1A002.a",
      "description": "다음 중 하나로 만들어진 것:",
      "children": [...]
    }
  ]
}
```

**`GET /api/items` (자동완성용)**
```json
["1A001", "1A002", "1A002.a", "1A002.a.1", ...]
```

**404 응답 (미존재 번호)**
```json
{"detail": "통제번호 '9Z999'를 찾을 수 없습니다."}
```

---

## 5. 프론트엔드 설계

### 디자인 시스템 (12번 프로젝트 동일)

- **CSS**: Tailwind CSS v4 (`@import "tailwindcss"`)
- **배경**: `--color-paper: #faf8f5`
- **강조색**: `--color-accent: #b91c1c` (빨간색)
- **폰트**: Outfit/Pretendard (본문), Bricolage Grotesque (헤더), JetBrains Mono (통제번호)
- **스타일**: 둥글림 없는 sharp edge, 미니멀

### 화면 구성

1. **상단**: 3px 빨간 스트라이프 + 헤더 (`수출통제 품목 조회`)
2. **검색 영역**: 통제번호 입력 + 조회 버튼 + 자동완성 드롭다운 (최대 10개)
3. **결과 영역**: 계층 트리 (기본 펼침, 클릭으로 접기)
4. **빈 상태**: "통제번호를 입력하고 조회하세요" 안내
5. **에러 상태**: 좌측 빨간 보더 + 에러 메시지

### 컴포넌트 목록

| 컴포넌트 | 역할 |
|----------|------|
| `LookupPage.tsx` | 메인 페이지, 상태 관리 |
| `SearchPanel.tsx` | 입력 필드 + 자동완성 드롭다운 |
| `ResultTree.tsx` | 재귀적 트리 렌더링 |

---

## 6. 에러 처리

| 상황 | 처리 방식 |
|------|-----------|
| 존재하지 않는 통제번호 | API 404 → 프론트 에러 메시지 |
| items.json 미존재 | 서버 시작 시 경고 로그, API 503 반환 |
| PDF 파싱 실패 | parse_pdf.py가 stderr에 오류 출력 후 종료 |

---

## 7. 개발 흐름

1. `parse_pdf.py` 실행 → `backend/data/items.json` 생성
2. `docker-compose up` → 백엔드/프론트엔드 동시 기동
3. `http://localhost:5188` (dev) 또는 `http://localhost:8099` (prod) 접속
