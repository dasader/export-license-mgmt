# 수출통제 품목 조회 서비스 구현 계획

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `docs/a.pdf`의 수출통제 품목을 파싱해 통제번호로 한국어 설명을 조회하는 FastAPI 백엔드 + React 프론트엔드 서비스를 구축한다.

**Architecture:** `parse_pdf.py`가 PDF를 파싱해 `backend/data/items.json`을 생성(1회 실행). FastAPI가 JSON을 메모리 로드하여 검색 API를 제공. React가 통제번호 검색 UI(자동완성 + 계층 트리)를 담당. Docker Compose로 배포.

**Tech Stack:** Python 3.11 + FastAPI 0.115.6 + PyMuPDF 1.27.2 / React 19 + TypeScript + Tailwind CSS v4 + Vite 8 / Nginx / Docker Compose

---

## File Map

```
20_export-license-mgmt/
├── backend/
│   ├── parse_pdf.py          # PDF → items.json 변환 스크립트 (1회 실행)
│   ├── main.py               # FastAPI 앱
│   ├── requirements.txt
│   ├── Dockerfile
│   ├── data/
│   │   └── .gitkeep
│   └── tests/
│       ├── __init__.py
│       ├── test_parser.py
│       └── test_api.py
├── frontend/
│   ├── src/
│   │   ├── main.tsx
│   │   ├── App.tsx
│   │   ├── index.css
│   │   ├── types.ts
│   │   ├── api/
│   │   │   └── client.ts
│   │   ├── components/
│   │   │   ├── SearchPanel.tsx
│   │   │   └── ResultTree.tsx
│   │   └── pages/
│   │       └── LookupPage.tsx
│   ├── index.html
│   ├── package.json
│   ├── tsconfig.json
│   ├── tsconfig.app.json
│   ├── tsconfig.node.json
│   ├── vite.config.ts
│   └── Dockerfile
├── nginx/
│   └── default.conf
├── docker-compose.yml
└── .env
```

---

### Task 1: 프로젝트 Scaffold

**Files:**
- Create: `backend/requirements.txt`
- Create: `backend/data/.gitkeep`
- Create: `backend/tests/__init__.py`
- Create: `.env`
- Create: `nginx/default.conf`
- Create: `docker-compose.yml`
- Modify: `C:/Users/ilhwa/Downloads/_cursors/PORT_REGISTRY.md`

- [ ] **Step 1: backend/requirements.txt 작성**

```
fastapi==0.115.6
uvicorn[standard]==0.34.0
pymupdf==1.27.2
httpx==0.28.1
pytest==8.3.3
python-dotenv==1.0.1
```

- [ ] **Step 2: 디렉터리 및 빈 파일 생성**

```bash
mkdir -p backend/data backend/tests nginx
touch backend/data/.gitkeep backend/tests/__init__.py
```

- [ ] **Step 3: .env 작성**

```env
BACKEND_PORT=8020
FRONTEND_PORT=8099
FRONTEND_DEV_PORT=5188
```

- [ ] **Step 4: nginx/default.conf 작성**

```nginx
server {
    listen 80;

    location /api/ {
        proxy_pass http://backend:8000/api/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_read_timeout 60s;
    }

    location / {
        root /usr/share/nginx/html;
        index index.html;
        try_files $uri $uri/ /index.html;
    }

    location = /index.html {
        root /usr/share/nginx/html;
        add_header Cache-Control "no-cache, no-store, must-revalidate";
    }
}
```

- [ ] **Step 5: docker-compose.yml 작성**

```yaml
services:
  backend:
    build: ./backend
    ports:
      - "${BACKEND_PORT:-8020}:8000"
    volumes:
      - ./backend/data:/app/data:ro
    restart: unless-stopped

  frontend:
    build: ./frontend
    ports:
      - "${FRONTEND_PORT:-8099}:80"
    volumes:
      - ./nginx/default.conf:/etc/nginx/conf.d/default.conf:ro
    depends_on:
      - backend
    restart: unless-stopped

  frontend-dev:
    image: node:20-alpine
    working_dir: /app
    command: sh -c "npm install && npx vite --host 0.0.0.0 --port 5173"
    environment:
      - VITE_API_TARGET=http://backend:8000
    ports:
      - "${FRONTEND_DEV_PORT:-5188}:5173"
    volumes:
      - ./frontend:/app
      - /app/node_modules
    depends_on:
      - backend
    profiles:
      - dev
```

- [ ] **Step 6: PORT_REGISTRY.md 업데이트**

`C:/Users/ilhwa/Downloads/_cursors/PORT_REGISTRY.md`의 현황 테이블 섹션에 추가:

```markdown
### 20_export-license-mgmt (수출통제 품목 조회)

| 서비스 | 호스트 포트 | 컨테이너 포트 | 기술 |
|--------|-----------|-------------|------|
| backend | **8020** | 8000 | FastAPI |
| frontend (prod) | **8099** | 80 | Nginx (정적 빌드 + API 프록시) |
| frontend (dev) | **5188** | 5173 | Vite dev 서버 |
```

