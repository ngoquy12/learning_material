"""Nhận ra môn còn dùng tên thư mục cũ và chuyển sang tên KS26, có nhật ký để hoàn tác.

Chỉ xét thư mục học liệu nằm trực tiếp trong buổi hoặc trong lesson; tên lấy từ
core.course_layout. Không ghi đè tệp nào: xung đột được báo trước khi đổi bất cứ thứ gì.
Mọi thao tác đĩa dùng dạng đường dẫn dài để vượt giới hạn 260 ký tự của Windows.
"""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

from core.course_layout import (
    FOLDERS,
    LayoutError,
    file_name,
    folder_name,
    is_retired_name,
    kind_of_folder,
    normalize_name,
    to_long_path,
)
from core.harness.quiz_rules import NEEDS_REVIEW_SUFFIX

JOURNAL_NAME = ".ks26_migration.json"

LEGACY_DIR = "legacy"
_SESSION_RE = re.compile(r"^session\s*\d+")
_LESSON_RE = re.compile(r"^lesson\s*\d+")
_LESSON_EXCEL_RE = re.compile(r"^quizz_session0*(\d+)_lesson0*(\d+)$")
# Tên cũ của bộ quiz buổi (một thư mục chứa cả bộ đầu giờ lẫn cuối giờ).
_SESSION_QUIZ_DIR = normalize_name(FOLDERS["entrance_quiz"].old[0])
# So sau khi bỏ dấu ngăn cách: dau_gio, Dau-Gio và DauGio là một.
_SESSION_QUIZ_MARKS = {"daugio": "entrance_quiz", "cuoigio": "exit_quiz"}


class LegacyLayoutError(RuntimeError):
    """Môn còn thư mục tên cũ, phải chuyển đổi trước khi sinh tiếp."""


@dataclass(frozen=True)
class Move:
    source: Path
    target: Path


@dataclass
class MigrationPlan:
    moves: list[Move] = field(default_factory=list)
    conflicts: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


def _subdirs(parent: Path, pattern: re.Pattern | None = None) -> list[Path]:
    return sorted(p for p in parent.iterdir()
                  if p.is_dir() and (pattern is None or pattern.match(normalize_name(p.name))))


def _is_old_lesson_quiz(name: str) -> bool:
    """`Câu hỏi Quizz` là tên cũ hơn của quiz lesson; chỉ tính khi nằm trong một lesson."""
    return normalize_name(name) == normalize_name(FOLDERS["practice_quiz"].old[0])


def _retired_dirs(root: Path) -> list[tuple[Path, bool]]:
    """(thư mục tên cũ, có nằm trong lesson không) của một môn; `root` ở dạng đường dẫn dài."""
    if not root.is_dir():
        return []
    found = []
    for session in _subdirs(root, _SESSION_RE):
        found += [(d, False) for d in _subdirs(session) if is_retired_name(d.name)]
        for lesson in _subdirs(session, _LESSON_RE):
            found += [(d, True) for d in _subdirs(lesson)
                      if is_retired_name(d.name) or _is_old_lesson_quiz(d.name)]
    return found


def find_retired_folders(course_dir: Path) -> list[Path]:
    root = to_long_path(course_dir)
    return [Path(course_dir) / folder.relative_to(root) for folder, _ in _retired_dirs(root)]


def _split_name(name: str) -> tuple[str, str]:
    """(tên gốc, đuôi); tệp đánh dấu `<gốc>.needs_review.json` giữ nguyên hậu tố để đi theo tệp gốc."""
    if name.casefold().endswith(NEEDS_REVIEW_SUFFIX):
        return name[:-len(NEEDS_REVIEW_SUFFIX)], NEEDS_REVIEW_SUFFIX
    stem, ext = os.path.splitext(name)
    return stem, ext


def _renamed(kind: str, name: str) -> str:
    """Tên mới của một tệp trong thư mục loại `kind`; tệp không thuộc quy tắc nào giữ tên."""
    stem, suffix = _split_name(name)
    if kind in _SESSION_QUIZ_MARKS.values():
        new = file_name(kind, "x")[:-2]
    else:
        match = _LESSON_EXCEL_RE.match(stem.casefold())
        if kind != "lesson_quiz" or not match or suffix.casefold() not in (".xlsx", NEEDS_REVIEW_SUFFIX):
            return name
        session, lesson = match.groups()
        new = os.path.splitext(file_name(kind, "xlsx", f"Session {session}", f"Lesson {lesson}"))[0]
    return new + suffix.lower()


