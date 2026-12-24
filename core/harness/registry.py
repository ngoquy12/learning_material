"""Nhận diện loại tài nguyên học liệu theo cấu trúc thư mục (spec 4.2).

Nhận diện theo tên thư mục cha và tên tệp, sau khi bỏ dấu tiếng Việt và
không phân biệt hoa thường; không phụ thuộc tên môn. Tên thư mục lấy từ
bảng FOLDERS của core.course_layout: loại đã bật tên KS26 chỉ nhận tên mới.
"""
from __future__ import annotations

import os
import re
from pathlib import Path

from core.course_layout import FOLDERS, is_retired_name, normalize_name
from core.existing_content import holds_only_skeletons

KINDS = (
    "reading", "reading_questions", "slide_pptx", "slide_html",
    "quiz_lesson", "quiz_session", "exercise", "lab", "mini_project",
)

SKIP_DIRS = frozenset({"node_modules", ".git", "screenshots", "tai_lieu_giang_vien", "teacher_materials", "legacy", "reviews"})
_EXERCISE_RE = re.compile(r"^\d+_")
_QUIZ_SUFFIXES = (".md", ".xlsx")
# Mảnh HTML mà bộ dựng bài đọc (md_to_reading_html.py) chèn vào reading.html, không phải bài đọc riêng.
_READING_FRAGMENTS = frozenset({"sim.html"})


def accepted_names(kind: str) -> list[str]:
    """Tên thư mục harness nhận cho một loại của FOLDERS, tên mới đứng trước.

    Loại chưa tới đợt đổi tên còn nhận cả tên cũ.
    """
    folder = FOLDERS[kind]
    return [name for name in (folder.new, *folder.old) if not is_retired_name(name)]


def _keys(*kinds: str) -> frozenset[str]:
    return frozenset(normalize_name(name) for kind in kinds for name in accepted_names(kind))


_READING_DIRS = _keys("reading")
_QUESTION_DIRS = _keys("reading_questions")
_PPTX_DIRS = _keys("slide_pptx")
_SLIDE_HTML_DIRS = _keys("slide_html")
_LAB_DIRS = _keys("lab_guide")
_EXERCISE_DIRS = _keys("homework")
_QUIZ_DIR_KIND = {
    **dict.fromkeys(_keys("lesson_quiz"), "quiz_lesson"),
    **dict.fromkeys(_keys("entrance_quiz", "exit_quiz"), "quiz_session"),
}


def _quiz_dir_kind(directory: Path) -> str | None:
    return _QUIZ_DIR_KIND.get(normalize_name(directory.name))


def _is_mini_project_dir(path: Path) -> bool:
    name, folder = normalize_name(path.name), FOLDERS["mini_project"]
    return (name == normalize_name(folder.old[0]) and (path / "de_bai_mini_project.md").is_file()) or (
        name == normalize_name(folder.new) and (path / "mini_project_brief.md").is_file())


def _is_exercise_dir(path: Path) -> bool:
    return bool(_EXERCISE_RE.match(path.name)) and normalize_name(path.parent.name) in _EXERCISE_DIRS


def detect_kind(path: Path) -> str | None:
    """Trả loại tài nguyên của một thư mục (bài tập, quiz) hoặc tệp, hoặc None."""
    path = Path(path)
    if path.is_dir():
        if _is_exercise_dir(path):
            return "exercise"
        if _is_mini_project_dir(path):
            return "mini_project"
        return _quiz_dir_kind(path)
    name = normalize_name(path.name)
    if name.startswith("~$"):
        return None
    parent = normalize_name(path.parent.name)
    suffix = Path(name).suffix
    if parent in _READING_DIRS and suffix == ".html" and name not in _READING_FRAGMENTS:
        return "reading"
    if parent in _QUESTION_DIRS and name == "reading_questions.md":
        return "reading_questions"
    if parent in _PPTX_DIRS and suffix == ".pptx":
        return "slide_pptx"
    if parent in _SLIDE_HTML_DIRS and name == "slides.html":
        return "slide_html"
    if parent in _LAB_DIRS and name == "lab_guide.md":
        return "lab"
    quiz_kind = _QUIZ_DIR_KIND.get(parent)
    if quiz_kind == "quiz_lesson" and (name == "quiz.md" or suffix == ".xlsx"):
        return quiz_kind
    if quiz_kind == "quiz_session" and suffix in _QUIZ_SUFFIXES:
        return quiz_kind
    return None