전체 사용 포트 요약 섹션에도 추가:
```
8020        20_export-license-mgmt  backend
8099        20_export-license-mgmt  frontend (Nginx)
5188        20_export-license-mgmt  frontend-dev (Vite dev)
```

- [ ] **Step 7: Commit**

```bash
git add .
git commit -m "chore: scaffold project structure and register ports for export control lookup"
```

---

### Task 2: PDF 파서 작성

**Files:**
- Create: `backend/tests/test_parser.py`
- Create: `backend/parse_pdf.py`

- [ ] **Step 1: 테스트 파일 작성**

```python
# backend/tests/test_parser.py
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from parse_pdf import has_korean, is_control_number, build_tree


def test_has_korean_with_korean():
    assert has_korean("복합재료 구조물") is True

def test_has_korean_with_english():
    assert has_korean("CATEGORY 1 - SPECIAL MATERIALS") is False

def test_has_korean_with_mixed():
    assert has_korean("사용않음(Not used since 2015)") is True

def test_is_control_number_base():
    assert is_control_number("1A001") is True

def test_is_control_number_with_dot():
    assert is_control_number("1A002.a") is True

def test_is_control_number_deep():
    assert is_control_number("1A002.a.1") is True

def test_is_control_number_very_deep():
    assert is_control_number("1A004.a.4.a") is True

def test_is_control_number_category_header():
    assert is_control_number("1A") is False

def test_is_control_number_regime_code():
    assert is_control_number("(IL1.A.1)") is False

def test_is_control_number_bracket():
    assert is_control_number("[중첩구조]") is False

def test_is_control_number_page_num():
    assert is_control_number("- 4 -") is False

def test_build_tree_single_level():
    flat = [
        {"control_number": "1A001", "description": "설명1"},
        {"control_number": "1A002", "description": "설명2"},
    ]
    tree = build_tree(flat)
    assert len(tree) == 2
    assert tree[0]["control_number"] == "1A001"
    assert tree[0]["children"] == []

def test_build_tree_with_children():
    flat = [
        {"control_number": "1A002", "description": "부모설명"},
        {"control_number": "1A002.a", "description": "자식설명a"},
        {"control_number": "1A002.b", "description": "자식설명b"},
    ]
    tree = build_tree(flat)
    assert len(tree) == 1
    assert tree[0]["control_number"] == "1A002"
    assert len(tree[0]["children"]) == 2
    assert tree[0]["children"][0]["control_number"] == "1A002.a"

def test_build_tree_deep_nesting():
    flat = [
        {"control_number": "1A002", "description": "루트"},
        {"control_number": "1A002.a", "description": "레벨1"},
        {"control_number": "1A002.a.1", "description": "레벨2"},
    ]
    tree = build_tree(flat)
    assert len(tree) == 1
    level1 = tree[0]["children"][0]
    assert level1["control_number"] == "1A002.a"
    level2 = level1["children"][0]
    assert level2["control_number"] == "1A002.a.1"
    assert level2["children"] == []
```

- [ ] **Step 2: 테스트 실행 (실패 확인)**

```bash
cd backend && python -m pytest tests/test_parser.py -v
```
Expected: `ImportError: cannot import name 'has_korean' from 'parse_pdf'` (파일 미존재)

- [ ] **Step 3: parse_pdf.py 구현**

