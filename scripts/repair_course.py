"""Sửa đúng những chỗ sai của tài nguyên đã sinh, không sinh lại cả bài.

    python scripts/repair_course.py "<thư mục môn hoặc session>" [--tech-stack python/core] [--dry-run]

Hiện sửa quiz lesson (các thư mục `lesson_quiz`): câu nào cổng báo lỗi thì chỉ câu đó được viết lại bằng một lần gọi model nhỏ,
các câu đạt giữ nguyên; ghi lại quiz.json, quiz.md và xlsx chỉ khi sửa hết lỗi. `--dry-run` chỉ liệt kê lỗi, không gọi model.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from core.course_layout import folder_name  # noqa: E402


def quiz_dirs(root: Path):
    return sorted(p for p in root.rglob("*") if p.is_dir() and p.name in (folder_name("lesson_quiz"), folder_name("practice_quiz")) and (p / "quiz.json").is_file())


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("path")
    parser.add_argument("--tech-stack", default="python/core")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    import json

    from agents.creators.quiz_creator import build_item_rewriter, extract_lang_tag
    from core.prompts import render_prompt
    from core.quiz_repair import _items_of, repair_quiz_dir
    from core.validators.quiz_validator import validate_quiz_json

    lang_tag = extract_lang_tag(args.tech_stack)
    system_prompt = render_prompt("quiz_creator.j2", {"tech_stack": args.tech_stack, "lang_tag": lang_tag})
    summary = {"pass": 0, "repaired": 0, "unresolved": 0, "missing": 0}
    for folder in quiz_dirs(Path(args.path)):
        label = re.sub(r"\s+", " ", str(folder.relative_to(args.path)))
        if args.dry_run:
            data = json.loads((folder / "quiz.json").read_text(encoding="utf-8"))
            _, errors = validate_quiz_json(_items_of(data), require_feedback=True)
            print(f"{label}: {len(errors)} lỗi")
            continue
        m = re.search(r"Session\s*(\d+)", str(folder))
        l = re.search(r"Lesson\s*(\d+)", str(folder))
        rewrite = build_item_rewriter(system_prompt, lang_tag, f"Session {m.group(1)}" if m else "", f"Lesson {l.group(1)}" if l else "")
        result = repair_quiz_dir(folder, rewrite)
        summary[result["status"]] += 1
        print(f"{label}: {result['status']}" + (f", đã sửa câu {result['fixed']}" if result["fixed"] else "") + (f", còn {len(result['remaining'])} lỗi" if result["remaining"] else ""))
        for message in result["remaining"][:6]:
            print(f"    - {message}")
    if not args.dry_run:
        print(summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
