"""Lập kế hoạch nhiệm vụ theo đợt từ đặc tả môn (spec 4.2)."""
from __future__ import annotations

import fnmatch
import itertools
import re
from dataclasses import dataclass, field
from pathlib import Path

from core.course_layout import FOLDERS, file_name, folder_name
from core.existing_content import holds_only_skeletons
from core.course_migration import LegacyLayoutError, ensure_ks26_layout
from core.harness.course_spec import CourseSpec, SessionSpec
from core.harness.registry import SKIP_DIRS, accepted_names, normalize_name


@dataclass
class Task:
    id: str
    kind: str
    gate: str | None
    skill: str
    target: Path | None
    target_hint: str
    depends_on: list[str] = field(default_factory=list)
    wave: int = 1
    session_index: int = 0
    lesson_index: int | None = None
    allowed: list[str] = field(default_factory=list)
    forbidden: list[str] = field(default_factory=list)


class PlanError(Exception):
    pass


def _skipped(name: str) -> bool:
    return name.startswith("~$") or normalize_name(name) in SKIP_DIRS


def _variants(part: str) -> list[str]:
    """Các tên được thử cho một phần đường dẫn: tên của loại học liệu (mới trước) hoặc chính nó."""
    key = normalize_name(part)
    for kind in FOLDERS:
        names = accepted_names(kind)
        if key in map(normalize_name, names):
            return names
    return [part]


def resolve_target(course_dir: Path, parts: list[str], pattern: str | None = None) -> Path | None:
    """Tìm đích; thư mục của loại chưa tới đợt đổi tên được thử cả tên mới lẫn tên cũ."""
    for variant in itertools.product(*map(_variants, parts)):
        found = _resolve_exact(course_dir, list(variant), pattern)
        if found is not None:
            return found
    return None


def _resolve_exact(course_dir: Path, parts: list[str], pattern: str | None) -> Path | None:
    """Đi từng phần theo normalize_name; phần cuối có thể là mẫu (`*.pptx`, `^3_`)."""
    current = Path(course_dir)
    for part in parts:
        if not current.is_dir():
            return None
        key = normalize_name(part)
        match = next(
            (c for c in sorted(current.iterdir(), key=lambda p: p.name)
             if normalize_name(c.name) == key and not _skipped(c.name)),
            None,
        )
        if match is None:
            return None
        current = match
    if pattern is None:
        return current
    if not current.is_dir():
        return None
    is_regex = pattern.startswith("^")
    glob = normalize_name(pattern)
    for child in sorted(current.iterdir(), key=lambda p: normalize_name(p.name)):
        if _skipped(child.name):
            continue
        name = normalize_name(child.name)
        if is_regex:
            if child.is_dir() and re.match(pattern, name):
                return child
        elif child.is_file() and fnmatch.fnmatchcase(name, glob):
            return child
    return None


def _disk_hint(course_dir: Path, hint_parts: list[str]) -> str:
    """Gợi ý đường dẫn: dùng tên thật trên đĩa cho phần tiền tố đã có, phần còn lại giữ theo bảng tên."""
    out: list[str] = []
    current: Path | None = Path(course_dir)
    for part in hint_parts:
        match = None
        if current is not None and current.is_dir():
            match = resolve_target(current, [part])
        out.append(match.name if match else part)
        current = match
    return "/".join(out)


def _dep_sessions(spec: CourseSpec, index: int) -> list[int]:
    session = spec.sessions[index]
    if session.depends_on_sessions is not None:
        return list(session.depends_on_sessions)
    if session.kind == "practice":
        for j in range(index - 1, -1, -1):
            if spec.sessions[j].kind == "theory":
                return [j]
    return []


def _quiz_sets(spec: CourseSpec, si: int, course_dir: Path) -> list[str]:
    """Các bộ quiz của một buổi.

    Chỉ buổi lý thuyết cần quiz; buổi lý thuyết đầu tiên chỉ có bộ cuối giờ.
    Bộ đã có trên đĩa thì luôn được liệt kê, trừ khung rỗng của bộ đầu giờ ở buổi lý thuyết đầu tiên."""
    session = spec.sessions[si]
    needed = set()
    if session.kind == "theory":
        needed.add("exit_quiz")
        if any(s.kind == "theory" for s in spec.sessions[:si]):
            needed.add("entrance_quiz")
    out = []
    for kind in ("entrance_quiz", "exit_quiz"):
        if kind not in needed:
            found = resolve_target(course_dir, [session.folder, folder_name(kind)])
            if found is None or (session.kind == "theory" and holds_only_skeletons(found)):
                continue
        out.append(kind)
    return out


def _number(spec: CourseSpec, unit, index: int) -> int:
    return unit.number if spec.pm and unit.number is not None else index + 1


def _sid(spec: CourseSpec, si: int) -> str:
    """Môn tạo từ PM dùng số buổi của PM (chèn buổi không làm đổi mã việc), môn khác dùng thứ tự."""
    return f"s{_number(spec, spec.sessions[si], si):02d}"


def _lid(spec: CourseSpec, si: int, li: int) -> str:
    return f"{_sid(spec, si)}/l{_number(spec, spec.sessions[si].lessons[li], li):02d}"