```python
# backend/parse_pdf.py
import re
import json
import sys
from pathlib import Path

import fitz  # PyMuPDF

CONTROL_NUMBER_RE = re.compile(r'^(\d[A-Z]\d{3})(([.][a-z0-9]+)+)?$')
KOREAN_RE = re.compile(r'[가-힣]')
PAGE_NUM_RE = re.compile(r'^-\s*\d+\s*-$')
COL_RATIO = 0.32  # 페이지 너비의 32% 미만 = 왼쪽 열 (통제번호)


def has_korean(text: str) -> bool:
    return bool(KOREAN_RE.search(text))


def is_control_number(text: str) -> bool:
    return bool(CONTROL_NUMBER_RE.match(text.strip()))


def _extract_page_pairs(page) -> list[tuple[str, str]]:
    """페이지에서 (통제번호, 한국어설명) 쌍 목록을 추출한다."""
    page_width = page.rect.width
    col_boundary = page_width * COL_RATIO

    left: list[tuple[float, str]] = []
    right: list[tuple[float, str]] = []

    for block in page.get_text("blocks"):
        x0, y0, _x1, _y1, text, _idx, btype = block
        if btype != 0:
            continue
        text = text.strip()
        if not text or PAGE_NUM_RE.match(text):
            continue
        if x0 < col_boundary:
            left.append((y0, text))
        else:
            right.append((y0, text))

    cn_list: list[tuple[float, str]] = []
    for y, text in sorted(left):
        for line in text.split('\n'):
            line = line.strip()
            if is_control_number(line):
                cn_list.append((y, line))

    desc_list: list[tuple[float, str]] = []
    for y, text in sorted(right):
        korean_lines = [
            ln.strip()
            for ln in text.split('\n')
            if has_korean(ln)
        ]
        if korean_lines:
            desc_list.append((y, ' '.join(korean_lines)))

    if len(cn_list) != len(desc_list):
        print(
            f"  경고 페이지 {page.number + 1}: "
            f"통제번호 {len(cn_list)}개, 설명 {len(desc_list)}개 (불일치)",
            file=sys.stderr,
        )

    pairs = []
    for i, (_y, cn) in enumerate(cn_list):
        desc = desc_list[i][1] if i < len(desc_list) else ""
        pairs.append((cn, desc))
    return pairs


def extract_from_pdf(pdf_path: str) -> list[dict]:
    """PDF 전체를 파싱해 플랫 아이템 목록을 반환한다."""
    doc = fitz.open(pdf_path)
    flat: list[dict] = []
    seen: set[str] = set()

    for page in doc:
        for cn, desc in _extract_page_pairs(page):
            if cn not in seen:
                flat.append({"control_number": cn, "description": desc})
                seen.add(cn)

    doc.close()
    return flat


def build_tree(flat_items: list[dict]) -> list[dict]:
    """플랫 목록을 계층 트리로 변환한다."""
    nodes: dict[str, dict] = {}
    for item in flat_items:
        nodes[item["control_number"]] = {
            "control_number": item["control_number"],
            "description": item["description"],
            "children": [],
        }

    roots: list[dict] = []
    for item in flat_items:
        cn = item["control_number"]
        parent_cn = cn.rsplit('.', 1)[0] if '.' in cn else None
        if parent_cn and parent_cn in nodes:
            nodes[parent_cn]["children"].append(nodes[cn])
        else:
            roots.append(nodes[cn])

    return roots


def main() -> None:
    pdf_path = sys.argv[1] if len(sys.argv) > 1 else "../docs/a.pdf"
    output_path = sys.argv[2] if len(sys.argv) > 2 else "data/items.json"

    print(f"PDF 파싱 중: {pdf_path}", file=sys.stderr)
    flat = extract_from_pdf(pdf_path)
    print(f"추출된 항목: {len(flat)}개", file=sys.stderr)

    tree = build_tree(flat)
    print(f"트리 루트 항목: {len(tree)}개", file=sys.stderr)

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(tree, f, ensure_ascii=False, indent=2)

    print(f"저장 완료: {output_path}", file=sys.stderr)


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: 테스트 실행 (통과 확인)**

```bash
cd backend && python -m pytest tests/test_parser.py -v
```
Expected: 모든 테스트 PASS

- [ ] **Step 5: 실제 PDF로 파서 실행**

```bash
cd backend && python3 -c "
import sys
sys.path.insert(0, 'C:/Users/ilhwa/AppData/Roaming/Python/Python314/site-packages')
" && python parse_pdf.py ../docs/a.pdf data/items.json
```

**참고:** PyMuPDF가 Python 3.14 site-packages에 설치되어 있음. 시스템 Python 3.13에서 실행 시 ImportError가 발생하면 pip install pymupdf 또는 Python 3.14로 실행:
```bash
# Python 3.14로 직접 실행하는 경우
py -3.14 parse_pdf.py ../docs/a.pdf data/items.json
```

파싱 결과 확인:
```bash
python3 -c "
import json
d = json.load(open('backend/data/items.json', encoding='utf-8'))
print(f'루트 항목: {len(d)}개')
print(json.dumps(d[0], ensure_ascii=False, indent=2))
"
```

- [ ] **Step 6: Commit**

```bash
git add backend/parse_pdf.py backend/tests/test_parser.py backend/data/items.json
git commit -m "feat: add PDF parser with coordinate-based column extraction"
```

---

### Task 3: FastAPI 백엔드

**Files:**
- Create: `backend/tests/test_api.py`
- Create: `backend/main.py`
- Create: `backend/Dockerfile`

- [ ] **Step 1: 테스트 파일 작성**

```python
# backend/tests/test_api.py
import sys, os, json, importlib
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

SAMPLE_TREE = [
    {
        "control_number": "1A001",
        "description": "불소화합물로 만들어진 부품",
        "children": [
            {"control_number": "1A001.a", "description": "씰, 가스킷 등", "children": []}
        ]
    },
    {
        "control_number": "1A002",
        "description": "복합재료 구조물",
        "children": []
    }
]


