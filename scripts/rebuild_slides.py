"""Dựng lại tất định bộ slide của một session từ `Slide bài giảng/slides_data.json` (không gọi model).

    python scripts/rebuild_slides.py "<thư mục session>"

Sửa đúng chỗ trong slides_data.json (nguồn duy nhất), rồi chạy lệnh này: ghi lại tệp .pptx, outline_bai_giang.md và
slides.html ở cả "Bài giảng trên lớp" và "Slide bài giảng", sau đó chạy cổng slide_pptx và slide_html.
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))


def rebuild(session_dir: Path, tech_stack: str = "") -> list[str]:
    import importlib

    deck_mod = importlib.import_module("agents.creators.slide_deck_creator")
    deck_mod = sys.modules["agents.creators.slide_deck_creator"]  # gói agents.creators che tên mô-đun bằng một đối tượng
    from core.course_layout import folder_name
    from core.harness.gates import GATES
    from core.harness.options import VerifyOptions
    from core.renderers.lecture.frame_deck_compiler import compile_outline_to_frame_html
    from core.renderers.pptx.deck_engine import build_deck

    deck_dir = session_dir / folder_name("slide_pptx")
    data = json.loads((deck_dir / deck_mod.SLIDES_DATA_FILE).read_text(encoding="utf-8"))
    slides, title = data["slides"], data.get("session_title", "")
    pptx = next(iter(sorted(deck_dir.glob("*.pptx"))), deck_dir / "Slide_Bai_Giang.pptx")
    build_deck(slides_data=slides, output_pptx_path=pptx)
    outline = deck_dir / "outline_bai_giang.md"
    deck_mod.SlideDeckCreatorAgent()._write_outline_markdown(slides, outline, title)
    lecture_dir = session_dir / folder_name("slide_html")
    lecture_dir.mkdir(exist_ok=True)
    compile_outline_to_frame_html(outline, lecture_dir / "slides.html", module_name=tech_stack)
    shutil.copy(lecture_dir / "slides.html", deck_dir / "slides.html")
    errors = []
    for kind, target in (("slide_pptx", pptx), ("slide_html", lecture_dir / "slides.html")):
        result = GATES[kind](target, VerifyOptions())
        errors += [f"{kind}: {f.message}" for f in result.findings if f.severity == "error"]
    return errors


if __name__ == "__main__":
    errs = rebuild(Path(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else "")
    print("\n".join(errs) or "Đã dựng lại; cổng slide_pptx và slide_html đạt.")
    sys.exit(1 if errs else 0)