def build_tasks(spec: CourseSpec, course_dir: Path) -> list[Task]:
    course_dir = Path(course_dir)
    try:
        ensure_ks26_layout(course_dir)  # tên đã bỏ là lỗi, không phải "thiếu"
    except LegacyLayoutError as exc:
        raise PlanError(str(exc)) from exc
    tasks: list[Task] = []
    readings: dict[int, list[str]] = {}
    for si, session in enumerate(spec.sessions):
        readings[si] = [
            f"{_lid(spec, si, li)}/reading"
            for li, lesson in enumerate(session.lessons)
            if "reading" in spec.lesson_resources(lesson)
        ]

    def add(si, kind, gate, skill, task_id, parts, pattern, hint_parts, deps, li=None, lesson=None):
        target = resolve_target(course_dir, parts, pattern)
        tasks.append(Task(
            id=task_id, kind=kind, gate=gate, skill=skill,
            target=target.resolve() if target else None,
            target_hint=_disk_hint(course_dir, hint_parts), depends_on=list(deps),
            session_index=si, lesson_index=li,
            allowed=list(lesson.allowed) if lesson else [],
            forbidden=list(lesson.forbidden) if lesson else [],
        ))

    def session_tasks(si: int, session: SessionSpec) -> None:
        sid, f = _sid(spec, si), session.folder
        own = readings[si]
        dep_readings = [r for d in _dep_sessions(spec, si) for r in readings[d]]
        # Quiz đầu giờ hỏi cả bài cũ: với môn tạo từ PM, chờ luôn bài đọc của buổi lý thuyết trước.
        previous = [j for j in range(si) if spec.sessions[j].kind == "theory"] if spec.pm else []
        old = readings[previous[-1]] if previous else []
        res = session.resources
        if "quiz_session" in res:
            for name in _quiz_sets(spec, si, course_dir):
                parts = [f, folder_name(name)]
                add(si, "quiz_session", "quiz_session", "quizz_session", f"{sid}/{name}", parts, None, parts,
                    old + own if name == "entrance_quiz" else own)
        if "exercises" in res:
            deps = own if session.kind == "theory" else dep_readings
            homework = folder_name("homework")
            for i in range(1, session.exercises + 1):
                add(si, "exercise", "exercise", "exercise_generator", f"{sid}/exercise_{i}",
                    [f, homework], f"^{i}_", [f, homework, f"{i}_..."], deps)
        if "slide_html" in res:
            parts = [f, folder_name("slide_html"), file_name("slide_html", "html")]
            add(si, "slide_html", "slide_html", "slide_html", f"{sid}/slide_html", parts, None, parts, own)
        if "slide_pptx" in res:
            slides = folder_name("slide_pptx")
            add(si, "slide_pptx", "slide_pptx", "slide_deck", f"{sid}/slide_pptx",
                [f, slides], "*.pptx", [f, slides, "*.pptx"], own)
        if "lab" in res:
            parts = [f, folder_name("lab_guide"), file_name("lab_guide", "md")]
            add(si, "lab", "lab", "lab_generator", f"{sid}/lab", parts, None, parts, dep_readings)

    for si, session in enumerate(spec.sessions):
        for li, lesson in enumerate(session.lessons):
            res = spec.lesson_resources(lesson)
            lid = _lid(spec, si, li)
            base = [session.folder, lesson.folder]
            reading_id = f"{lid}/reading"
            deps = [reading_id] if "reading" in res else []
            if "reading" in res:
                parts = base + [folder_name("reading"), file_name("reading", "html")]
                add(si, "reading", "reading", "reading_generator", reading_id,
                    parts, None, parts, [], li, lesson)
            if "reading_questions" in res:
                parts = base + [folder_name("reading_questions"), file_name("reading_questions", "md")]
                add(si, "reading_questions", "reading_questions", "reading_questions_generator",
                    f"{lid}/reading_questions", parts, None, parts, deps, li, lesson)
            if "quiz_lesson" in res:
                parts = base + [folder_name("lesson_quiz")]
                add(si, "quiz_lesson", "quiz_lesson", "quiz_generator", f"{lid}/quiz_lesson",
                    parts, None, parts, deps, li, lesson)
        session_tasks(si, session)

    repeated = sorted({t.id for t in tasks if sum(x.id == t.id for x in tasks) > 1})
    if repeated:  # trạng thái và kết quả soát lưu theo mã việc: trùng mã là mất việc
        raise PlanError(f"Trùng mã nhiệm vụ {', '.join(repeated)}: mỗi buổi, mỗi lesson cần một số riêng trong đặc tả")
    _assign_waves(tasks)
    tasks.sort(key=lambda t: (t.wave, t.id))
    return tasks


def _assign_waves(tasks: list[Task]) -> None:
    by_id = {t.id: t for t in tasks}
    state: dict[str, int] = {}  # 1 = đang duyệt, 2 = xong

    def visit(task: Task, chain: list[str]) -> int:
        if state.get(task.id) == 2:
            return task.wave
        if state.get(task.id) == 1:
            raise PlanError("Phát hiện chu trình phụ thuộc: " + " -> ".join([*chain, task.id]))
        state[task.id] = 1
        wave = 1
        for dep in task.depends_on:
            if dep not in by_id:
                raise PlanError(f"Nhiệm vụ {task.id} phụ thuộc vào {dep} không tồn tại")
            wave = max(wave, visit(by_id[dep], [*chain, task.id]) + 1)
        task.wave = wave
        state[task.id] = 2
        return wave

    for task in tasks:
        visit(task, [])