@pytest.fixture
def client_with_data(tmp_path):
    p = tmp_path / "items.json"
    p.write_text(json.dumps(SAMPLE_TREE), encoding="utf-8")
    os.environ["DATA_PATH"] = str(p)
    import main as m
    importlib.reload(m)
    yield TestClient(m.app)
    os.environ.pop("DATA_PATH", None)


@pytest.fixture
def client_no_data():
    os.environ["DATA_PATH"] = "/nonexistent/items.json"
    import main as m
    importlib.reload(m)
    yield TestClient(m.app)
    os.environ.pop("DATA_PATH", None)


def test_health(client_with_data):
    res = client_with_data.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_list_items_returns_all_numbers(client_with_data):
    res = client_with_data.get("/api/items")
    assert res.status_code == 200
    numbers = res.json()
    assert "1A001" in numbers
    assert "1A001.a" in numbers
    assert "1A002" in numbers


def test_get_item_root_includes_children(client_with_data):
    res = client_with_data.get("/api/items/1A001")
    assert res.status_code == 200
    data = res.json()
    assert data["control_number"] == "1A001"
    assert data["description"] == "불소화합물로 만들어진 부품"
    assert len(data["children"]) == 1
    assert data["children"][0]["control_number"] == "1A001.a"


def test_get_item_child(client_with_data):
    res = client_with_data.get("/api/items/1A001.a")
    assert res.status_code == 200
    assert res.json()["control_number"] == "1A001.a"


def test_get_item_not_found_returns_404(client_with_data):
    res = client_with_data.get("/api/items/9Z999")
    assert res.status_code == 404
    assert "9Z999" in res.json()["detail"]


def test_get_item_no_data_returns_503(client_no_data):
    res = client_no_data.get("/api/items/1A001")
    assert res.status_code == 503
```

- [ ] **Step 2: 테스트 실행 (실패 확인)**

```bash
cd backend && python -m pytest tests/test_api.py -v
```
Expected: `ModuleNotFoundError: No module named 'main'`

- [ ] **Step 3: main.py 구현**

```python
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
```

- [ ] **Step 4: 테스트 실행 (통과 확인)**

```bash
cd backend && python -m pytest tests/test_api.py -v
```
Expected: 모든 테스트 PASS

- [ ] **Step 5: backend/Dockerfile 작성**

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

- [ ] **Step 6: Commit**

```bash
git add backend/main.py backend/tests/test_api.py backend/Dockerfile
git commit -m "feat: add FastAPI backend with control number lookup API"
```

---

### Task 4: 프론트엔드 프로젝트 셋업

**Files:**
- Create: `frontend/package.json`
- Create: `frontend/index.html`
- Create: `frontend/vite.config.ts`
- Create: `frontend/tsconfig.json`
- Create: `frontend/tsconfig.app.json`
- Create: `frontend/tsconfig.node.json`
- Create: `frontend/src/main.tsx`
- Create: `frontend/Dockerfile`

- [ ] **Step 1: package.json 작성**

```json
{
  "name": "export-control-lookup",
  "private": true,
  "version": "1.0.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "tsc -b && vite build",
    "preview": "vite preview"
  },
  "dependencies": {
    "react": "^19.2.4",
    "react-dom": "^19.2.4"
  },
  "devDependencies": {
    "@tailwindcss/vite": "^4.2.2",
    "@types/node": "^24.12.0",
    "@types/react": "^19.2.14",
    "@types/react-dom": "^19.2.3",
    "@vitejs/plugin-react": "^6.0.1",
    "tailwindcss": "^4.2.2",
    "typescript": "~5.9.3",
    "vite": "^8.0.1"
  }
}
```

- [ ] **Step 2: index.html 작성**

```html
<!doctype html>
<html lang="ko">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>수출통제 품목 조회</title>
    <link rel="stylesheet" as="style" crossorigin href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css" />
    <link rel="preconnect" href="https://fonts.googleapis.com" />
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
    <link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,200..800&family=JetBrains+Mono:wght@400;500;600;700&family=Outfit:wght@300;400;500;600;700;800;900&display=swap" rel="stylesheet" />
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.tsx"></script>
  </body>
