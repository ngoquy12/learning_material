"""Thông tin PM kèm theo mỗi việc mà `next` giao cho agent."""
from __future__ import annotations

import contextlib
import io
from pathlib import Path

from core.course_profiles import PROFILES_DIR, resolve_profile
from core.harness.course_spec import LESSON_KINDS, CourseSpec, LessonSpec
from core.lessons_learned_loader import matched_sections

_ROOT = Path(__file__).resolve().parents[2]
_LESSONS_LEARNED = "goi_ky_nang_hoc_lieu/skills/lessons_learned"


def experience_files(tech_stack: str) -> list[str]:
    names = ["common.md", "ks26.md", *(f"tech/{n}.md" for n in matched_sections(tech_stack))]
    return [f"{_LESSONS_LEARNED}/{n}" for n in names]


def _profile(spec: CourseSpec) -> str:
    with contextlib.redirect_stdout(io.StringIO()):  # resolve_profile tự in thông báo cho pipeline
        found = resolve_profile(spec.tech_stack, f"{spec.course_id} {spec.title}")
    return (PROFILES_DIR / f"{found.name}.md").relative_to(_ROOT).as_posix() if found else ""


def _lesson(lesson: LessonSpec) -> dict:
    return {"id": lesson.id or lesson.folder, "title": lesson.title, "details": lesson.details,
            "expected_output": lesson.expected_output, "allowed": list(lesson.allowed), "forbidden": list(lesson.forbidden)}


def previous_theory(spec: CourseSpec, si: int) -> int | None:
    return next((j for j in range(si - 1, -1, -1) if spec.sessions[j].kind == "theory"), None)


def pm_facts(spec: CourseSpec, kind: str, task_id: str, si: int, li: int | None) -> dict:
    """Phần PM mà học liệu phải bám theo; đổi phần này thì phải soát lại."""
    session = spec.sessions[si]
    facts = {"session": session.title,
             # Dòng của chính buổi trong PM: áp cho mọi lesson của buổi.
             **{f"session_{k}": v for k in ("details", "expected_output", "allowed", "forbidden") if (v := getattr(session, k))},
             "lessons": [_lesson(l) for l in (session.lessons if li is None else [session.lessons[li]])]}
    if kind == "quiz_session" and task_id.endswith("entrance_quiz") and (prev := previous_theory(spec, si)) is not None:
        facts["previous_lessons"] = [_lesson(l) for l in spec.sessions[prev].lessons]
    return facts


def _around(spec: CourseSpec, task) -> tuple[list[tuple], list[tuple]]:
    """(lesson đã học trước, lesson chưa học), mỗi mục là (thứ tự buổi, tên)."""
    flat = [(i, j, l.title or l.folder) for i, s in enumerate(spec.sessions) if s.kind in LESSON_KINDS
            for j, l in enumerate(s.lessons)]
    li = task.lesson_index
    first = (task.session_index, li if li is not None else 0)
    last = (task.session_index, li if li is not None else len(flat))
    return [(i, t) for i, j, t in flat if (i, j) < first], [(i, t) for i, j, t in flat if (i, j) > last]


def _has_scope(facts: dict) -> bool:
    return bool(facts.get("session_allowed") or facts.get("session_forbidden")
                or any(l["allowed"] or l["forbidden"] for l in facts["lessons"]))


def review_facts(spec: CourseSpec, task) -> dict:
    """Mọi thông tin mà một lần soát dựa vào. PM không có phạm vi thì danh sách đã học là phạm vi; lesson thêm về sau
    không làm hết hiệu lực bài đã soát."""
    facts = pm_facts(spec, task.kind, task.id, task.session_index, task.lesson_index)
    out = {"tech_stack": spec.tech_stack, **facts}
    if not _has_scope(facts):
        out["learned"] = [t for _, t in _around(spec, task)[0]]
    return out


def brief(spec: CourseSpec, task) -> dict:
    facts = pm_facts(spec, task.kind, task.id, task.session_index, task.lesson_index)
    out = {"tech_stack": spec.tech_stack, "profile": _profile(spec), "experience_files": experience_files(spec.tech_stack), **facts}
    learned, later = _around(spec, task)
    if _has_scope(facts):  # phạm vi do PM ghi; chỉ nhắc thêm lesson sau trong cùng buổi
        out["not_yet"] = [t for i, t in later if i == task.session_index]
    else:
        out["learned"], out["not_yet"] = [t for _, t in learned], [t for _, t in later]
    return out
