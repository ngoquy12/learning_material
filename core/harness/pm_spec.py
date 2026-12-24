"""Dựng và cập nhật course_spec.yaml từ PM (`init --pm`). Không gọi AI, không tạo thư mục học liệu."""
from __future__ import annotations

import copy
import os
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from core.course_layout import LayoutError, find_numbered_dir
from core.course_migration import LegacyLayoutError, ensure_ks26_layout
from core.course_titles import clean_english_title
from core.harness.course_spec import LESSON_KINDS, LESSON_RESOURCES, SpecError, load_spec
from core.harness.spec_init import SPEC_NAME

PMS_DIR = Path(__file__).resolve().parents[2] / "output" / "pms"
NOTES_NAME = "course_notes.md"
MAX_PATH = 260
_LONGEST_TAIL = "/reading_questions/reading_questions.md"
_ASSUMED_TITLE = 30  # độ dài ước tính của một tên tiếng Anh chưa đặt

_NUMBER_RE = {level: re.compile(rf"{level}\s*0*(\d+)(?:\.0+)?(?!\s*[-–—]\s*\d)\b", re.I) for level in ("session", "lesson")}
_PREFIX_RE = re.compile(r"^\s*session\s*\d+\s*[-:.–—]+\s*", re.I)
_PM_FIELDS = ("title", "details", "expected_output", "allowed", "forbidden")
_LABELS = {"kind": "loại buổi", "title": "tên", "details": "nội dung chi tiết", "expected_output": "chuẩn đầu ra",
           "allowed": "phạm vi đã học", "forbidden": "phạm vi cấm", "tech_stack": "công nghệ"}


class PmError(ValueError):
    def __init__(self, messages: list[str]):
        super().__init__("; ".join(messages))
        self.messages = messages


@dataclass
class InitResult:
    path: Path
    sheet: str
    written: bool
    sessions: list[dict]
    changes: list[str] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)
    questions: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def _scope(text: str) -> list[str]:
    return [text.strip()] if text and text.strip() else []


def _unit(raw: dict, unit_id: str, title: str) -> dict:
    details = str(raw.get("details") or "").strip()
    return {"id": unit_id, "title": title, "title_en": "",
            # Dạng khung PTIT không có cột chi tiết: bộ đọc PM chép tên lesson vào đó.
            "details": "" if details == title else details,
            "expected_output": str(raw.get("expected_output") or "").strip(),
            "allowed": _scope(raw.get("allowed_scope", "")), "forbidden": _scope(raw.get("forbidden_scope", ""))}


def _kind(session: dict) -> str:
    """Cùng thứ tự xét với pipeline: loại PM khai báo thắng tên buổi."""
    from cli.curriculum_parser import (
        is_exam_session, is_orientation_session, is_practice_session, is_project_or_hackathon_session)
    from core.session_types import declared_session_type, flow_session_type

    declared = declared_session_type(session)
    if is_exam_session(session):
        return "exam"
    if is_project_or_hackathon_session(session):
        flow = flow_session_type(session)
        text = f"{session.get('title', '')} {session.get('session_type', '')}".lower() if flow is None else ""
        if flow == "HACKATHON" or "hackathon" in text:
            return "hackathon"
        return "mini_project" if flow == "MINI_PROJECT" or "mini project" in text else "project"
    if is_orientation_session(session):
        return "orientation"
    if declared == "COMBINED" and session.get("lessons"):
        return "combined"  # buổi ghép có lesson thì vẫn cần bài đọc; không có lesson thì như buổi thực hành
    if is_practice_session(session):
        return "practice"
    return "test" if declared == "TEST" else "theory"


def _number(raw_id: str, level: str) -> int | None:
    match = _NUMBER_RE[level].match(str(raw_id).strip())
    return int(match.group(1)) if match else None


def _default_resources(kind: str, lessons: list) -> list[str]:
    return ["quiz_session"] if kind == "theory" and lessons else []


def _lesson_resources(kind: str) -> list[str] | None:
    if kind == "orientation":
        return ["reading"]
    return None if kind in LESSON_KINDS else []


