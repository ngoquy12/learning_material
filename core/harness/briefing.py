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
    facts = {"session": session.title, "lessons": [_lesson(l) for l in (session.lessons if li is None else [session.lessons[li]])]}
    if kind == "quiz_session" and task_id.endswith("entrance_quiz") and (prev := previous_theory(spec, si)) is not None:
        facts["previous_lessons"] = [_lesson(l) for l in spec.sessions[prev].lessons]
    return facts


def brief(spec: CourseSpec, task) -> dict:
    out = {"tech_stack": spec.tech_stack, "profile": _profile(spec), "experience_files": experience_files(spec.tech_stack),
           **pm_facts(spec, task.kind, task.id, task.session_index, task.lesson_index)}
    if not any(l["allowed"] or l["forbidden"] for l in out["lessons"]):
        flat = [(i, j, l.title or l.folder) for i, s in enumerate(spec.sessions) if s.kind in LESSON_KINDS
                for j, l in enumerate(s.lessons)]
        first = (task.session_index, task.lesson_index if task.lesson_index is not None else 0)
        last = (task.session_index, task.lesson_index if task.lesson_index is not None else len(flat))
        out["learned"] = [t for i, j, t in flat if (i, j) < first]
        out["not_yet"] = [t for i, j, t in flat if (i, j) > last]
    return out
