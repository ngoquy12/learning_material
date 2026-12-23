"""Nhận diện học liệu đã có trên đĩa để không sinh đè: tệp giữ chỗ lúc dựng khung không tính là nội dung."""
from __future__ import annotations

import json
import re
from pathlib import Path

import openpyxl

from core.artifact_status import ArtifactStatus
from core.course_layout import file_name, folder_name, to_long_path
from core.harness.quiz_rules import SESSION_IMPORT_HEADERS, SESSION_IMPORT_SHEET
from core.session_types import SessionType, is_part_allowed

KEPT_NOTE = "giữ bản cũ, chưa theo KS26"

_HTML_COMMENT = re.compile(r"<!--.*?-->", re.S)
# Dòng mở đầu của bộ quiz 0 câu do bản cũ ghi ra khi mô hình không trả câu nào.
_EMPTY_BANK = re.compile(r"Bộ ngân hàng 0 câu trắc nghiệm")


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


def read_text(path: Path) -> str | None:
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
    text = read_text(path)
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
        return all(not line.strip() or line.lstrip().startswith(("#", "<!--")) or _EMPTY_BANK.match(line)
                   for line in text.splitlines())
    return is_placeholder_html(text)


def _has_quiz(folder: Path, kind: str) -> bool:
    if any(not is_placeholder(folder / file_name(kind, ext)) for ext in ("json", "md")):
        return True
    long_folder = to_long_path(folder)
    return long_folder.is_dir() and any(not p.name.startswith("~$") for p in long_folder.glob("*.xlsx"))


def _is_empty_quiz_xlsx(path: Path) -> bool:
    """xlsx theo mẫu import quiz buổi nhưng chỉ có hàng tiêu đề. Tệp khác dạng hoặc không mở được vẫn là nội dung."""
    try:
        workbook = openpyxl.load_workbook(to_long_path(path), read_only=True)
        try:
            rows = workbook[SESSION_IMPORT_SHEET].iter_rows(values_only=True)
            header = next(rows)
            return tuple(header) == SESSION_IMPORT_HEADERS and not any(any(row) for row in rows)
        finally:
            workbook.close()
    except Exception:  # noqa: BLE001 - đang mở, hỏng, thiếu sheet: giữ nguyên
        return False


def holds_only_skeletons(folder: Path) -> bool:
    """Thư mục có tệp và mọi tệp trong đó đều là khung rỗng."""
    long_folder = to_long_path(folder)
    if not long_folder.is_dir():
        return False
    files = [p for p in long_folder.rglob("*") if p.is_file() and not p.name.startswith("~$")]
    return bool(files) and all(is_placeholder(p) for p in files)


def reading_path(lesson_dir: Path) -> Path:
    return Path(lesson_dir) / folder_name("reading") / file_name("reading", "html")


def part_path(unit_dir: Path, part: str) -> Path:
    """Tệp (hoặc thư mục, với quiz) của một phần học liệu cấp lesson; buổi không có lesson con để quiz trong thư mục quiz thực hành."""
    unit_dir = Path(unit_dir)
    if part == "html":
        return reading_path(unit_dir)
    if part == "reading_questions":
        return unit_dir / folder_name("reading_questions") / file_name("reading_questions", "md")
    if part == "video_script":
        return unit_dir / folder_name("video") / "SCRIPT.md"
    practice = unit_dir / folder_name("practice_quiz")
    return practice if to_long_path(practice).is_dir() else unit_dir / folder_name("lesson_quiz")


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
    """Bộ quiz buổi đã có: tập con của {"entrance_quiz", "exit_quiz"}. Bộ 0 câu không tính là đã có."""
    found = set()
    for kind in ("entrance_quiz", "exit_quiz"):
        folder = Path(session_dir) / folder_name(kind)
        xlsx = folder / file_name(kind, "xlsx")
        if not is_placeholder(folder / file_name(kind, "md")) or (
                not is_placeholder(xlsx) and not _is_empty_quiz_xlsx(xlsx)):
            found.add(kind)
    return found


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


def requested_lesson_parts(requested_parts: list, session_kind: str) -> set[str]:
    """Phần cấp lesson mà --parts yêu cầu và hợp với loại buổi."""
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
        if asked and (part == "html" or kind is None or is_part_allowed(kind, part))
    }


def missing_parts(requested_parts: list, session_kind: str, kept: set[str]) -> set[str]:
    """Phần lesson được yêu cầu, hợp với loại buổi mà chưa giữ được bản nào, tức còn phải sinh."""
    return requested_lesson_parts(requested_parts, session_kind) - kept