def _read(pm: Path, sheet: str | None) -> tuple[dict, dict[str, str], str]:
    """(đặc tả nháp, câu hỏi về loại buổi theo id buổi, sheet đã đọc)."""
    from cli.curriculum_parser import parse_all_sessions, pm_sheet_names, type_title_conflict
    from core.session_types import declared_session_type

    try:
        used = sheet or pm_sheet_names(str(pm))[1]
        raw = parse_all_sessions(str(pm), sheet)
    except Exception as exc:  # noqa: BLE001 - tệp hỏng, bị khóa, sai định dạng: openpyxl ném nhiều loại lỗi
        raise PmError([f"Không đọc được PM {pm}: {exc}"]) from exc
    where = f" (sheet '{used}')" if used else ""
    if not raw:
        raise PmError([f"Không tìm thấy buổi nào trong PM {pm}{where}; kiểm tra lại sheet hoặc hàng tiêu đề, "
                       "chọn sheet khác bằng --sheet"])
    errors: list[str] = []
    types: dict[str, str] = {}
    sessions: list[dict] = []
    stacks: list[str] = []
    for s in raw:
        number = _number(s["session_id"], "session")
        if number is None:
            errors.append(f"Không đọc được số buổi từ '{s['session_id']}': mỗi buổi cần một số riêng, dạng 'Session 05'")
            continue
        sid = f"Session {number:02d}"
        if any(x["id"] == sid for x in sessions):
            errors.append(f"Trùng số buổi: {sid} xuất hiện hơn một lần")
            continue
        if s.get("other_titles"):
            errors.append(f"Trùng số buổi: {sid} có nhiều tên khác nhau: '{s['title']}', "
                          + ", ".join(f"'{t}'" for t in s["other_titles"]))
        kind = _kind(s)
        title = _PREFIX_RE.sub("", " ".join(str(s.get("title") or "").split()))
        out = {"id": sid, "kind": kind, **_unit(s, sid, title)}
        lessons = []
        for l in s.get("lessons", []):
            ln = _number(l["lesson_id"], "lesson")
            if ln is None:
                errors.append(f"{sid}: không đọc được số lesson từ '{l['lesson_id']}'")
                continue
            lid = f"Lesson {ln:02d}"
            if any(x["id"] == lid for x in lessons):
                errors.append(f"{sid}: trùng số lesson {lid}")
                continue
            lesson = _unit(l, lid, " ".join(str(l.get("title") or "").split()))
            if (resources := _lesson_resources(kind)) is not None:
                lesson["resources"] = resources
            lessons.append(lesson)
            stacks.append(str(l.get("tech_stack_convention") or "").strip())
        stacks.append(str(s.get("tech_stack_convention") or "").strip())
        out["resources"] = _default_resources(kind, lessons)
        out["lessons"] = lessons
        if lessons:  # hàng đầu của buổi cũng là hàng của lesson đầu: phạm vi đó là của lesson
            out["allowed"], out["forbidden"] = [], []
        sessions.append(out)
        if declared_session_type(s) is None:
            shown = "" if s.get("type_missing") else str(s.get("session_type") or "").strip()
            types[sid] = (f"{sid} ('{title}'): PM " + (f"ghi loại buổi lạ '{shown}'" if shown else "không ghi loại buổi")
                          + f"; đang tạm coi là `{kind}`. Buổi này là loại nào?")
        elif conflict := type_title_conflict(s):
            types[sid] = f"{sid}: {conflict}"
    if errors:
        raise PmError([f"PM {pm}{where} có lỗi, chưa ghi gì:", *errors])
    distinct = [x for x, _ in Counter(x for x in stacks if x).most_common()]
    if len(distinct) > 1:
        types["tech_stack"] = (f"PM ghi {len(distinct)} công nghệ khác nhau ({'; '.join(distinct[:4])}); "
                               f"đang dùng '{distinct[0]}' cho cả môn. Có đúng không?")
    return {"pm": "", "tech_stack": distinct[0] if distinct else "", "sessions": sessions}, types, used


def _compact(unit: dict) -> dict:
    """Bỏ trường rỗng cho dễ đọc; giữ `title_en` (chỗ agent phải điền) và `resources` (rỗng là có ý nghĩa)."""
    out = {k: v for k, v in unit.items() if v not in ("", [], None) or k in ("title_en", "resources")}
    if "folder" in out:
        out.pop("title_en", None) if not out.get("title_en") else None
    if "lessons" in out:
        out["lessons"] = [_compact(l) for l in out.pop("lessons")]
    return out


def _unit_id(unit: dict, level: str) -> str:
    """`id`, hoặc số đọc từ tên thư mục với đặc tả dựng từ thư mục."""
    if unit.get("id"):
        return unit["id"]
    number = _number(unit.get("folder", ""), level)
    return f"{level.capitalize()} {number:02d}" if number is not None else ""


def _show(value) -> str:
    text = "; ".join(value) if isinstance(value, list) else str(value or "")
    return f"'{text[:80]}...'" if len(text) > 80 else f"'{text}'"


def _merge_unit(old: dict, new: dict, name: str, changes: list[str], fields=_PM_FIELDS) -> None:
    """Chép trường của PM vào `old`; trường PM để trống thì giữ nội dung đang có."""
    old["id"] = new["id"]
    for key in fields:
        if new.get(key) and old.get(key) != new[key]:
            changes.append(f"{name}: {_LABELS[key]} {_show(old.get(key))} -> {_show(new[key])}")
            old[key] = new[key]


