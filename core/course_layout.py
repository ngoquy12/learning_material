"""Nguồn duy nhất của tên thư mục và tên tệp học liệu (chuẩn KS26).

Tên được chuyển theo đợt: loại có đợt <= ACTIVE_STAGE dùng tên mới, các loại còn
lại giữ tên cũ. Không nhập từ core.harness để tránh vòng phụ thuộc.
"""
from __future__ import annotations

import os
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

ACTIVE_STAGE: int = 1


@dataclass(frozen=True)
class Folder:
    kind: str
    new: str
    old: tuple[str, ...]
    stage: int


# Thứ tự có ý nghĩa: tên ứng với nhiều loại (slides, Bài tập) thuộc về loại đứng trước.
FOLDERS: dict[str, Folder] = {
    kind: Folder(kind, new, old, stage)
    for kind, new, old, stage in (
        ("reading", "reading", ("Bài đọc",), 1),
        ("reading_questions", "reading_questions", ("Câu hỏi bài đọc",), 1),
        ("lesson_quiz", "lesson_quiz", ("Quizz lesson",), 1),
        ("entrance_quiz", "entrance_quiz", ("Quizz session",), 1),
        ("exit_quiz", "exit_quiz", ("Quizz session",), 1),
        ("homework", "homework", ("Bài tập",), 2),
        ("practice_exercises", "legacy", ("Bài tập",), 2),
        ("lab_guide", "lab_guide", ("Bài thực hành",), 2),
        ("practice_quiz", "legacy", ("Câu hỏi Quizz",), 2),
        ("slide_pptx", "slides", ("Slide bài giảng",), 3),
        ("slide_html", "slides", ("Bài giảng trên lớp",), 3),
        ("video", "video", ("Video",), 3),
        ("mini_project", "mini_project", ("Mini project",), 3),
        ("exam_practical", "legacy", ("Đề thi thực hành",), 3),
        ("exam_mcq", "legacy", ("Đề thi trắc nghiệm",), 3),
        ("exam_oral", "legacy", ("Câu hỏi vấn đáp",), 3),
        ("entrance_test", "legacy", ("Bài kiểm tra đầu giờ",), 3),
        ("srs", "legacy", ("Tài liệu đặc tả SRS",), 3),
    )
}

# Tên tệp (không đuôi) khác với tên loại.
_FILE_STEMS = {"lesson_quiz": "quiz", "slide_html": "slides"}
_NUMBERED_RE = re.compile(r"^(session|lesson)\s*0*(\d+)(?!\d)")


class LayoutError(ValueError):
    """Cây thư mục hoặc mã buổi, lesson không xác định được đường dẫn duy nhất."""


def normalize_name(name: str) -> str:
    """Bỏ dấu (NFD, bỏ dấu kết hợp, đ -> d) và casefold."""
    decomposed = unicodedata.normalize("NFD", name.replace("đ", "d").replace("Đ", "D"))
    stripped = "".join(c for c in decomposed if not unicodedata.combining(c))
    return stripped.casefold()


def folder_name(kind: str) -> str:
    folder = FOLDERS[kind]
    return folder.new if folder.stage <= ACTIVE_STAGE else folder.old[0]


def kind_of_folder(name: str) -> str | None:
    """Loại của một tên thư mục, hoặc None.

    `legacy` và `Quizz session` chứa nhiều loại, nơi gọi phải tự xử lý.
    """
    key = normalize_name(name)
    if key in ("legacy", "quizz session"):
        return None
    for folder in FOLDERS.values():
        if key in (normalize_name(n) for n in (folder.new, *folder.old)):
            return folder.kind
    return None


def is_retired_name(name: str) -> bool:
    """Tên cũ của một loại đã bật tên mới."""
    key = normalize_name(name)
    # "Video" và "video" là một thư mục trên Windows: trùng tên mới thì không coi là tên cũ.
    if any(key == normalize_name(f.new) for f in FOLDERS.values()):
        return False
    return any(
        key == normalize_name(old)
        for f in FOLDERS.values() if f.stage <= ACTIVE_STAGE
        for old in f.old
    )


def _number(item_id: str) -> int | None:
    match = _NUMBERED_RE.match(normalize_name(item_id))
    return int(match.group(2)) if match else None


def file_name(kind: str, ext: str, session_id: str = "", lesson_id: str = "") -> str:
    """Tên tệp của một loại học liệu; tệp Excel quiz lesson mang số buổi và số lesson."""
    if kind == "lesson_quiz" and ext == "xlsx":
        session, lesson = _number(session_id), _number(lesson_id)
        if session is None or lesson is None:
            raise LayoutError(
                f"Không đọc được số buổi, số lesson để đặt tên tệp quiz: {session_id!r}, {lesson_id!r}")
        return f"{kind}_s{session:02d}_l{lesson:02d}.{ext}"
    return f"{_FILE_STEMS.get(kind, kind)}.{ext}"


def to_long_path(path: Path) -> Path:
    """Đường dẫn tuyệt đối, trên Windows thêm tiền tố `\\\\?\\` để vượt giới hạn 260 ký tự."""
    abs_path = os.path.abspath(str(path))
    if os.name == "nt" and not abs_path.startswith("\\\\?\\"):
        if abs_path.startswith("\\\\"):  # đường dẫn mạng \\máy\thư_mục
            abs_path = "\\\\?\\UNC\\" + abs_path[2:]
        else:
            abs_path = "\\\\?\\" + abs_path
    return Path(abs_path)


def find_numbered_dir(parent: Path, item_id: str) -> Path | None:
    """Thư mục con đang có của buổi hoặc lesson `item_id`, so theo số chứ không theo tiêu đề.

    Tìm trên dạng đường dẫn dài (thiếu nó, `is_dir` trả False khi đường dẫn vượt 260 ký tự);
    kết quả giữ đúng dạng của `parent` mà nơi gọi đưa vào.
    """
    parent = Path(parent)
    long_parent = to_long_path(parent)
    if not long_parent.is_dir():
        return None
    key = normalize_name(item_id)
    numbered = _NUMBERED_RE.match(key)

    def matches(name: str) -> bool:
        name = normalize_name(name)
        if not numbered:  # mã không đánh số: chỉ nhận "<mã>" hoặc "<mã> - <tiêu đề>"
            return name == key or name.startswith(f"{key} - ")
        other = _NUMBERED_RE.match(name)
        return bool(other) and (other.group(1), int(other.group(2))) == (numbered.group(1), int(numbered.group(2)))

    found = sorted(c.name for c in long_parent.iterdir() if c.is_dir() and matches(c.name))
    if len(found) > 1:
        names = ", ".join(f"'{name}'" for name in found)
        raise LayoutError(f"Nhiều thư mục cùng là {item_id} trong {parent}: {names}. Hãy gộp lại còn một.")
    return parent / found[0] if found else None


def _item_path(parent: Path, item_id: str, title_en: str) -> Path:
    name = f"{item_id} - {title_en}" if title_en else item_id
    return find_numbered_dir(parent, item_id) or Path(parent) / name


def session_path(course_dir: Path, session_id: str, title_en: str = "") -> Path:
    """Thư mục buổi: giữ thư mục đang có, chưa có thì trả đường dẫn mới (không tạo)."""
    return _item_path(course_dir, session_id, title_en)


def lesson_path(session_dir: Path, lesson_id: str, title_en: str = "") -> Path:
    """Thư mục lesson: giữ thư mục đang có, chưa có thì trả đường dẫn mới (không tạo)."""
    return _item_path(session_dir, lesson_id, title_en)
