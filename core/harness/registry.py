"""Nhận diện loại tài nguyên học liệu theo cấu trúc thư mục (spec 4.2).

Nhận diện theo tên thư mục cha và tên tệp, sau khi bỏ dấu tiếng Việt và
không phân biệt hoa thường; không phụ thuộc tên môn.
"""
from __future__ import annotations

import os
import re
import unicodedata
from pathlib import Path

KINDS = (
    "reading", "reading_questions", "slide_pptx", "slide_html",
    "quiz_lesson", "quiz_session", "exercise", "lab", "mini_project",
)

SKIP_DIRS = frozenset({"node_modules", ".git", "screenshots", "tai_lieu_giang_vien", "teacher_materials"})
_EXERCISE_RE = re.compile(r"^\d+_")
# Tên thư mục tiếng Anh (chuẩn mới) đi cùng tên cũ của học liệu đã làm.
_QUIZ_DIR_KIND = {"quizz lesson": "quiz_lesson", "quizz session": "quiz_session", "lesson_quiz": "quiz_lesson",
                  "entrance_quiz": "quiz_session", "exit_quiz": "quiz_session"}
_QUIZ_SUFFIXES = (".md", ".xlsx")
# Mảnh HTML mà bộ dựng bài đọc (md_to_reading_html.py) chèn vào reading.html, không phải bài đọc riêng.
_READING_FRAGMENTS = frozenset({"sim.html"})


def normalize_name(name: str) -> str:
    """Bỏ dấu (NFD, bỏ dấu kết hợp, đ -> d) và casefold."""
    decomposed = unicodedata.normalize("NFD", name.replace("đ", "d").replace("Đ", "D"))
    stripped = "".join(c for c in decomposed if not unicodedata.combining(c))
    return stripped.casefold()


def _quiz_dir_kind(directory: Path) -> str | None:
    return _QUIZ_DIR_KIND.get(normalize_name(directory.name))


def _is_mini_project_dir(path: Path) -> bool:
    name = normalize_name(path.name)
    return (name == "mini project" and (path / "de_bai_mini_project.md").is_file()) or (
        name == "mini_project" and (path / "mini_project_brief.md").is_file())


def _is_exercise_dir(path: Path) -> bool:
    return bool(_EXERCISE_RE.match(path.name)) and normalize_name(path.parent.name) in ("bai tap", "homework")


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
    if parent in ("bai doc", "reading") and suffix == ".html" and name not in _READING_FRAGMENTS:
        return "reading"
    if parent in ("cau hoi bai doc", "reading_questions") and name == "reading_questions.md":
        return "reading_questions"
    if parent in ("slide bai giang", "slides") and suffix == ".pptx":
        return "slide_pptx"
    if parent in ("bai giang tren lop", "slides") and name == "slides.html":
        return "slide_html"
    if parent in ("bai thuc hanh", "lab_guide") and name == "lab_guide.md":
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


def discover(root: Path) -> tuple[list[tuple[str, Path]], list[Path]]:
    """Duyệt cây môn học: (các đích có kind, các tệp không nhận diện được)."""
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
            elif normalize_name(current.name) in ("bai doc", "reading") and (
                normalize_name(f) in _READING_FRAGMENTS
                or (f.lower().endswith(".md") and f"{Path(f).stem}.html".casefold() in siblings)
            ):
                continue  # sim.html được chèn vào reading.html; reading.md đi kèm reading.html
            else:
                unknown.append(file_path)
    return found, unknown
