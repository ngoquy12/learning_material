"""`export-quiz`: từ quiz.json do agent viết, ghi md và xlsx đúng mẫu import LMS (cùng hàm ghi với pipeline)."""
from __future__ import annotations

import json
from pathlib import Path

from core.course_layout import LayoutError, file_name, folder_name, normalize_name, to_long_path
from core.harness.course_spec import SpecError, load_spec
from core.harness.quiz_rules import NEW_LESSON, OLD_LESSON
from core.harness.spec_init import SPEC_NAME
from core.quiz_excel import (
    QuizWriteError, export_lesson_quiz_to_excel, write_lesson_quiz_markdown, write_session_quiz_set, write_together)

_SESSION_TITLES = {"entrance_quiz": "Quiz đầu giờ", "exit_quiz": "Quiz cuối giờ"}


class QuizExportError(ValueError):
    def __init__(self, messages: list[str]):
        super().__init__("; ".join(messages))
        self.messages = messages


def _blank(value) -> bool:
    return value is None or not str(value).strip()


def _check_lesson(q: dict) -> list[str]:
    bad = [k for k in ("question", "question_type", "explanation", "instant_feedback") if _blank(q.get(k))]
    options = q.get("options")
    if not isinstance(options, list) or len(options) != 4 or any(_blank(o) for o in options):
        bad.append("options (cần đúng 4 phương án)")
    if type(q.get("correct_option_index")) is not int or not 0 <= q["correct_option_index"] <= 3:
        bad.append("correct_option_index (0 đến 3)")
    return bad


def _check_session(q: dict) -> list[str]:
    keys = ["question_content", "difficulty", *(f"answer_{i}" for i in range(1, 5)),
            *(f"explanation_answer_{i}" for i in range(1, 5))]
    bad = [k for k in keys if _blank(q.get(k))]
    if q.get("category") not in (OLD_LESSON, NEW_LESSON):
        bad.append(f"category ({OLD_LESSON} hoặc {NEW_LESSON})")
    if str(q.get("isCorrect")).strip() not in ("1", "2", "3", "4"):
        bad.append("isCorrect (1 đến 4)")
    return bad


def _load(path: Path, check) -> list[dict]:
    try:
        items = json.loads(to_long_path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        raise QuizExportError([f"Không đọc được {path}: {exc}"]) from exc
    if not isinstance(items, list) or not items or not all(isinstance(q, dict) for q in items):
        raise QuizExportError([f"{path}: phải là một danh sách câu hỏi, không rỗng"])
    problems = [f"Câu {n}: thiếu hoặc sai {', '.join(bad)}" for n, q in enumerate(items, 1) if (bad := check(q))]
    if problems:
        raise QuizExportError([f"{path}: chưa ghi gì", *problems])
    return items


def _lesson_title(lesson_dir: Path) -> str:
    """Tên tiếng Việt trong đặc tả môn; không có đặc tả thì lấy phần tên của thư mục."""
    session_dir = lesson_dir.parent
    try:
        spec = load_spec(session_dir.parent / SPEC_NAME)
        for session in spec.sessions:
            for lesson in session.lessons:
                if (session.folder, lesson.folder) == (session_dir.name, lesson_dir.name) and lesson.title:
                    return lesson.title
    except SpecError:
        pass
    return lesson_dir.name.partition(" - ")[2]


def export_quiz(path: Path, balance: bool = False) -> list[Path]:
    """Loại quiz xét theo thư mục chứa tệp. `balance` dàn đều vị trí đáp án đúng và ghi lại chính tệp json."""
    from core.quiz_engine import balance_lesson_answers, balance_session_answers

    path = Path(path).resolve()
    folder = path.parent
    kind = next((k for k in ("lesson_quiz", "entrance_quiz", "exit_quiz")
                 if normalize_name(folder.name) == normalize_name(folder_name(k))), None)
    if kind is None:
        raise QuizExportError([f"Tệp quiz phải nằm trong thư mục lesson_quiz, entrance_quiz hoặc exit_quiz, hiện ở '{folder.name}'"])
    md = folder / file_name(kind, "md")
    if kind == "lesson_quiz":
        items = _load(path, _check_lesson)
        try:
            xlsx = folder / file_name(kind, "xlsx", folder.parent.parent.name, folder.parent.name)
        except LayoutError as exc:
            raise QuizExportError([str(exc)]) from exc
        if balance:
            items = balance_lesson_answers(items)
    else:
        items = _load(path, _check_session)
        xlsx = folder / file_name(kind, "xlsx")
        if balance:
            balance_session_answers(items)
    try:
        if kind == "lesson_quiz":
            title = _lesson_title(folder.parent)
            write_together([(xlsx, lambda p: export_lesson_quiz_to_excel(items, str(p))),
                            (md, lambda p: write_lesson_quiz_markdown(items, str(p), title))])
        else:
            write_session_quiz_set(items, xlsx, md, _SESSION_TITLES[kind])
        if balance:
            to_long_path(path).write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
    except (QuizWriteError, OSError) as exc:
        raise QuizExportError([f"Không ghi được quiz: {exc}"]) from exc
    return [md, xlsx]