def _target_of(folder: Path, inner: Path, in_lesson: bool) -> tuple[Path, str]:
    """Đích của tệp `folder / inner` và lời ghi chú (rỗng nếu không cần)."""
    owner, name = folder.parent, inner.name
    if normalize_name(folder.name) == _SESSION_QUIZ_DIR:
        kinds = [k for mark, k in _SESSION_QUIZ_MARKS.items() if mark in re.sub(r"[\s_.-]+", "", name.casefold())]
        # Tệp khóa của Excel (~$) và tệp trong thư mục con không phải bộ quiz.
        if len(kinds) != 1 or len(inner.parts) > 1 or name.startswith("~$"):
            target = owner / LEGACY_DIR / folder.name / inner
            return target, f"Không rõ đầu giờ hay cuối giờ, chuyển vào {LEGACY_DIR}/: {folder.name}/{inner.as_posix()}"
        return owner / folder_name(kinds[0]) / _renamed(kinds[0], name), ""
    kind = "lesson_quiz" if in_lesson and _is_old_lesson_quiz(folder.name) else kind_of_folder(folder.name)
    return owner / folder_name(kind) / inner.parent / _renamed(kind, name), ""


def _walk(folder: Path) -> tuple[list[Path], list[Path]]:
    """(tệp, thư mục gồm cả `folder`); thư mục con đứng trước thư mục cha."""
    files, dirs = [], []
    for current, _, names in os.walk(folder, topdown=False):
        files += [Path(current) / n for n in sorted(names)]
        dirs.append(Path(current))
    return files, dirs


def _conflicts(root: Path, pairs: list[tuple[Path, Path]]) -> list[str]:
    """Những lý do khiến không thể chuyển `pairs` mà không đè hoặc mất tệp; đường dẫn tương đối với `root`."""
    found, sources_by_target = [], {}
    for source, target in pairs:
        sources_by_target.setdefault(str(target).casefold(), []).append((source, target))
    for group in sources_by_target.values():
        target = group[0][1]
        label = target.relative_to(root).as_posix()
        sources = ", ".join(s.relative_to(root).as_posix() for s, _ in group)
        blocker = next((p for p in target.parents
                        if p != root and (p.is_file() or str(p).casefold() in sources_by_target)), None)
        missing = [s for s, _ in group if not os.path.lexists(s)]
        if missing:
            found.append(f"Không còn tệp nguồn: {missing[0].relative_to(root).as_posix()}")
        elif os.path.lexists(target):
            found.append(f"Đã có tệp ở đích {label}, không ghi đè bằng: {sources}")
        elif len(group) > 1:
            found.append(f"Nhiều tệp cùng chuyển tới {label}: {sources}")
        elif blocker:
            found.append(f"Có tệp chắn chỗ thư mục {blocker.relative_to(root).as_posix()}, không chuyển được: {sources}")
    return found


def plan_migration(course_dir: Path) -> MigrationPlan:
    """Danh sách việc sẽ làm; không thay đổi gì trên đĩa."""
    course_dir, root = Path(course_dir), to_long_path(course_dir)
    plan, pairs = MigrationPlan(), []
    for folder, in_lesson in _retired_dirs(root):
        for source in _walk(folder)[0]:
            target, note = _target_of(folder, source.relative_to(folder), in_lesson)
            pairs.append((source, target))
            if note:
                plan.notes.append(f"{folder.parent.relative_to(root).as_posix()}: {note}")
    plan.moves = [Move(course_dir / s.relative_to(root), course_dir / t.relative_to(root)) for s, t in pairs]
    plan.conflicts = _conflicts(root, pairs)
    return plan


def _read_journal(path: Path) -> dict:
    if not path.is_file():
        return {"moves": [], "created_dirs": [], "removed_dirs": []}
    return json.loads(path.read_text(encoding="utf-8"))


