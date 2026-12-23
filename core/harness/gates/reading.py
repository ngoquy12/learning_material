"""Cổng bài đọc: bộ kiểm tra của dự án + kiểm tra bổ sung của skill reading_generator."""
from __future__ import annotations

import re
import time
from collections import Counter
from pathlib import Path

from bs4 import BeautifulSoup

from core.course_nature import course_name_from_dir
from core.harness.findings import Finding, GateResult
from core.harness.options import VerifyOptions
from core.reading_budget import budget_findings, measure_html, section_budget_warnings
from core.validators.reading_checks import extra_checks, has_section3_simulator  # noqa: F401 (re-export)

GATE = "reading"

_LANG_RE = re.compile(r"\blanguage-([A-Za-z0-9_+#-]+)")


def course_name_from_path(path: Path) -> str:
    """Tên thư mục môn khi tệp nằm đúng cấu trúc <môn>/<buổi>/<bài>/reading/<tệp>; rỗng nếu không đủ cấp. Dấu gạch dưới đổi thành khoảng trắng để khớp theo từ."""
    parents = Path(path).parents
    return course_name_from_dir(parents[3].name) if len(parents) > 3 else ""


def infer_tech_stack(html: str) -> str:
    """Lớp `language-<x>` xuất hiện nhiều nhất; chuỗi rỗng nếu không có mã."""
    counts = Counter(m.lower() for m in _LANG_RE.findall(html))
    return counts.most_common(1)[0][0] if counts else ""


def page_tech_stack(html: str) -> str:
    """Công nghệ mà pipeline ghi trong thẻ meta của trang; bài chưa có thẻ này thì đoán theo khối mã.

    Cổng không có PM: không đọc thẻ này thì môn không có mã bị chấm như môn lập trình, trái với kết quả duyệt của pipeline.
    """
    meta = BeautifulSoup(html, "html.parser").find("meta", attrs={"name": "tech-stack"})
    return ((meta.get("content") or "").strip() if meta else "") or infer_tech_stack(html)


def page_kind(html: str) -> tuple[str, bool | None]:
    """(loại trang, có phải trang không có mã) mà bộ dựng ghi trong thẻ meta `page-kind`.

    Trang không có thẻ này là bài đọc thường, trừ khi mang khối định hướng của lesson đầu môn; tính chất không mã khi đó là
    None (chưa biết). Không suy từ tên thư mục: "Device Orientation API" không phải buổi định hướng.
    """
    soup = BeautifulSoup(html, "html.parser")
    meta = soup.find("meta", attrs={"name": "page-kind"})
    words = (meta.get("content") or "").split() if meta else []
    if words and words[0] in ("normal", "first-lesson", "orientation"):
        return words[0], "non-code" in words
    return ("first-lesson" if soup.find(id="course-orientation") else "normal"), None


def check_reading(path: Path, opts: VerifyOptions) -> GateResult:
    from core.validators.reading_validator import validate_reading_material

    start = time.perf_counter()
    path = Path(path)
    result = GateResult(kind="reading", path=str(path), gate=GATE)
    try:
        html = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        result.findings.append(Finding("error", GATE, f"Không đọc được tệp: {exc}"))
        result.duration_s = time.perf_counter() - start
        return result
    if not html.strip():
        result.findings.append(Finding("error", GATE, "Tệp bài đọc rỗng"))
        result.duration_s = time.perf_counter() - start
        return result

    kind, non_code = page_kind(html)
    first_lesson = kind == "first-lesson"
    metadata = {
        "tech_stack": page_tech_stack(html),
        "course_name": course_name_from_path(path),
        "lesson_title": path.parent.parent.name,
        "is_orientation": kind == "orientation",
        "is_non_code": non_code,
        "is_first_lesson": first_lesson,
        "enforce_word_budget": True,
        "enforce_code_style": True,
        # Kiểm bổ sung chạy ở dưới để gắn đúng mức độ; không để validator báo thêm một lần nữa.
        "enforce_extra_checks": False,
    }
    _, validator_errors = validate_reading_material(html, metadata)
    from core.harness.code_run import reading_compile_findings

    for msg in reading_compile_findings(html):
        result.findings.append(Finding("error", GATE, msg))
    # Mô phỏng 2.4 không bắt buộc với môn không code và với biến thể mô phỏng ở cuối Mục 3:
    # visual_linter đã dùng cùng quy tắc nên không còn lỗi nào cần hạ mức ở đây.
    for msg in validator_errors:
        result.findings.append(Finding("error", GATE, msg))

    # Lỗi ngân sách đã nằm trong validator_errors; ở đây chỉ thêm cảnh báo.
    measure = measure_html(html)
    result.detail["word_count"] = measure.words
    result.detail["minutes"] = round(measure.minutes, 1)
    result.findings += [Finding("warning", GATE, m) for m in budget_findings(measure, first_lesson)[1]]

    errors, warnings = extra_checks(html)
    result.findings += [Finding("error", GATE, m) for m in errors]
    result.findings += [Finding("warning", GATE, m) for m in warnings]
    result.findings += [Finding("warning", GATE, m) for m in section_budget_warnings(html)]
    result.duration_s = time.perf_counter() - start
    return result
