"""Nhận diện học liệu đã có trên đĩa để không sinh đè: tệp giữ chỗ lúc dựng khung không tính là nội dung."""
from __future__ import annotations

import json
import re
from pathlib import Path

from core.artifact_status import ArtifactStatus
from core.course_layout import file_name, folder_name, to_long_path
from core.session_types import SessionType, is_part_allowed

KEPT_NOTE = "giữ bản cũ, chưa theo KS26"

_PLACEHOLDER_MARKERS = ("Empty outline", "ĐANG KHỞI TẠO")
_SECTION_1 = re.compile(r"""id=["']section-1["']""")


def _read(path: Path) -> str | None:
    """Nội dung tệp (chịu được đường dẫn quá 260 ký tự), None nếu không có tệp."""
    long_path = to_long_path(path)
    if not long_path.is_file():
        return None
    return long_path.read_text(encoding="utf-8-sig", errors="replace")


def is_placeholder(path: Path) -> bool:
    """Tệp không có, rỗng hoặc chỉ là khung: HTML `Empty outline`, JSON rỗng, Markdown chỉ có tiêu đề."""
    path = Path(path)
    if path.suffix == ".xlsx":  # khung không bao giờ tạo xlsx
        return not to_long_path(path).is_file()
    text = _read(path)
    if text is None or not text.strip():
        return True
    if path.suffix == ".json":
        try:
            data = json.loads(text)
        except ValueError:
            return True
        if isinstance(data, dict):
            data = data.get("lesson_quiz") or data.get("quiz")
        return not (isinstance(data, list) and data)
    if path.suffix == ".md":
        return all(not line.strip() or line.lstrip().startswith(("#", "<!--")) for line in text.splitlines())
    return any(marker in text for marker in _PLACEHOLDER_MARKERS)


def _has_quiz(folder: Path, kind: str) -> bool:
    if any(not is_placeholder(folder / file_name(kind, ext)) for ext in ("json", "md")):
        return True
    long_folder = to_long_path(folder)
    return long_folder.is_dir() and any(not p.name.startswith("~$") for p in long_folder.glob("*.xlsx"))


def reading_path(lesson_dir: Path) -> Path:
    return Path(lesson_dir) / folder_name("reading") / file_name("reading", "html")


def lesson_parts_on_disk(lesson_dir: Path) -> set[str]:
    """Phần học liệu đã có nội dung thật: tập con của {"html", "reading_questions", "quiz", "video_script"}."""
    lesson_dir = Path(lesson_dir)
    parts: set[str] = set()
    html = reading_path(lesson_dir)
    if not is_placeholder(html) and _SECTION_1.search(_read(html)):
        parts.add("html")
    if not is_placeholder(lesson_dir / folder_name("reading_questions") / file_name("reading_questions", "md")):
        parts.add("reading_questions")
    # Buổi không có lesson con để quiz trong thư mục quiz thực hành.
    if any(_has_quiz(lesson_dir / folder_name(kind), "lesson_quiz") for kind in ("lesson_quiz", "practice_quiz")):
        parts.add("quiz")
    if not is_placeholder(lesson_dir / folder_name("video") / "SCRIPT.md"):
        parts.add("video_script")
    return parts


def session_quizzes_on_disk(session_dir: Path) -> set[str]:
    """Bộ quiz buổi đã có: tập con của {"entrance_quiz", "exit_quiz"}."""
    return {
        kind for kind in ("entrance_quiz", "exit_quiz")
        if any(not is_placeholder(Path(session_dir) / folder_name(kind) / file_name(kind, ext)) for ext in ("md", "xlsx"))
    }


def kept_parts(lesson_dir: Path, checkpoint: dict | None, force: bool) -> set[str]:
    """
    Phần phải giữ nguyên trên đĩa. Không có điểm lưu KS26 hoặc điểm lưu đã xuất bản: mọi phần đang có.
    Điểm lưu còn dở (đang chạy, bản nháp) thì chạy tiếp như thường, chỉ giữ những phần mà lượt trước đã giữ.
    """
    if force:
        return set()
    on_disk = lesson_parts_on_disk(lesson_dir)
    if checkpoint and checkpoint.get("artifacts_status", {}).get("session") != ArtifactStatus.PUBLISHED:
        return on_disk & set(checkpoint.get("kept_parts") or [])
    return on_disk


def missing_parts(requested_parts: list, session_kind: str, kept: set[str]) -> set[str]:
    """Phần lesson được yêu cầu, hợp với loại buổi mà chưa giữ được bản nào, tức còn phải sinh."""
    requested = set(requested_parts)
    wanted = {
        "html": "html" in requested,
        "reading_questions": bool(requested & {"all", "html", "quiz", "reading_questions"}),
        "quiz": "quiz" in requested,
        "video_script": bool(requested & {"all", "video", "video_script"}),
    }
    try:
        kind = SessionType(str(session_kind).upper())
    except ValueError:
        kind = None
    return {
        part for part, asked in wanted.items()
        if asked and part not in kept and (part == "html" or kind is None or is_part_allowed(kind, part))
    }
