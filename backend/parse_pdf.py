# backend/parse_pdf.py
import re
import json
import sys
from pathlib import Path

import fitz  # PyMuPDF

CONTROL_NUMBER_RE = re.compile(r'^\d[A-Z]\d{3}(?:\.[a-z0-9]+)*$')
KOREAN_RE = re.compile(r'[가-힣]')
PAGE_NUM_RE = re.compile(r'^-\s*\d+\s*-$')
# Matches note/caution headers: 주:  주 1:  주의:  주의 2:  주  1: etc.
NOTE_RE = re.compile(r'^주(의)?\s*(\d+[\w.]*\s*)?[:：]')

# Layout constants (based on PDF with page width ~841):
# Control numbers appear at x0 ~89 (far left narrow column)
# Korean descriptions appear at x0 ~134-270 (middle-left area)
# English descriptions appear at x0 ~447+ (right half)
REFERENCE_PAGE_WIDTH = 841.0  # thresholds below are scaled relative to this
CN_DESC_BOUNDARY = 130  # single x0 split between control-number and description columns
CN_X_MAX = CN_DESC_BOUNDARY    # blocks with x0 <= this are control-number candidates
DESC_X_MIN = CN_DESC_BOUNDARY  # blocks with x0 > this are description candidates
DESC_X_MAX = 440               # blocks with x0 >= this are English (ignore)
Y_TOLERANCE = 5      # y-coordinate slack when pairing control numbers with descriptions

DEFAULT_PDF_PATH = "../docs/list.pdf"
DEFAULT_ITEMS_PATH = "data/items.json"


def has_korean(text: str) -> bool:
    return bool(KOREAN_RE.search(text))


def is_control_number(text: str) -> bool:
    return bool(CONTROL_NUMBER_RE.match(text.strip()))


def _extract_page_pairs(page) -> list[tuple[str, str]]:
    """
    Extract (control_number, korean_description) pairs from a page.

    The PDF has three visual columns:
      1. Left narrow column  (x0 <= CN_X_MAX):  control numbers
      2. Middle column       (DESC_X_MIN < x0 < DESC_X_MAX): Korean descriptions
      3. Right column        (x0 >= DESC_X_MAX): English descriptions (ignored)

    For each control number we find the Korean description block whose
    y-coordinate is closest to (and at or below) the control number's y.
    """
    page_width = page.rect.width
    # Scale thresholds proportionally if page width differs from reference 841
    scale = page_width / REFERENCE_PAGE_WIDTH
    cn_x_max = CN_X_MAX * scale
    desc_x_min = DESC_X_MIN * scale
    desc_x_max = DESC_X_MAX * scale

    cn_blocks: list[tuple[float, str]] = []    # (y0, control_number)
    desc_blocks: list[tuple[float, str]] = []  # (y0, korean_text)

    for block in page.get_text("blocks"):
        x0, y0, _, _, text, _, btype = block
        if btype != 0:
            continue
        text = text.strip()
        if not text or PAGE_NUM_RE.match(text):
            continue

        if x0 <= cn_x_max:
            # Scan each line for a control number
            for line in text.split('\n'):
                line = line.strip()
                if is_control_number(line):
                    cn_blocks.append((y0, line))
        elif desc_x_min < x0 < desc_x_max:
            # Collect Korean lines from this description block
            korean_lines = [
                ln.strip()
                for ln in text.split('\n')
                if has_korean(ln)
            ]
            if korean_lines:
                desc_blocks.append((y0, ' '.join(korean_lines)))

    # Sort both lists by y coordinate
    cn_blocks.sort(key=lambda t: t[0])
    desc_blocks.sort(key=lambda t: t[0])

    if not cn_blocks:
        return []

    # For each control number, find the nearest description block that
    # starts at or after the CN's y position (within a generous tolerance).
    # We walk through desc_blocks in order, advancing a pointer.
    pairs: list[tuple[str, str]] = []
    desc_idx = 0
    n_desc = len(desc_blocks)

    for i, (cn_y, cn) in enumerate(cn_blocks):
        # Advance past description blocks that are clearly above this CN
        while desc_idx < n_desc and desc_blocks[desc_idx][0] < cn_y - Y_TOLERANCE:
            desc_idx += 1

        # Collect ALL desc blocks before the next CN starts (handles multi-block descriptions)
        next_cn_y = cn_blocks[i + 1][0] if i + 1 < len(cn_blocks) else float('inf')
        desc_parts = []
        in_note = False
        while desc_idx < n_desc and desc_blocks[desc_idx][0] < next_cn_y - Y_TOLERANCE:
            _, desc_text = desc_blocks[desc_idx]
            if not in_note and NOTE_RE.match(desc_text):
                in_note = True
            if not in_note:
                desc_parts.append(desc_text)
            desc_idx += 1

        pairs.append((cn, ' '.join(desc_parts)))

    return pairs


def extract_from_pdf(pdf_path: str) -> list[dict]:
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
    pdf_path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_PDF_PATH
    output_path = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_ITEMS_PATH

    try:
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
    except FileNotFoundError as e:
        print(f"오류: 파일을 찾을 수 없습니다 — {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"오류: {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