def _merge(old: dict, draft: dict, undeclared: set[str]) -> tuple[dict, list[str], list[str]]:
    """Đặc tả đang có + PM mới. Trả (đặc tả gộp, chỗ khác nhau, mục không còn trong PM)."""
    out = copy.deepcopy(old)
    changes: list[str] = []
    removed: list[str] = []
    if draft["tech_stack"] and out.get("tech_stack") != draft["tech_stack"]:
        changes.append(f"Môn: công nghệ {_show(out.get('tech_stack'))} -> {_show(draft['tech_stack'])}")
        out["tech_stack"] = draft["tech_stack"]
    sessions = out["sessions"]
    dep_ids = {id(s): [_unit_id(sessions[i], "session") for i in s["depends_on_sessions"]]
               for s in sessions if s.get("depends_on_sessions")}
    by_id = {_unit_id(s, "session"): s for s in sessions}
    for new in draft["sessions"]:
        sid = new["id"]
        cur = by_id.get(sid)
        if cur is None:
            changes.append(f"{sid}: buổi mới '{new['title']}'")
            sessions.append(copy.deepcopy(new))
            continue
        old_kind, old_lessons = cur.get("kind", "theory"), cur.get("lessons") or []
        untouched = (cur.get("resources") or []) == _default_resources(old_kind, old_lessons)
        _merge_unit(cur, new, sid, changes)
        # PM không ghi loại thì loại đang có trong đặc tả là câu trả lời của người dùng.
        if sid not in undeclared and old_kind != new["kind"]:
            changes.append(f"{sid}: loại buổi '{old_kind}' -> '{new['kind']}'")
            cur["kind"] = new["kind"]
        kind = cur.get("kind", "theory")
        lessons = cur.setdefault("lessons", [])
        known = {_unit_id(l, "lesson"): l for l in lessons}
        for lesson in new["lessons"]:
            if lesson["id"] in known:
                target = known[lesson["id"]]
                _merge_unit(target, lesson, f"{sid} / {lesson['id']}", changes)
                if kind != old_kind and target.get("resources") == _lesson_resources(old_kind):
                    target["resources"] = _lesson_resources(kind)
            else:
                changes.append(f"{sid} / {lesson['id']}: lesson mới '{lesson['title']}'")
                lessons.append({**copy.deepcopy(lesson), "resources": _lesson_resources(kind)})
        wanted = {l["id"] for l in new["lessons"]}
        removed += [f"{sid} / {i or l.get('folder', '')}" for i, l in known.items() if i not in wanted]
        lessons.sort(key=lambda l: _unit_id(l, "lesson"))
        if untouched:
            cur["resources"] = _default_resources(kind, lessons)
    wanted = {s["id"] for s in draft["sessions"]}
    removed += [i or s.get("folder", "") for i, s in by_id.items() if i not in wanted]
    sessions.sort(key=lambda s: _number(_unit_id(s, "session"), "session") or 0)
    order = {_unit_id(s, "session"): i for i, s in enumerate(sessions)}
    for s in sessions:
        if id(s) in dep_ids:
            s["depends_on_sessions"] = [order[d] for d in dep_ids[id(s)]]
    return out, changes, removed


def _questions(data: dict, types: dict[str, str]) -> list[str]:
    out = []
    if not data.get("tech_stack"):
        out.append("PM không ghi công nghệ của môn. Môn dùng công nghệ, phiên bản nào? (điền `tech_stack`)")
    out += types.values()
    missing: dict[str, list[str]] = {"nội dung chi tiết": [], "chuẩn đầu ra": [], "phạm vi (đã học, cấm)": []}
    asked = {name: 0 for name in missing}
    for s in data["sessions"]:
        kind = s.get("kind", "theory")
        if kind not in LESSON_KINDS:
            continue
        if not s.get("lessons"):
            if kind in ("theory", "orientation", "combined"):
                out.append(f"{s['id']} ('{s.get('title', '')}') chưa có lesson nào trong PM. Buổi này gồm những lesson nào?")
            continue
        for l in s["lessons"]:
            present = {"nội dung chi tiết": l.get("details"), "chuẩn đầu ra": l.get("expected_output")}
            if kind != "orientation":
                present["phạm vi (đã học, cấm)"] = l.get("allowed") or l.get("forbidden")
            for name, value in present.items():
                asked[name] += 1
                if not value:
                    missing[name].append(f"{s['id']} / {l.get('id', l.get('folder', ''))}")
    for name, where in missing.items():
        if where and len(where) == asked[name]:
            out.append(f"PM không có {name} cho lesson nào. Bạn bổ sung, hay để agent tự làm theo tên lesson và thứ tự môn?")
        elif where:
            out.append(f"Thiếu {name}: {', '.join(where)}. Bạn bổ sung vào PM, hay để agent tự làm?")
    return out