</html>
```

- [ ] **Step 3: vite.config.ts 작성**

```typescript
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    host: '0.0.0.0',
    port: 5173,
    proxy: {
      '/api': {
        target: process.env.VITE_API_TARGET || 'http://localhost:8020',
        changeOrigin: true,
      },
    },
  },
})
```

- [ ] **Step 4: tsconfig 파일 3개 작성**

`frontend/tsconfig.json`:
```json
{
  "files": [],
  "references": [
    { "path": "./tsconfig.app.json" },
    { "path": "./tsconfig.node.json" }
  ]
}
```

`frontend/tsconfig.app.json`:
```json
{
  "compilerOptions": {
    "tsBuildInfoFile": "./node_modules/.tmp/tsconfig.app.tsbuildinfo",
    "target": "ES2023",
    "useDefineForClassFields": true,
    "lib": ["ES2023", "DOM", "DOM.Iterable"],
    "module": "ESNext",
    "skipLibCheck": true,
    "moduleResolution": "bundler",
    "allowImportingTsExtensions": true,
    "verbatimModuleSyntax": true,
    "moduleDetection": "force",
    "noEmit": true,
    "jsx": "react-jsx",
    "strict": true,
    "noUnusedLocals": true,
    "noUnusedParameters": true,
    "erasableSyntaxOnly": true,
    "noFallthroughCasesInSwitch": true,
    "noUncheckedSideEffectImports": true
  },
  "include": ["src"]
}
```

`frontend/tsconfig.node.json`:
```json
{
  "compilerOptions": {
    "tsBuildInfoFile": "./node_modules/.tmp/tsconfig.node.tsbuildinfo",
    "target": "ES2023",
    "lib": ["ES2023"],
    "module": "ESNext",
    "skipLibCheck": true,
    "moduleResolution": "bundler",
    "allowImportingTsExtensions": true,
    "verbatimModuleSyntax": true,
    "moduleDetection": "force",
    "noEmit": true,
    "strict": true,
    "noUnusedLocals": true,
    "noUnusedParameters": true,
    "erasableSyntaxOnly": true,
    "noUncheckedSideEffectImports": true
  },
  "include": ["vite.config.ts"]
}
```

- [ ] **Step 5: src/main.tsx 작성**

```tsx
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.tsx'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
```

- [ ] **Step 6: frontend/Dockerfile 작성**

```dockerfile
FROM node:20-alpine AS build
WORKDIR /app
COPY package.json package-lock.json* ./
RUN npm install
COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
```

- [ ] **Step 7: npm install 실행**

```bash
cd frontend && npm install
```
Expected: node_modules 설치 완료, 에러 없음

- [ ] **Step 8: Commit**

```bash
git add frontend/
git commit -m "chore: scaffold React+Vite+Tailwind frontend project"
```

---

### Task 5: 타입 정의 및 API 클라이언트

**Files:**
- Create: `frontend/src/types.ts`
- Create: `frontend/src/api/client.ts`

- [ ] **Step 1: types.ts 작성**

```typescript
// frontend/src/types.ts
export interface ControlItem {
  control_number: string;
  description: string;
  children: ControlItem[];
}
```

- [ ] **Step 2: src/api/client.ts 작성**

```typescript
// frontend/src/api/client.ts
import type { ControlItem } from '../types';

export async function fetchItem(controlNumber: string): Promise<ControlItem> {
  const res = await fetch(`/api/items/${encodeURIComponent(controlNumber)}`);
  if (res.status === 404) {
    throw new Error(`통제번호 '${controlNumber}'를 찾을 수 없습니다.`);
  }
  if (res.status === 503) {
    throw new Error('서버 데이터가 준비되지 않았습니다. 잠시 후 다시 시도하세요.');
  }
  if (!res.ok) {
    throw new Error('서버 오류가 발생했습니다.');
  }
  return res.json() as Promise<ControlItem>;
}

export async function fetchAllNumbers(): Promise<string[]> {
  const res = await fetch('/api/items');
  if (!res.ok) return [];
  return res.json() as Promise<string[]>;
}
```

- [ ] **Step 3: TypeScript 타입 체크**

```bash
cd frontend && npx tsc --noEmit
```
Expected: 에러 없음

- [ ] **Step 4: Commit**

```bash
git add frontend/src/types.ts frontend/src/api/client.ts
git commit -m "feat: add TypeScript types and API client"
```

---

### Task 6: ResultTree 컴포넌트

**Files:**
- Create: `frontend/src/components/ResultTree.tsx`

- [ ] **Step 1: ResultTree.tsx 작성**

```tsx
// frontend/src/components/ResultTree.tsx
import { useState } from 'react';
import type { ControlItem } from '../types';

function TreeNode({ item, depth = 0 }: { item: ControlItem; depth?: number }) {
  const [open, setOpen] = useState(true);
  const hasChildren = item.children.length > 0;

  return (
    <div className={depth > 0 ? 'ml-5 border-l border-[var(--color-border)] pl-4' : ''}>
      <div className="py-3">
        <div className="flex items-start gap-2">
          {hasChildren ? (
            <button
              onClick={() => setOpen((o) => !o)}
              className="mt-0.5 w-4 h-4 flex-shrink-0 flex items-center justify-center text-[var(--color-faint)] hover:text-[var(--color-ink)] transition-colors"
              aria-label={open ? '접기' : '펼치기'}
            >
              <svg
                className={`w-3 h-3 transition-transform ${open ? 'rotate-90' : ''}`}
                viewBox="0 0 12 12"
                fill="none"
                stroke="currentColor"
                strokeWidth="1.5"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <path d="M4 2l4 4-4 4" />
              </svg>
            </button>
          ) : (
            <span className="w-4 flex-shrink-0" />
          )}
          <div className="flex-1 min-w-0">
            <span className="font-mono font-bold text-sm text-[var(--color-ink)] tracking-tight">
              {item.control_number}
            </span>
            {item.description && (
              <p className="mt-1 text-sm text-[var(--color-ink-light)] leading-relaxed">
                {item.description}
              </p>
            )}
          </div>
        </div>
      </div>
      {hasChildren && open && (
        <div>
          {item.children.map((child) => (
            <TreeNode key={child.control_number} item={child} depth={depth + 1} />
          ))}
        </div>
      )}
    </div>
  );
}

