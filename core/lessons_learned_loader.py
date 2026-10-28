"""Bộ nạp kho kinh nghiệm theo công nghệ (skills/lessons_learned).

Kho được tách thành `common.md` (mọi môn) và `tech/<tên>.md` (mỗi công nghệ một tệp, có dòng
`match:` ở frontmatter). Bộ nạp trả phần chung cộng đúng các mục khớp `tech_stack` của môn đang chạy,
nên pipeline không phải nạp nguyên 20KB trộn quy tắc nhiều công nghệ. Không có tên công nghệ nào nằm
trong mã: thêm công nghệ mới = thêm một tệp trong `tech/`.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

_DEFAULT_DIR = Path(__file__).resolve().parent.parent / "skills" / "lessons_learned"

HEADER = "--- BÀI HỌC KINH NGHIỆM PHÒNG CHỐNG LỖI TỪ CÁC BÀI TRƯỚC (Lessons Learned) ---"
INTRO = "Đọc kỹ các quy tắc dưới đây để không lặp lại sai lầm tương tự:"

_TOKEN = re.compile(r"[a-z0-9+#.]+")


def _split_frontmatter(text: str) -> Tuple[Dict[str, str], str]:
    if not text.startswith("---"):
        return {}, text.strip()
    parts = text.split("---", 2)
    if len(parts) < 3:
        return {}, text.strip()
    meta: Dict[str, str] = {}
    for line in parts[1].splitlines():
        key, sep, value = line.partition(":")
        if sep:
            meta[key.strip().lower()] = value.strip()
    return meta, parts[2].strip()


def tech_tokens(tech_stack: str) -> set:
    """Các từ nguyên vẹn của tech_stack (chữ thường); thêm biến thể bỏ dấu chấm, cộng, thăng (`node.js` -> `nodejs`)."""
    tokens = set()
    for tok in _TOKEN.findall((tech_stack or "").lower()):
        tok = tok.strip(".")
        if not tok:
            continue
        tokens.add(tok)
        tokens.add(re.sub(r"[.+#]", "", tok))
    tokens.discard("")
    return tokens


def _tech_sections(skills_dir: Path) -> List[Tuple[str, str, set, str]]:
    sections = []
    folder = skills_dir / "tech"
    if not folder.is_dir():
        return sections
    for path in sorted(folder.glob("*.md")):
        try:
            meta, body = _split_frontmatter(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError) as err:
            print(f"[Lessons Learned Warning] Không đọc được {path.name}: {err}")
            continue
        match = {m.strip().lower() for m in meta.get("match", "").split(",") if m.strip()}
        sections.append((path.stem, meta.get("title", path.stem), match, body))
    return sections


def matched_sections(tech_stack: str, skills_dir: Optional[Path] = None) -> List[str]:
    """Tên các mục công nghệ (tên tệp không đuôi) khớp tech_stack."""
    tokens = tech_tokens(tech_stack)
    base = Path(skills_dir) if skills_dir else _DEFAULT_DIR
    return [name for name, _, match, _ in _tech_sections(base) if match & tokens]


def load_lessons_learned(tech_stack: str, skills_dir: Optional[Path] = None) -> str:
    """Phần chung + các mục khớp tech_stack, sẵn sàng nối vào prompt; rỗng nếu kho không đọc được."""
    base = Path(skills_dir) if skills_dir else _DEFAULT_DIR
    try:
        _, common = _split_frontmatter((base / "common.md").read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError) as err:
        print(f"[Lessons Learned Warning] Không đọc được common.md: {err}")
        return ""
    tokens = tech_tokens(tech_stack)
    blocks = [common]
    for _, title, match, body in _tech_sections(base):
        if match & tokens and body:
            blocks.append(f"## Quy tắc riêng: {title}\n\n{body}")
    return f"\n{HEADER}\n{INTRO}\n\n" + "\n\n".join(blocks) + "\n"
