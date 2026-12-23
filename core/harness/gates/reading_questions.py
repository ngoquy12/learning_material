"""Cổng câu hỏi bài đọc: `reading_questions.md` đúng 3 câu, đúng định dạng của skill, mã trích có thật trong bài đọc.

Quy tắc nằm ở `core/harness/reading_questions_rules.py` (creator gọi cùng hàm khi sinh). Bài đọc được đối chiếu là
`reading.md` hoặc `reading.html` trong thư mục `reading` cùng bài; thiếu bài đọc là lỗi vì câu hỏi
không có gì để neo.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

from core.course_layout import folder_name
from core.harness.findings import Finding, GateResult
from core.harness.gates import GATES
from core.harness.options import VerifyOptions
from core.harness.reading_questions_rules import (
    LEGACY_JSON_NAME,
    reading_as_html,
    QUESTION_COUNT,
    needs_review_path,
    stale_json_problem,
    parse_reading_questions,
    validate_reading_questions_md,
)
from core.harness.registry import normalize_name

GATE = "reading_questions"


def find_sibling_reading(md_path: Path) -> Path | None:
    """Bài đọc của cùng bài trong <bài>/reading/: ưu tiên `reading.md` (bản đưa lên LMS), không có thì `reading.html`."""
    lesson = Path(md_path).resolve().parent.parent
    try:
        for child in sorted(lesson.iterdir(), key=lambda p: p.name):
            if child.is_dir() and normalize_name(child.name) == normalize_name(folder_name("reading")):
                for name in ("reading.md", "reading.html"):
                    if (child / name).is_file():
                        return child / name
    except OSError:
        return None
    return None


def check_reading_questions(path: Path, opts: VerifyOptions) -> GateResult:
    start = time.perf_counter()
    path = Path(path)
    result = GateResult(kind=GATE, path=str(path), gate=GATE)

    def done() -> GateResult:
        result.duration_s = time.perf_counter() - start
        return result

    try:
        md = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        result.findings.append(Finding("error", GATE, f"Không đọc được tệp: {exc}"))
        return done()

    html: str | None = None
    reading = find_sibling_reading(path)
    if reading is None:
        result.findings.append(Finding(
            "error", GATE,
            "Không tìm thấy bài đọc cùng bài (reading/reading.md hoặc reading.html) để đối chiếu đoạn trích trong câu hỏi"))
    else:
        try:
            html = reading_as_html(reading)
        except (OSError, UnicodeDecodeError) as exc:
            result.findings.append(Finding("error", GATE, f"Không đọc được {reading.name}: {exc}"))

    errors, warnings = validate_reading_questions_md(md, html)
    result.findings += [Finding("error", GATE, m) for m in errors]
    result.findings += [Finding("warning", GATE, m) for m in warnings]
    legacy = path.with_name(LEGACY_JSON_NAME)
    if legacy.is_file():
        problem = stale_json_problem(md, legacy.read_text(encoding="utf-8", errors="replace"))
        if problem:
            result.findings.append(Finding("error", GATE, problem))
    result.detail["questions"] = len(parse_reading_questions(md).questions)
    result.detail["expected_questions"] = QUESTION_COUNT

    marker = needs_review_path(path)
    if marker.is_file():
        try:
            reasons = json.loads(marker.read_text(encoding="utf-8")).get("reasons", [])
        except (OSError, ValueError, AttributeError):
            reasons = []
        detail = "; ".join(str(r) for r in reasons[:3]) or "không đọc được lý do"
        result.findings.append(Finding(
            "warning", GATE,
            f"Bộ câu hỏi còn lỗi sau 3 lần sinh, cần giảng viên duyệt tay ({marker.name}): {detail}"))
    return done()


GATES[GATE] = check_reading_questions
