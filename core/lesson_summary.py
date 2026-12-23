"""Tóm tắt nội dung bài đã sinh để làm ngữ cảnh cho tài nguyên cấp session."""

from __future__ import annotations

from typing import Any, Dict, List

from bs4 import BeautifulSoup

from core.course_layout import folder_name
from core.reading_budget import READING_CONTEXT_CHARS


def _from_html(html: str, max_chars: int) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "nav", "footer"]):
        tag.extract()

    parts: List[str] = []
    for heading in soup.find_all(["h2", "h3"]):
        title = heading.get_text(" ", strip=True)
        if not title:
            continue
        para = heading.find_next("p")
        snippet = para.get_text(" ", strip=True)[:180] if para else ""
        parts.append(f"- {title}: {snippet}" if snippet else f"- {title}")
        if sum(len(p) for p in parts) >= max_chars:
            break
    return "\n".join(parts)[:max_chars]


def build_lesson_summary(lesson_title: str, final_state: Dict[str, Any], max_chars: int = 1500) -> str:
    """
    Tóm tắt thật từ bài đọc đã sinh (đề mục + câu mở đầu từng mục).

    Bản trước tìm khóa `reading_sections` mà `master_content` không bao giờ có, rồi nhồi
    thêm một khối ```python cố định, nên slide/bài tập của mọi môn chỉ nhận
    được tên bài cộng một đoạn mã không liên quan.
    """
    summary = f"Bài học: {lesson_title}\n"
    html = str(final_state.get("html_content") or "")
    if html and "Empty outline" not in html and "ĐANG KHỞI TẠO" not in html:
        body = _from_html(html, max_chars)
        if body:
            return summary + body

    master = final_state.get("master_content")
    if isinstance(master, dict):
        concepts = master.get("key_concepts") or master.get("concepts") or []
        if isinstance(concepts, list) and concepts:
            names = [str(c.get("name", c)) if isinstance(c, dict) else str(c) for c in concepts]
            return summary + "Khái niệm chính: " + "; ".join(names)[:max_chars]
    return summary


_PLACEHOLDER_MARKERS = ("Empty outline", "ĐANG KHỞI TẠO")


def approved_reading_text(state: Dict[str, Any], max_chars: int = READING_CONTEXT_CHARS) -> str:
    """
    Văn bản hiển thị của bài đọc ĐÃ SINH trong state, hoặc "" nếu chưa có / chỉ là
    placeholder. Quiz và kịch bản video phải bám bài đọc này, không phải bản nháp
    blueprint/master_content (có thể khác domain và ví dụ).
    """
    html = str(state.get("html_content") or "")
    if len(html) < 1000 or any(marker in html for marker in _PLACEHOLDER_MARKERS):
        return ""
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "nav", "footer"]):
        tag.extract()
    lines = [line.strip() for line in soup.get_text(separator="\n").splitlines() if line.strip()]
    return "\n".join(lines)[:max_chars]


def session_reading_digest(session_dir: Any, max_chars: int = 6000) -> str:
    """Đề mục + câu mở đầu của mọi bài đọc trong buổi (đọc từ đĩa), chia đều ngân sách ký tự cho từng lesson.

    Dùng làm "nguồn sự thật" cho quiz đầu/cuối giờ: câu hỏi chỉ được hỏi điều bài đọc đã dạy.
    """
    from pathlib import Path

    readings = sorted(Path(session_dir).glob(f"Lesson*/{folder_name('reading')}/reading.html"))
    if not readings:
        return ""
    budget = max(400, max_chars // len(readings))
    blocks: List[str] = []
    for path in readings:
        try:
            html = path.read_text(encoding="utf-8")
        except OSError:
            continue
        if any(marker in html for marker in _PLACEHOLDER_MARKERS):
            continue
        body = _from_html(html, budget)
        if body:
            blocks.append(f"{path.parent.parent.name}:\n{body}")
    return "\n\n".join(blocks)[:max_chars]
