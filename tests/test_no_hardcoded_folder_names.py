"""Tên thư mục học liệu chỉ được lấy từ core.course_layout.

Quét bằng `ast` mã nguồn của pipeline. Vi phạm là một hằng chuỗi (không phải docstring) có đoạn
đường dẫn trùng một tên cũ, hoặc vế phải của phép `/` là hằng trùng một tên mới trong FOLDERS.
"""
from __future__ import annotations

import ast
from collections import Counter
from pathlib import Path

from core.course_layout import FOLDERS, normalize_name

ROOT = Path(__file__).resolve().parent.parent
SCANNED = ("agents", "core", "cli", "scripts")
OLD_NAMES = {normalize_name(old) for f in FOLDERS.values() for old in f.old}
NEW_NAMES = {f.new for f in FOLDERS.values()}
NEW_KEYS = {normalize_name(name) for name in NEW_NAMES}

_SESSION_TYPE = "giá trị hình thức buổi học trong PM, so với loại buổi chứ không phải thư mục"
_STEP = "nhãn bước cấp buổi trong báo cáo và nhật ký"
_DOC = "tên tài liệu trong phản hồi của bộ duyệt đề thi"
_SLIDE = "chữ hiển thị trên slide"
_WORD = "cụm từ trong văn bản, dùng để soát câu chữ"
_TITLE = "tiêu đề dự phòng khi không có tên bài"

# (tệp, chuỗi đúng nguyên văn) -> (số lần được xuất hiện, lý do). Chỉ nhận nhãn cho người đọc, không nhận
# chuỗi dựng hay tìm đường dẫn; thêm một lần dùng cùng chuỗi trong tệp đó cũng bị báo.
ALLOWED_LABELS: dict[tuple[str, str], tuple[int, str]] = {
    ("agents/creators/exercise_package_creator.py", "Bài tập"): (3, _TITLE),
    ("agents/creators/homework_creator.py", "Bài tập"): (1, _TITLE),
    ("agents/creators/mini_project_creator.py", "Mini project"): (1, _TITLE),
    ("agents/creators/mini_project_creator.py", "Mini Project"): (1, "tên loại tài liệu gửi vào bộ soát kiến trúc"),
    ("agents/exam_agents.py", "Đề thi thực hành"): (1, _DOC),
    ("agents/exam_agents.py", "Đề thi trắc nghiệm"): (1, _DOC),
    ("agents/exam_agents.py", "Câu hỏi vấn đáp"): (1, _DOC),
    ("agents/pm_generator_agent.py", "Mini project"): (8, _SESSION_TYPE),
    ("agents/pm_schemas.py", "Mini project"): (1, _SESSION_TYPE),
    ("cli/commands/workflow_cmd.py", "Slide bài giảng"): (1, _STEP),
    ("cli/commands/workflow_cmd.py", "Bài giảng trên lớp"): (2, _STEP),
    ("cli/commands/workflow_cmd.py", "Bài thực hành"): (1, _STEP),
    ("cli/commands/workflow_cmd.py", "mini project"): (1, _SESSION_TYPE),
    ("cli/curriculum_parser.py", "mini project"): (2, _SESSION_TYPE),
    ("agents/practice_agents.py", "Bài tập"): (2, _TITLE),
    ("agents/practice_agents.py", "bai tap"): (1, _WORD),
    ("agents/practice_agents.py", "bài tập"): (1, _WORD),
    ("core/course_architecture.py", "bài tập"): (1, _WORD),
    ("core/harness/pm_spec.py", "mini project"): (1, _SESSION_TYPE),
    ("core/harness/quiz_rules.py", "slide bài giảng"): (1, _WORD),
    ("core/harness/quiz_rules.py", "bài đọc"): (1, _WORD),
    ("core/harness/reading_questions_rules.py", "bài thực hành"): (1, _WORD),
    ("core/harness/reading_questions_rules.py", "bài tập"): (1, _WORD),
    ("core/pm_ks26_importer.py", "mini project"): (1, _SESSION_TYPE),
    ("core/pm_validators/academic_tone_validator.py", "bài tập"): (1, _WORD),
    ("core/pm_validators/structure_validator.py", "Mini project"): (4, _SESSION_TYPE),
    ("core/pm_validators/structure_validator.py", "mini project"): (1, _SESSION_TYPE),
    ("core/renderers/lecture/frame_deck_compiler.py", "Bài tập"): (1, _SLIDE),
    ("core/renderers/lecture/frame_deck_compiler.py", "Bài giảng trên lớp"): (1, _SLIDE),
    ("core/renderers/lecture/outline_deck_compiler.py", "Slide Bài Giảng"): (1, _SLIDE),
    ("core/renderers/reading/ks26_design.py", "Bài đọc"): (1, "nhãn đầu bài hiển thị trên trang"),
    ("core/sanitizers/diacritics_sanitizer.py", "bài đọc"): (1, "khôi phục dấu tiếng Việt trong văn xuôi"),
    ("core/sanitizers/diacritics_sanitizer.py", "Bài đọc"): (1, "khôi phục dấu tiếng Việt trong văn xuôi"),
    ("core/session_types.py", "mini project"): (2, _SESSION_TYPE),
    ("scripts/generate_pm_template.py", "Mini Project"): (1, _SESSION_TYPE),
    ("scripts/scaffold_course_resources.py", "Mini project"): (1, _SESSION_TYPE),
}


