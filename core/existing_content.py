"""Nhận diện học liệu đã có trên đĩa để không sinh đè: tệp giữ chỗ lúc dựng khung không tính là nội dung."""
from __future__ import annotations

import json
import re
from pathlib import Path

from core.artifact_status import ArtifactStatus
from core.course_layout import file_name, folder_name, to_long_path
from core.session_types import SessionType, is_part_allowed

KEPT_NOTE = "giữ bản cũ, chưa theo KS26"

_HTML_COMMENT = re.compile(r"<!--.*?-->", re.S)


def is_placeholder_html(html: str) -> bool:
    """
    HTML rỗng hoặc chỉ có chú thích: mọi dạng khung và tệp giữ chỗ đều là một chú thích đơn.

    Không dò chữ đánh dấu trong thân bài: bài đọc thật có thể nhắc tới "Empty outline" hay "ĐANG KHỞI TẠO".
    """
    text = html.strip()
    if not _HTML_COMMENT.sub("", text).strip():
        return True
    # Một dòng chú thích không có thẻ nào, dù tiêu đề lesson bên trong có chứa "-->".
    return text.startswith("<!--") and text.endswith("-->") and "\n" not in text and "<" not in text[4:]


# Dấu hiệu của nội dung quiz viết tay: phương án A-D, "Câu 1", "Đáp án", dấu hỏi.
_QUIZ_CONTENT_LINE = re.compile(r"^\W*[A-Da-d][.):\]]\s|Câu\s*\d|Đáp án|\?")


def _read(path: Path) -> str | None:
    """Nội dung tệp (chịu được đường dẫn quá 260 ký tự), None nếu không có tệp."""
    long_path = to_long_path(path)
    if not long_path.is_file():
        return None
    return long_path.read_text(encoding="utf-8-sig", errors="replace")


def is_placeholder(path: Path) -> bool:
    """
    Tệp không có, rỗng hoặc chỉ là khung: HTML chỉ có chú thích, JSON rỗng, Markdown chỉ có tiêu đề.
    JSON hỏng hoặc có dạng lạ vẫn là nội dung: giữ nguyên cho tới khi --force.
    """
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
            return False
        # Rỗng là [], {} hoặc đối tượng chỉ bọc các danh sách rỗng.
        return data == [] or (isinstance(data, dict) and all(value == [] for value in data.values()))
    if path.suffix == ".md":
        return all(not line.strip() or line.lstrip().startswith(("#", "<!--")) for line in text.splitlines())
    return is_placeholder_html(text)


def _is_wrapped_skeleton_quiz(folder: Path, kind: str) -> bool:
    """
    Khung quiz cũ của lesson có tiêu đề ngắt dòng: `quiz.json` là `[]`, `quiz.md` chỉ gồm tiêu đề khung và phần
    tiêu đề tràn xuống dòng dưới. Có dấu hiệu nào của nội dung thật thì không tính là khung.
    """
    json_text = _read(folder / file_name(kind, "json"))
    markdown = (_read(folder / file_name(kind, "md")) or "").strip()
    lines = markdown.splitlines()
    return (
        json_text is not None and json_text.strip() == "[]"
        and markdown.startswith("# Quizz lesson:") and len(lines) <= 4
        and all(line.strip() and not _QUIZ_CONTENT_LINE.search(line) for line in lines[1:])
    )


def _has_quiz(folder: Path, kind: str) -> bool:
    has_markdown = not is_placeholder(folder / file_name(kind, "md")) and not _is_wrapped_skeleton_quiz(folder, kind)
    if has_markdown or not is_placeholder(folder / file_name(kind, "json")):
        return True
    long_folder = to_long_path(folder)
    return long_folder.is_dir() and any(not p.name.startswith("~$") for p in long_folder.glob("*.xlsx"))


def reading_path(lesson_dir: Path) -> Path:
    return Path(lesson_dir) / folder_name("reading") / file_name("reading", "html")


def lesson_parts_on_disk(lesson_dir: Path) -> set[str]:
    """Phần học liệu đã có nội dung thật: tập con của {"html", "reading_questions", "quiz", "video_script"}."""
    lesson_dir = Path(lesson_dir)
    parts: set[str] = set()
    # Không đòi cấu trúc của mẫu hiện tại: bài đọc sinh trước đây hay sửa tay vẫn là nội dung.
    if not is_placeholder(reading_path(lesson_dir)):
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