def _write_journal(path: Path, journal: dict) -> None:
    temp = path.with_name(path.name + ".tmp")
    temp.write_text(json.dumps(journal, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(temp, path)


def apply_migration(course_dir: Path, plan: MigrationPlan) -> Path:
    """Đổi tên từng tệp theo kế hoạch rồi xóa thư mục cũ đã rỗng; trả tệp nhật ký.

    Nhật ký được ghi trước mỗi thay đổi và nối tiếp nhật ký đang có, nên dừng giữa
    chừng hay chạy nhiều lần vẫn hoàn tác được.
    """
    course_dir, root = Path(course_dir), to_long_path(course_dir)
    journal_path = root / JOURNAL_NAME
    pairs = [(root / m.source.relative_to(course_dir), root / m.target.relative_to(course_dir))
             for m in plan.moves]
    # Kiểm lại trên đĩa: kế hoạch có thể đã cũ so với lúc lập.
    conflicts = plan.conflicts or _conflicts(root, pairs)
    if conflicts:
        raise LayoutError("Không chuyển đổi vì có xung đột:\n" + "\n".join(conflicts))
    retired = _retired_dirs(root)
    if not pairs and not retired:
        return course_dir / JOURNAL_NAME

    journal = _read_journal(journal_path)

    def record(key: str, value) -> None:
        journal[key].append(value)
        _write_journal(journal_path, journal)

    for source, target in pairs:
        for parent in reversed(target.relative_to(root).parents[:-1]):
            if not (root / parent).is_dir():
                record("created_dirs", parent.as_posix())
                (root / parent).mkdir()
        record("moves", [source.relative_to(root).as_posix(), target.relative_to(root).as_posix()])
        if os.path.lexists(target):  # Path.rename ghi đè trên POSIX
            raise LayoutError(f"Đã có tệp ở đích, dừng lại: {target.relative_to(root).as_posix()}")
        source.rename(target)

    for folder, _ in retired:
        for directory in _walk(folder)[1]:
            if not any(directory.iterdir()):
                record("removed_dirs", directory.relative_to(root).as_posix())
                directory.rmdir()
    return course_dir / JOURNAL_NAME


def undo_migration(course_dir: Path) -> int:
    """Trả mọi tệp trong nhật ký về chỗ cũ; trả số tệp đã chuyển về.

    Kiểm hết trước khi làm: có tệp nào sẽ bị đè thì không đổi gì cả. Tệp không còn trên đĩa thì báo và bỏ qua, các tệp
    khác vẫn được trả về; nhật ký giữ lại phần của tệp thiếu để chạy lại được sau khi khôi phục tệp.
    """
    root = to_long_path(course_dir)
    journal_path = root / JOURNAL_NAME
    if not journal_path.is_file():
        raise LayoutError(f"Không có nhật ký {JOURNAL_NAME} trong {course_dir}, không có gì để hoàn tác.")
    journal = _read_journal(journal_path)

    # Chạy thử theo thứ tự ngược trên trạng thái giả lập (một tệp có thể đã chuyển qua nhiều đợt).
    state: dict[str, bool] = {}

    def present(rel: str) -> bool:
        return state.get(rel, os.path.lexists(root / rel))

    todo, problems, missing = [], [], []
    for source, target in reversed(journal["moves"]):
        has_source, has_target = present(source), present(target)
        if has_target and not has_source:
            todo.append((source, target))
            state[source], state[target] = True, False
        elif has_source and has_target:
            problems.append(f"Cả {source} và {target} đều đang có, không ghi đè.")
        elif not has_source:
            missing.append([source, target])
        # Còn lại: đã ghi nhật ký nhưng chưa kịp đổi tên, không phải làm gì.
    folders = {Path(rel) for rel in journal["removed_dirs"]}
    folders |= {parent for source, _ in todo for parent in Path(source).parents}
    problems += [f"Có tệp chắn chỗ thư mục {f.as_posix()}." for f in sorted(folders) if (root / f).is_file()]
    if problems:
        raise LayoutError("Không hoàn tác vì có xung đột:\n" + "\n".join(problems))

    for rel in reversed(journal["removed_dirs"]):
        (root / rel).mkdir(parents=True, exist_ok=True)
    for source, target in todo:
        (root / source).parent.mkdir(parents=True, exist_ok=True)
        (root / target).rename(root / source)
    for rel in reversed(journal["created_dirs"]):
        directory = root / rel
        if directory.is_dir() and not any(directory.iterdir()):
            directory.rmdir()
    if missing:
        for _, target in missing:
            print(f"Cảnh báo: không còn tệp {target}, bỏ qua.")
        print(f"{len(missing)} tệp không còn trên đĩa nên không trả về được. Nhật ký {JOURNAL_NAME} được giữ cho các tệp này: "
              "khôi phục tệp về đúng chỗ rồi chạy lại --undo, hoặc xóa nhật ký nếu không cần nữa.")
        created = [rel for rel in journal["created_dirs"] if any(Path(rel) in Path(t).parents for _, t in missing)]
        _write_journal(journal_path, {"moves": missing[::-1], "created_dirs": created, "removed_dirs": []})
    else:
        journal_path.unlink()
    return len(todo)


def ensure_ks26_layout(course_dir: Path) -> None:
    """Dừng nếu môn còn thư mục tên cũ: sinh tiếp sẽ tạo song song hai bộ tên."""
    retired = find_retired_folders(course_dir)
    if not retired:
        return
    shown = [f"  - {p.relative_to(course_dir).as_posix()}" for p in retired[:10]]
    if len(retired) > 10:
        shown.append(f"  - ... và {len(retired) - 10} thư mục khác")
    command = f'python scripts/migrate_course_to_ks26.py "{course_dir}"'
    raise LegacyLayoutError(
        f"Môn còn {len(retired)} thư mục dùng tên cũ:\n" + "\n".join(shown)
        + f"\nXem trước việc chuyển đổi: {command}\nThực hiện: {command} --apply (hoàn tác bằng --undo)")