def _docstrings(tree: ast.AST) -> set[int]:
    owners = (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
    return {
        id(node.body[0].value) for node in ast.walk(tree)
        if isinstance(node, owners) and node.body
        and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant)
    }


def _is_old_segment(segment: str) -> bool:
    # "video" viết đúng như tên mới là tên mới (hoặc khóa của --parts), "Video" là tên cũ.
    return segment not in NEW_NAMES and normalize_name(segment) in OLD_NAMES


def _is_new_name_joined(node: ast.AST) -> bool:
    if not (isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div)):
        return False
    right = node.right
    if not (isinstance(right, ast.Constant) and isinstance(right.value, str)):
        return False
    # "ppt/slides" là cấu trúc bên trong tệp PowerPoint, không phải thư mục học liệu.
    inside_pptx = isinstance(node.left, ast.BinOp) and getattr(node.left.right, "value", None) == "ppt"
    return not inside_pptx and normalize_name(right.value) in NEW_KEYS


def scan_source(source: str) -> list[tuple[int, str]]:
    """[(dòng, chuỗi)] vi phạm trong một đoạn mã."""
    tree = ast.parse(source)
    docstrings, found = _docstrings(tree), {}
    for node in ast.walk(tree):
        if _is_new_name_joined(node):
            found[id(node.right)] = (node.right.lineno, node.right.value)
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docstrings:
            if any(_is_old_segment(s) for s in node.value.replace("\\", "/").split("/")):
                found[id(node)] = (node.lineno, node.value)
    return sorted(found.values())


def _scanned_files() -> list[Path]:
    files = [p for top in SCANNED for p in (ROOT / top).rglob("*.py")] + [ROOT / "main.py"]
    skipped = ROOT / "core" / "sandbox"
    return sorted(p for p in files if p != ROOT / "core" / "course_layout.py" and skipped not in p.parents)


def _all_findings() -> list[tuple[str, int, str]]:
    return [
        (path.relative_to(ROOT).as_posix(), line, value)
        for path in _scanned_files()
        for line, value in scan_source(path.read_text(encoding="utf-8-sig"))
    ]


def scan_repo() -> list[str]:
    found = _all_findings()
    used = Counter((rel, value) for rel, _, value in found)
    return [
        f"{rel}:{line}: {value!r}" for rel, line, value in found
        if used[rel, value] > ALLOWED_LABELS.get((rel, value), (0, ""))[0]
    ]


def test_no_hardcoded_folder_names():
    assert scan_repo() == []


def test_scanner_catches_both_forms():
    assert len(scan_source('p = d / "reading"\nq = "Bài đọc/reading.html"')) == 2


def test_scanner_ignores_docstrings_part_keys_and_pptx_internals():
    source = 'def f(d):\n    """Bài đọc"""\n    parts = ["video", "Bài tập "]\n    return d / "ppt" / "slides"\n'
    assert scan_source(source) == []
    assert len(scan_source('p = d / "Video"')) == 1


def test_allowed_labels_match_their_counts():
    used = Counter((rel, value) for rel, _, value in _all_findings())
    assert {key: used[key] for key in ALLOWED_LABELS} == {key: count for key, (count, _) in ALLOWED_LABELS.items()}