export default function ResultTree({ item }: { item: ControlItem }) {
  return (
    <div className="bg-[var(--color-surface)] border border-[var(--color-border)] px-5 py-2 animate-fade-up">
      <TreeNode item={item} depth={0} />
    </div>
  );
}
```

- [ ] **Step 2: TypeScript 타입 체크**

```bash
cd frontend && npx tsc --noEmit
```
Expected: 에러 없음

- [ ] **Step 3: Commit**

```bash
git add frontend/src/components/ResultTree.tsx
git commit -m "feat: add ResultTree component with collapsible hierarchy"
```

---

### Task 7: SearchPanel 컴포넌트

**Files:**
- Create: `frontend/src/components/SearchPanel.tsx`

- [ ] **Step 1: SearchPanel.tsx 작성**

```tsx
// frontend/src/components/SearchPanel.tsx
import { useState, useEffect, useRef, type KeyboardEvent } from 'react';

interface SearchPanelProps {
  allNumbers: string[];
  loading: boolean;
  onSearch: (controlNumber: string) => void;
}

export default function SearchPanel({ allNumbers, loading, onSearch }: SearchPanelProps) {
  const [input, setInput] = useState('');
  const [showDropdown, setShowDropdown] = useState(false);
  const [highlighted, setHighlighted] = useState(-1);
  const containerRef = useRef<HTMLDivElement>(null);

  const candidates = input.trim()
    ? allNumbers
        .filter((n) => n.toLowerCase().startsWith(input.trim().toLowerCase()))
        .slice(0, 10)
    : [];

  useEffect(() => {
    setHighlighted(-1);
    setShowDropdown(candidates.length > 0);
  }, [candidates.length]);

  useEffect(() => {
    function handleClickOutside(e: MouseEvent) {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setShowDropdown(false);
      }
    }
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const submit = (value: string) => {
    const trimmed = value.trim();
    if (!trimmed) return;
    setInput(trimmed);
    setShowDropdown(false);
    onSearch(trimmed);
  };

  const handleKeyDown = (e: KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter') {
      e.preventDefault();
      submit(highlighted >= 0 && candidates[highlighted] ? candidates[highlighted] : input);
    } else if (e.key === 'ArrowDown') {
      e.preventDefault();
      setHighlighted((h) => Math.min(h + 1, candidates.length - 1));
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      setHighlighted((h) => Math.max(h - 1, -1));
    } else if (e.key === 'Escape') {
      setShowDropdown(false);
    }
  };

  return (
    <div className="border-b border-[var(--color-border)] pb-8">
      <label className="block text-[11px] font-semibold tracking-wider text-[var(--color-faint)] uppercase mb-2">
        통제번호
      </label>
      <div className="flex gap-3 items-start" ref={containerRef}>
        <div className="relative flex-1">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            onFocus={() => candidates.length > 0 && setShowDropdown(true)}
            placeholder="예) 1A002, 1A002.a"
            className="w-full h-[44px] px-3 border border-[var(--color-border)] bg-[var(--color-surface)] text-sm font-mono font-semibold text-[var(--color-ink)] placeholder:text-[var(--color-faint)]/50 focus:border-[var(--color-ink)] outline-none transition-colors"
          />
          {showDropdown && candidates.length > 0 && (
            <div className="absolute top-full left-0 right-0 z-10 bg-[var(--color-surface)] border border-[var(--color-border)] border-t-0 shadow-sm max-h-60 overflow-y-auto">
              {candidates.map((cn, i) => (
                <button
                  key={cn}
                  type="button"
                  onMouseDown={(e) => { e.preventDefault(); submit(cn); }}
                  className={`w-full text-left px-3 py-2 text-sm font-mono font-semibold transition-colors ${
                    i === highlighted
                      ? 'bg-[var(--color-paper)] text-[var(--color-ink)]'
                      : 'text-[var(--color-ink-light)] hover:bg-[var(--color-paper)]'
                  }`}
                >
                  {cn}
                </button>
              ))}
            </div>
          )}
        </div>
        <button
          type="button"
          onClick={() => submit(input)}
          disabled={loading || !input.trim()}
          className="h-[44px] px-7 text-sm font-bold text-white bg-[var(--color-ink)] hover:bg-[var(--color-ink-light)] disabled:opacity-30 disabled:cursor-not-allowed transition-colors active:scale-[0.98]"
        >
          {loading ? (
            <span className="flex items-center gap-2">
              <svg className="animate-spin w-4 h-4" viewBox="0 0 24 24" fill="none">
                <circle cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="3" className="opacity-25" />
                <path d="M4 12a8 8 0 018-8" stroke="currentColor" strokeWidth="3" strokeLinecap="round" className="opacity-75" />
              </svg>
              조회 중
            </span>
          ) : (
            '조회'
          )}
        </button>
      </div>
      <p className="mt-1.5 text-xs text-[var(--color-faint)]">
        Enter 또는 조회 버튼 · 방향키로 자동완성 선택
      </p>
    </div>
  );
}
```

- [ ] **Step 2: TypeScript 타입 체크**

```bash
cd frontend && npx tsc --noEmit
```
Expected: 에러 없음

- [ ] **Step 3: Commit**

```bash
git add frontend/src/components/SearchPanel.tsx
git commit -m "feat: add SearchPanel component with keyboard-navigable autocomplete"
```

---

### Task 8: LookupPage + App + index.css

**Files:**
- Create: `frontend/src/pages/LookupPage.tsx`
- Create: `frontend/src/App.tsx`
- Create: `frontend/src/index.css`

- [ ] **Step 1: index.css 작성 (12번 프로젝트와 동일한 디자인 시스템)**

```css
@import "tailwindcss";

