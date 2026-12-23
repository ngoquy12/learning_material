"""Tên tiếng Anh của Session, Lesson, chỉ dùng để đặt tên thư mục mới.

Tiêu đề hiển thị cho sinh viên vẫn là `title` trong PM. Cả môn chỉ gọi LLM một lượt,
và chỉ khi còn thư mục chưa được tạo; thư mục đã có thì không bao giờ đổi tên.
"""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

from core.course_layout import find_numbered_dir
from core.utils.llm_parser import extract_json_from_response

MAX_TITLE_LENGTH = 60

# Cụm "UNIVERSAL AGENT CONTRACT" để call_llm không chèn chỉ thị "đầu ra tiếng Việt".
_SYSTEM_PROMPT = (
    "UNIVERSAL AGENT CONTRACT EXCEPTION: your output is used only as folder names, never shown to students. "
    "Answer in ENGLISH only.\n"
    "Translate each Vietnamese course session or lesson title into a short, natural English technical title: "
    f"at most {MAX_TITLE_LENGTH} characters, ASCII only, no numbering, no 'Session'/'Lesson' prefix, "
    "none of the characters \\ / : * ? \" < > |.\n"
    'Return JSON: {"titles": [{"session_id": "...", "lesson_id": "...", "title_en": "..."}]}. '
    "Return every input item once, with session_id and lesson_id copied unchanged "
    "(an empty lesson_id means the item is a session)."
)


def clean_english_title(text: str) -> str:
    """Chuẩn hóa tiêu đề thành phần tên thư mục; trả "" nếu không dùng được (còn chữ tiếng Việt, rỗng)."""
    name = unicodedata.normalize("NFC", str(text or "")).replace("’", "'")
    name = re.sub(r"^\s*(?:session|lesson)\s*\d+\s*[-:.–—]*", " ", name, flags=re.IGNORECASE)
    name = re.sub(r"(?<=[CF])#", " Sharp", name).replace("&", " and ")
    if any(c.isalpha() and not c.isascii() for c in name):
        return ""
    name = re.sub(r"[^A-Za-z0-9 +\-_(),.']", " ", name)
    name = " ".join(name.split()).strip(" .-_,'")
    if len(name) > MAX_TITLE_LENGTH:
        head = name[:MAX_TITLE_LENGTH + 1]
        head = head.rsplit(" ", 1)[0] if " " in head else name[:MAX_TITLE_LENGTH]
        name = head.rstrip(" .-_,'(")
    return name if re.search(r"[A-Za-z0-9]", name) else ""


def _default_llm(system_prompt: str, user_prompt: str) -> str:
    from core.llm import call_llm

    return call_llm(system_prompt, user_prompt, json_mode=True, agent_name="Course Title Translator")


def _items(sessions: list[dict]):
    """(khóa, buổi, lesson hoặc None) của mọi buổi và lesson trong PM."""
    for session in sessions:
        sid = session["session_id"]
        yield (sid, ""), session, None
        for lesson in session.get("lessons", []):
            yield (sid, lesson["lesson_id"]), session, lesson


def _missing_folders(sessions: list[dict], course_dir: Path) -> list[tuple[str, str]]:
    """Khóa của những buổi, lesson sẽ được tạo thư mục mà chưa có trên đĩa."""
    # Cùng tiêu chí với initialize_skeleton_structure: buổi thi, dự án, thực hành không có thư mục lesson.
    from cli.curriculum_parser import is_exam_session, is_practice_session, is_project_or_hackathon_session

    missing: list[tuple[str, str]] = []
    session_dirs: dict[str, Path | None] = {}
    for (sid, lid), session, lesson in _items(sessions):
        if lesson is None:
            session_dirs[sid] = find_numbered_dir(course_dir, sid)
            if session_dirs[sid] is None:
                missing.append((sid, lid))
        elif not (is_exam_session(session) or is_project_or_hackathon_session(session)
                  or is_practice_session(session)):
            if session_dirs[sid] is None or find_numbered_dir(session_dirs[sid], lid) is None:
                missing.append((sid, lid))
    return missing


def translate_course_titles(sessions: list[dict], course_dir: Path, llm=None) -> dict[tuple[str, str], str]:
    """Tên tiếng Anh theo khóa (session_id, lesson_id); lesson_id "" là của buổi.

    `llm(system_prompt, user_prompt) -> str`. Mục không dịch được thì vắng mặt trong kết quả
    (nơi gọi dùng tên trần); lỗi LLM không làm dừng lượt chạy.
    """
    missing = _missing_folders(sessions, course_dir)
    if not missing:
        return {}

    request = [{"session_id": sid, "lesson_id": lid, "title": (lesson or session).get("title", "")}
               for (sid, lid), session, lesson in _items(sessions)]
    try:
        raw = (llm or _default_llm)(_SYSTEM_PROMPT, json.dumps({"titles": request}, ensure_ascii=False))
        data = extract_json_from_response(raw)
        rows = data.get("titles") if isinstance(data, dict) else data
        if not isinstance(rows, list) or not any(isinstance(r, dict) for r in rows):
            raise ValueError("phản hồi không phải danh sách tiêu đề dạng JSON")
    except Exception as err:
        print(f"  [CẢNH BÁO] Không dịch được tiêu đề sang tiếng Anh ({err}); thư mục mới dùng tên trần.")
        return {}

    titles: dict[tuple[str, str], str] = {}
    for row in rows:
        if isinstance(row, dict):
            title = clean_english_title(row.get("title_en") or "")
            if title:
                titles[(str(row.get("session_id") or ""), str(row.get("lesson_id") or ""))] = title
    for sid, lid in missing:
        if (sid, lid) not in titles:
            print(f"  [CẢNH BÁO] Không có tên tiếng Anh dùng được cho {f'{sid} - {lid}' if lid else sid}; "
                  "thư mục dùng tên trần.")
    return titles


def apply_english_titles(sessions: list[dict], titles: dict[tuple[str, str], str]) -> None:
    """Gắn `title_en` ("" nếu không có) vào từng buổi, lesson; `title` giữ nguyên."""
    for key, session, lesson in _items(sessions):
        (session if lesson is None else lesson)["title_en"] = titles.get(key, "")