def _has_quiz_files(directory: Path) -> bool:
    return any(
        child.is_file() and child.suffix.lower() in _QUIZ_SUFFIXES and not child.name.startswith("~$")
        for child in directory.iterdir()
    )


def _session_number(directory: Path) -> int | None:
    match = re.match(r"^session\s*(\d+)", normalize_name(directory.name))
    return int(match.group(1)) if match else None


def _is_unused_entrance_skeleton(directory: Path) -> bool:
    """
    Khung bộ đầu giờ (chỉ có tệp giữ chỗ) ở buổi lý thuyết đầu tiên: buổi đó không có bộ này nên không kiểm.
    Cổng không có PM: buổi lý thuyết đầu tiên là buổi số nhỏ nhất trong môn có thư mục quiz buổi.
    """
    if normalize_name(directory.name) not in _keys("entrance_quiz") or not holds_only_skeletons(directory):
        return False
    session = directory.resolve().parent
    number = _session_number(session)
    if number is None:
        return False
    return not any(
        (_session_number(other) or number) < number
        and any(_quiz_dir_kind(child) == "quiz_session" for child in other.iterdir() if child.is_dir())
        for other in session.parent.iterdir() if other.is_dir()
    )


def empty_question_dirs(root: Path) -> list[Path]:
    """Các thư mục câu hỏi bài đọc không có tệp nào."""
    empty = []
    for dirpath, dirnames, filenames in os.walk(Path(root)):
        dirnames[:] = sorted(d for d in dirnames if normalize_name(d) not in SKIP_DIRS)
        if normalize_name(Path(dirpath).name) in _QUESTION_DIRS and not dirnames and not filenames:
            empty.append(Path(dirpath))
    return empty


def discover(root: Path, skipped: list[tuple[Path, str]] | None = None) -> tuple[list[tuple[str, Path]], list[Path]]:
    """
    Duyệt cây môn học: (các đích có kind, các tệp không nhận diện được).
    `skipped` (nếu truyền) nhận từng thư mục cố ý không kiểm kèm lý do, để người gọi báo lại.
    """
    root = Path(root)
    found: list[tuple[str, Path]] = []
    unknown: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        current = Path(dirpath)
        keep: list[str] = []
        for d in sorted(dirnames):
            if normalize_name(d) in SKIP_DIRS:
                continue
            child = current / d
            if _is_exercise_dir(child):
                found.append(("exercise", child))
                continue
            if _is_mini_project_dir(child):
                found.append(("mini_project", child))
                continue
            if _is_unused_entrance_skeleton(child):
                if skipped is not None:
                    skipped.append((child, (
                        f"{current.name}: không kiểm khung quiz đầu giờ (chỉ có tệp giữ chỗ) vì đây được coi là "
                        "buổi lý thuyết đầu tiên (buổi số nhỏ nhất của môn có thư mục quiz buổi), "
                        "buổi đó không có bộ đầu giờ")))
                continue
            quiz_kind = _quiz_dir_kind(child)
            if quiz_kind and _has_quiz_files(child):
                found.append((quiz_kind, child))
                continue
            keep.append(d)
        dirnames[:] = keep
        siblings = {f.casefold() for f in filenames}
        for f in sorted(filenames):
            file_path = current / f
            kind = detect_kind(file_path)
            if kind:
                found.append((kind, file_path))
            elif normalize_name(current.name) in _READING_DIRS and (
                normalize_name(f) in _READING_FRAGMENTS
                or (f.lower().endswith(".md") and f"{Path(f).stem}.html".casefold() in siblings)
            ):
                continue  # sim.html được chèn vào reading.html; reading.md đi kèm reading.html
            else:
                unknown.append(file_path)
    return found, unknown