@theme {
  --font-sans: "Outfit", "Pretendard Variable", "Pretendard", -apple-system,
    BlinkMacSystemFont, system-ui, "Malgun Gothic", "맑은 고딕", sans-serif;
  --font-display: "Bricolage Grotesque", "Pretendard Variable", "Pretendard",
    -apple-system, BlinkMacSystemFont, system-ui, "Malgun Gothic", "맑은 고딕",
    sans-serif;
  --font-mono: "JetBrains Mono", "Pretendard Variable", ui-monospace,
    SFMono-Regular, "Cascadia Code", Consolas, monospace;

  --color-paper: #faf8f5;
  --color-ink: #1c1917;
  --color-ink-light: #44403c;
  --color-muted: #78716c;
  --color-faint: #a8a29e;
  --color-border: #e7e5e4;
  --color-border-light: #f5f5f4;
  --color-accent: #b91c1c;
  --color-surface: #ffffff;
}

body {
  font-family: var(--font-sans);
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
  background-color: var(--color-paper);
  color: var(--color-ink);
}

body::before {
  content: "";
  position: fixed;
  inset: 0;
  opacity: 0.018;
  pointer-events: none;
  z-index: 9999;
  background-image: url("data:image/svg+xml,%3Csvg viewBox='0 0 256 256' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='noise'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23noise)'/%3E%3C/svg%3E");
}

@keyframes fadeUp {
  from { opacity: 0; transform: translateY(12px); }
  to { opacity: 1; transform: translateY(0); }
}

.animate-fade-up {
  animation: fadeUp 0.4s ease-out both;
}
```

- [ ] **Step 2: LookupPage.tsx 작성**

```tsx
// frontend/src/pages/LookupPage.tsx
import { useState, useEffect, useCallback } from 'react';
import type { ControlItem } from '../types';
import { fetchItem, fetchAllNumbers } from '../api/client';
import SearchPanel from '../components/SearchPanel';
import ResultTree from '../components/ResultTree';