def _long_paths_enabled() -> bool:
    if os.name != "nt":
        return True
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\FileSystem") as key:
            return bool(winreg.QueryValueEx(key, "LongPathsEnabled")[0])
    except OSError:
        return False


def _path_warning(data: dict, course_dir: Path) -> list[str]:
    """Windows không bật đường dẫn dài thì tệp quá 260 ký tự không mở được: báo trước khi viết."""
    def name(unit: dict) -> int:
        return len(unit.get("folder") or "") or len(unit["id"]) + 3 + (len(clean_english_title(unit.get("title_en", ""))) or _ASSUMED_TITLE)

    longest = max((name(s) + 1 + name(l) for s in data["sessions"] for l in s.get("lessons") or []), default=0)
    total = len(str(course_dir)) + 1 + longest + len(_LONGEST_TAIL)
    if not longest or total < MAX_PATH or _long_paths_enabled():
        return []
    return [f"Đường dẫn dài nhất ước tính {total} ký tự, Windows trên máy này chỉ mở được dưới {MAX_PATH}. "
            "Đặt môn ở thư mục ngắn hơn bằng --course-dir, hoặc bật đường dẫn dài của Windows, trước khi viết."]


def _default_course_dir(pm: Path) -> Path:
    if pm.parent.parent == PMS_DIR.resolve():
        return pm.parent
    return PMS_DIR / pm.stem


def _write(path: Path, data: dict) -> None:
    out = {**data, "sessions": [_compact(s) for s in data["sessions"]]}
    tmp = path.with_name(path.name + ".tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp.write_text(yaml.safe_dump(out, allow_unicode=True, sort_keys=False, width=1000), encoding="utf-8", newline="\n")
        load_spec(tmp)  # không bao giờ thay đặc tả đang có bằng tệp không nạp được
        os.replace(tmp, path)
    except SpecError as exc:
        raise PmError(["Đặc tả dựng từ PM không hợp lệ, chưa ghi gì:", *exc.messages]) from exc
    finally:
        tmp.unlink(missing_ok=True)


def init_from_pm(pm: Path, course_dir: Path | None = None, sheet: str | None = None, update: bool = False) -> InitResult:
    pm = Path(pm).resolve()
    draft, types, used = _read(pm, sheet)
    course_dir = Path(course_dir).resolve() if course_dir else _default_course_dir(pm)
    path = course_dir / SPEC_NAME
    if course_dir.is_dir():
        try:
            ensure_ks26_layout(course_dir)
        except LegacyLayoutError as exc:
            raise PmError([str(exc)]) from exc
    pm_name = pm.relative_to(course_dir).as_posix() if pm.is_relative_to(course_dir) else pm.name
    if not path.exists():
        notes = "course_spec.md" if (course_dir / "course_spec.md").is_file() else NOTES_NAME
        data = {"course_id": course_dir.name, "pm": pm_name,
                "title": re.sub(r"^PM[_\s-]+", "", pm.stem, flags=re.I).replace("_", " ").strip() or course_dir.name,
                "tech_stack": draft["tech_stack"], "notes": notes, "sessions": draft["sessions"]}
        _write(path, data)
        return InitResult(path, used, True, data["sessions"], questions=_questions(data, types),
                          warnings=_path_warning(data, course_dir))
    try:
        load_spec(path)
    except SpecError as exc:
        raise PmError([f"Đặc tả đang có không hợp lệ, sửa trước khi đối chiếu với PM: {path}", *exc.messages]) from exc
    old = yaml.safe_load(path.read_text(encoding="utf-8"))
    undeclared = {sid for sid, text in types.items() if "đang tạm coi" in text}
    data, changes, removed = _merge(old, draft, undeclared)
    existing = {_unit_id(s, "session") for s in old["sessions"]}
    types = {k: v for k, v in types.items() if not (k in undeclared and k in existing)}
    if not old.get("pm"):
        changes.insert(0, f"Môn: gắn đặc tả với PM '{pm_name}'")
    data = {"course_id": data.pop("course_id"), "pm": pm_name, **{k: v for k, v in data.items() if k != "pm"}}
    data.setdefault("notes", NOTES_NAME)
    written = bool(update and changes)
    if written:
        path.with_name(path.name + ".bak").write_bytes(path.read_bytes())
        _write(path, data)
    return InitResult(path, used, written, data["sessions"], changes, removed, _questions(data, types),
                      _path_warning(data, course_dir))