export default function LookupPage() {
  const [allNumbers, setAllNumbers] = useState<string[]>([]);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<ControlItem | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchAllNumbers().then(setAllNumbers);
  }, []);

  const handleSearch = useCallback(async (controlNumber: string) => {
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const data = await fetchItem(controlNumber);
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : '조회에 실패했습니다.');
    } finally {
      setLoading(false);
    }
  }, []);

  return (
    <div className="min-h-screen bg-[var(--color-paper)]">
      <div className="h-[3px] bg-[var(--color-accent)]" />

      <header className="border-b border-[var(--color-border)]">
        <div className="max-w-4xl mx-auto px-6 py-5 flex items-baseline justify-between">
          <div>
            <h1 className="text-2xl font-extrabold tracking-tight font-display text-[var(--color-ink)]">
              수출통제 품목 조회
            </h1>
            <p className="text-xs text-[var(--color-faint)] font-medium mt-0.5 tracking-wide uppercase">
              Export Control Item Lookup
            </p>
          </div>
          <p className="text-xs text-[var(--color-faint)] font-mono hidden sm:block">
            이중용도품목표
          </p>
        </div>
      </header>

      <main className="max-w-4xl mx-auto px-6 py-8 space-y-6">
        <SearchPanel
          allNumbers={allNumbers}
          loading={loading}
          onSearch={handleSearch}
        />

        {loading && (
          <div className="flex items-center justify-center py-16">
            <div className="flex items-center gap-3">
              <div className="w-5 h-5 border-2 border-[var(--color-border)] border-t-[var(--color-ink)] rounded-full animate-spin" />
              <p className="text-sm text-[var(--color-muted)]">조회 중입니다</p>
            </div>
          </div>
        )}

        {error && !loading && (
          <div className="border-l-[3px] border-[var(--color-accent)] bg-red-50/50 px-5 py-4">
            <p className="text-sm font-semibold text-[var(--color-accent)]">조회 실패</p>
            <p className="text-sm text-[var(--color-muted)] mt-0.5">{error}</p>
          </div>
        )}

        {result && !loading && (
          <ResultTree item={result} />
        )}

        {!result && !loading && !error && (
          <div className="flex flex-col items-center justify-center py-24 text-center">
            <p className="text-lg font-bold text-[var(--color-faint)] font-display">
              통제번호를 입력하고 조회하세요
            </p>
            <p className="text-sm text-[var(--color-faint)]/60 mt-2">
              예: 1A002 (복합재료), 1A004 (보호장비), 2B001 (공작기계)
            </p>
          </div>
        )}
      </main>

      <footer className="border-t border-[var(--color-border)] mt-4">
        <div className="max-w-4xl mx-auto px-6 py-4">
          <span className="text-xs text-[var(--color-faint)] font-medium">
            수출통제 품목 조회 서비스
          </span>
        </div>
      </footer>
    </div>
  );
}
```

- [ ] **Step 3: App.tsx 작성**

```tsx
// frontend/src/App.tsx
import LookupPage from './pages/LookupPage';

export default function App() {
  return <LookupPage />;
}
```

- [ ] **Step 4: TypeScript 타입 체크**

```bash
cd frontend && npx tsc --noEmit
```
Expected: 에러 없음

- [ ] **Step 5: 개발 서버 실행 및 UI 확인**

백엔드 먼저 실행:
```bash
cd backend && uvicorn main:app --port 8020 --reload
```

별도 터미널에서:
```bash
cd frontend && npm run dev
```

브라우저에서 `http://localhost:5173` 접속하여 확인:
- 상단 3px 빨간 스트라이프 표시됨
- 헤더 "수출통제 품목 조회" 표시됨
- 통제번호 입력창에 `1A` 입력 → 자동완성 드롭다운 표시됨
- `1A002` 조회 → 계층 트리 결과 표시됨 (하위 항목 펼침/접기 동작)
- 존재하지 않는 번호 조회 → 에러 메시지 표시됨

- [ ] **Step 6: Commit**

```bash
git add frontend/src/
git commit -m "feat: add LookupPage with design system CSS, SearchPanel, and ResultTree wired together"
```

---

### Task 9: Docker 빌드 및 최종 검증

- [ ] **Step 1: Docker Compose 빌드**

```bash
docker compose build
```
Expected: backend, frontend 이미지 빌드 성공

- [ ] **Step 2: 실행**

```bash
docker compose up -d
```
Expected: 컨테이너 2개 실행 중

- [ ] **Step 3: 프로덕션 UI 확인**

`http://localhost:8099` 접속하여 확인:
- `1A002` 조회 → 계층 트리 표시
- `1A004.a` 조회 → 해당 하위 항목 표시
- `9Z999` 조회 → "찾을 수 없습니다" 에러 표시

- [ ] **Step 4: Commit**

```bash
git add .
git commit -m "feat: complete export control lookup service with full Docker support"
```

---

## 자기 검토

**스펙 커버리지:**
- ✅ PDF 파싱 스크립트 (`parse_pdf.py`) → Task 2
- ✅ 계층적 매칭 (상위 번호 → 하위 항목 포함 반환) → Task 3 `get_item`
- ✅ 한국어만 표시 → Task 2 `has_korean` 필터
- ✅ FastAPI 백엔드 + `/api/items`, `/api/items/{cn}`, `/health` → Task 3
- ✅ React + Vite 프론트엔드 → Task 4–8
- ✅ 자동완성 드롭다운 (최대 10개, 키보드 내비게이션) → Task 7
- ✅ 12번 프로젝트 디자인 통일성 → Task 8 (동일 CSS 변수, 폰트, 구조)
- ✅ Docker Compose (backend + frontend + frontend-dev profile) → Task 1, 9
- ✅ PORT_REGISTRY 업데이트 (8020, 8099, 5188) → Task 1 Step 6

**타입 일관성:**
- `ControlItem` (`control_number`, `description`, `children`) → `types.ts` → `client.ts` → `ResultTree.tsx` → `LookupPage.tsx` 전체 일관
- `build_tree` 반환값 구조 → `main.py` API 응답 → `fetchItem` 반환 타입 일치
- `onSearch: (controlNumber: string) => void` → `SearchPanel` ↔ `LookupPage` 인터페이스 일치
