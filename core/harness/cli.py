"""CLI `python -m core.harness`: verify, init, plan, status, next (spec 4.4)."""
from __future__ import annotations

import argparse
import contextlib
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from dataclasses import replace
from pathlib import Path

from core.harness import reviews
from core.harness import state as st
from core.harness.briefing import brief
from core.harness.course_spec import SpecError, load_spec, missing_titles
from core.harness.gates import GATES
from core.harness.options import VerifyOptions
from core.harness.pm_spec import PmError, init_from_pm
from core.harness.planner import PlanError, build_tasks
from core.harness.quiz_export import QuizExportError, export_quiz
from core.harness.report_io import default_report_dir, is_inside, write_report
from core.harness.spec_init import write_spec
from core.harness.verify import _summary, verify_path

_STATUS_ORDER = ("done", "missing", "failed", "blocked_tool")
_REVIEW_STATUSES = ("needs_review", "review_failed", "needs_person")
_ACTIONS = {"missing": "write", "needs_review": "review"}  # còn lại là "fix"
_ACTION_LABELS = {"write": "viết", "fix": "sửa", "review": "soát (người soát phải khác người viết)"}
_RUNTIME_GATES = {"exercise", "slide_html", "mini_project"}
_EXISTENCE_NOTE = "Cổng tồn tại: đạt khi tệp đích tồn tại và không rỗng; không có lệnh verify riêng"


class _UserError(Exception):
    """Lỗi do đầu vào của người dùng: in thông báo ra stderr, mã 1, không traceback."""

    def __init__(self, messages: list[str]):
        super().__init__("; ".join(messages))
        self.messages = messages


def _positive_int(text: str) -> int:
    try:
        value = int(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"phải là số nguyên: {text}") from None
    if value < 1:
        raise argparse.ArgumentTypeError(f"phải >= 1: {text}")
    return value


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m core.harness")
    sub = parser.add_subparsers(dest="command", required=True)

    v = sub.add_parser("verify", help="kiểm chứng học liệu")
    v.add_argument("path")
    v.add_argument("--kind", choices=sorted(GATES),
                   help="ép loại cho một tệp hoặc thư mục một tài nguyên; với thư mục môn: chỉ chạy tài nguyên loại này")
    v.add_argument("--runtime", action="store_true")
    v.add_argument("--render", action="store_true")
    v.add_argument("--json", action="store_true")
    v.add_argument("--report-dir")

    i = sub.add_parser("init", help="dựng course_spec.yaml từ PM (--pm) hoặc từ thư mục môn đã có")
    i.add_argument("course_dir", nargs="?", help="thư mục môn")
    i.add_argument("--force", action="store_true", help="ghi đè course_spec.yaml đã có (chỉ khi dựng từ thư mục)")
    i.add_argument("--pm", help="tệp PM (.xlsx hoặc .json)")
    i.add_argument("--sheet", help="sheet của môn trong tệp PM có nhiều sheet")
    i.add_argument("--course-dir", dest="course_dir_opt", help="thư mục môn; mặc định output/pms/<tên PM>")
    i.add_argument("--update", action="store_true", help="cập nhật đặc tả đang có theo PM, giữ phần người đã thêm")

    p = sub.add_parser("plan", help="in nhiệm vụ theo đợt, không chạy cổng")
    p.add_argument("spec")
    p.add_argument("--json", action="store_true")

    s = sub.add_parser("status", help="chạy cổng, ghi state.json, in bảng trạng thái")
    s.add_argument("spec")
    s.add_argument("--runtime", action="store_true")
    s.add_argument("--json", action="store_true")

    n = sub.add_parser("next", help="in nhiệm vụ sẵn sàng")
    n.add_argument("spec")
    n.add_argument("--limit", type=_positive_int)
    n.add_argument("--only", help="chỉ các việc có mã bắt đầu bằng tiền tố này, vd. s02/l01")
    n.add_argument("--json", action="store_true")
    n.add_argument("--cached", action="store_true",
                   help="dùng lại state.json nếu còn mới (đặc tả chưa sửa sau lần tính trước)")

    r = sub.add_parser("review", help="ghi kết quả soát nội dung của một việc (đặc tả tạo từ PM)")
    r.add_argument("spec")
    r.add_argument("task_id", help="mã việc do `next` in ra, vd. s02/l01/reading")
    r.add_argument("--result", choices=reviews.RESULTS, required=True)
    r.add_argument("--by", required=True, help="ai soát; phải khác người viết")
    r.add_argument("--note", default="", help="lý do; bắt buộc khi khác pass")

    q = sub.add_parser("export-quiz", help="ghi md và xlsx (mẫu LMS) từ quiz.json trong thư mục quiz")
    q.add_argument("quiz_json")
    q.add_argument("--balance", action="store_true", help="dàn đều vị trí đáp án đúng, ghi lại cả tệp json")
    return parser


# ---------------------------------------------------------------- verify

def _cmd_verify(args) -> int:
    target = Path(args.path)
    if not target.exists():
        print(f"Không tìm thấy đường dẫn: {target}", file=sys.stderr)
        return 1
    if args.report_dir:
        report_dir = Path(args.report_dir)
        if is_inside(report_dir, target):
            print(f"Thư mục báo cáo {report_dir} nằm bên trong đích kiểm chứng {target}; "
                  "chọn --report-dir ở ngoài", file=sys.stderr)
            return 1
    else:
        try:
            report_dir = default_report_dir(target)
        except ValueError as exc:
            print(str(exc), file=sys.stderr)
            return 1
    opts = VerifyOptions(runtime=args.runtime, render=args.render, kind=args.kind)
    # Một số module được nạp khi chạy cổng (vd. core/llm.py) in ra stdout lúc import:
    # dồn sang stderr để stdout chỉ còn kết quả (JSON thuần với --json).
    with contextlib.redirect_stdout(sys.stderr):
        report = verify_path(target, opts)
    report_dir = write_report(report, report_dir)
    print(report.to_json() if args.json else _summary(report, report_dir))
    return report.exit_code


# ---------------------------------------------------------------- init / plan

def _cmd_init_pm(args, course_dir: str | None) -> int:
    if args.force:
        raise _UserError(["--force không dùng cùng --pm: dùng --update để cập nhật mà vẫn giữ phần người đã thêm"])
    try:
        # Bộ đọc PM có thể in cảnh báo của thư viện: dồn sang stderr.
        with contextlib.redirect_stdout(sys.stderr):
            result = init_from_pm(Path(args.pm), Path(course_dir) if course_dir else None, args.sheet, args.update)
    except PmError as exc:
        raise _UserError(exc.messages) from exc
    except OSError as exc:
        raise _UserError([f"Không ghi được đặc tả: {exc}"]) from exc
    if result.sheet:
        print(f"Đã đọc sheet: {result.sheet}")
    kinds = Counter(s.get("kind", "theory") for s in result.sessions)
    print(f"{len(result.sessions)} buổi: " + ", ".join(f"{n} {k}" for k, n in kinds.items()))
    pending = bool(result.changes) and not result.written
    if result.changes:
        print("PM khác đặc tả (chưa ghi; thêm --update để cập nhật):" if pending else "Đã cập nhật theo PM:")
        for line in result.changes:
            print(f"  - {line}")
    if result.removed:
        print("Không còn trong PM (vẫn giữ trong đặc tả và trên đĩa; muốn bỏ thì xóa bằng tay):")
        for line in result.removed:
            print(f"  - {line}")
    if result.questions:
        print("Cần người dùng trả lời:")
        for line in result.questions:
            print(f"  - {line}")
    for line in result.warnings:
        print(f"Cảnh báo: {line}")
    if not pending:
        titles = missing_titles(_load(result.path), result.path.parent)
        if titles:
            print(f"Cần điền title_en (tên tiếng Anh để đặt thư mục) cho {len(titles)} mục: {', '.join(titles)}")
    print(f"Đặc tả: {result.path}" if result.written or not result.changes else f"Đặc tả giữ nguyên: {result.path}")
    return 1 if pending else 0


def _cmd_init(args) -> int:
    if args.course_dir and args.course_dir_opt:
        raise _UserError(["Chỉ ghi thư mục môn một lần"])
    course_dir = args.course_dir or args.course_dir_opt
    if args.pm:
        return _cmd_init_pm(args, course_dir)
    if not course_dir or args.sheet or args.update:
        raise _UserError(["Cần --pm <tệp PM>, hoặc thư mục môn đã có để dựng đặc tả từ thư mục"])
    try:
        path = write_spec(Path(course_dir), force=args.force)
    except (OSError, ValueError) as exc:  # FileExistsError, NotADirectoryError là OSError
        raise _UserError([str(exc)]) from exc
    print(f"Đã ghi đặc tả nháp: {path}")
    return 0


def _load(spec_path: Path):
    try:
        return load_spec(spec_path)
    except SpecError as exc:
        raise _UserError([f"Đặc tả không hợp lệ: {spec_path}", *exc.messages]) from exc


def _cmd_plan(args) -> int:
    spec_path = Path(args.spec)
    spec = _load(spec_path)
    course_dir = spec_path.parent.resolve()
    try:
        tasks = build_tasks(spec, course_dir)
    except PlanError as exc:
        raise _UserError([str(exc)]) from exc
    rows = [{
        "id": t.id, "kind": t.kind, "gate": t.gate, "skill": t.skill, "wave": t.wave,
        "depends_on": list(t.depends_on),
        "target": str(t.target) if t.target else str(course_dir / t.target_hint),
        "exists": t.target is not None,
    } for t in tasks]
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return 0
    for r in rows:
        deps = f"  ← {', '.join(r['depends_on'])}" if r["depends_on"] else ""
        print(f"[{r['wave']}] {r['id']}  {r['kind']}  {r['target']}{deps}")
    print(f"Tổng: {len(rows)} nhiệm vụ, {max((r['wave'] for r in rows), default=0)} đợt")
    return 0


# ---------------------------------------------------------------- status / next

def _compute(spec_path: Path, runtime: bool) -> st.StateSnapshot:
    try:
        # Một số module được nạp khi chạy cổng in ra stdout lúc import: dồn sang stderr.
        with contextlib.redirect_stdout(sys.stderr):
            snap = st.compute_status(spec_path, runtime=runtime, verify=st.verify_path)
    except SpecError as exc:
        raise _UserError([f"Đặc tả không hợp lệ: {spec_path}", *exc.messages]) from exc
    except PlanError as exc:
        raise _UserError([str(exc)]) from exc
    except OSError as exc:
        raise _UserError([f"Không đọc được thư mục môn: {exc}"]) from exc
    try:
        st.save_state(snap)
    except OSError as exc:  # vd. không ghi được storage/harness/<course_id>/
        raise _UserError([f"Không ghi được tệp trạng thái: {exc}"]) from exc
    return snap


def _target_of(t: st.TaskState, course_dir: Path) -> str:
    return t.target or str(course_dir / t.target_hint)


def _counts(snap: st.StateSnapshot) -> dict[str, int]:
    c = Counter(t.status for t in snap.tasks.values())
    return {k: c.get(k, 0) for k in _STATUS_ORDER} | {k: c[k] for k in _REVIEW_STATUSES if c.get(k)}


def _print_unsupported(snap: st.StateSnapshot) -> None:
    if snap.unsupported:
        print("Chưa hỗ trợ (chưa giao tự động, môn chưa hoàn thành):")
        for line in snap.unsupported:
            print(f"  - {line}")


def _cmd_status(args) -> int:
    spec_path = Path(args.spec)
    snap = _compute(spec_path, args.runtime)
    code = st.status_exit_code(snap)
    path = st.state_path(snap.course_id)
    counts = _counts(snap)
    if args.json:
        data = json.loads(snap.to_json())
        print(json.dumps({"counts": counts, "exit_code": code, "state_path": str(path), **data},
                         ensure_ascii=False, indent=2))
        return code
    course_dir = spec_path.parent.resolve()
    print(f"Tổng {len(snap.tasks)} nhiệm vụ  " + "  ".join(f"{k}: {v}" for k, v in counts.items()))
    for t in sorted(snap.tasks.values(), key=lambda t: (t.wave, t.id)):
        if t.status != "done":
            line = f"[{t.status}] {t.id}  {_target_of(t, course_dir)}"
            print(f"{line}  {t.first_error}" if t.first_error else line)
    _print_unsupported(snap)
    print(f"Trạng thái tính lúc {snap.updated_at}")
    print(f"Trạng thái: {path}")
    return code


def _is_stale(snap: st.StateSnapshot | None, spec, spec_path: Path) -> bool:
    if snap is None or snap.course_id != spec.course_id:
        return True
    if Path(snap.spec_path).resolve() != spec_path.resolve():
        return True
    try:
        updated = datetime.fromisoformat(snap.updated_at)
        if updated.tzinfo is None:
            updated = updated.replace(tzinfo=timezone.utc)
        mtime = datetime.fromtimestamp(spec_path.stat().st_mtime, tz=timezone.utc)
    except (ValueError, OSError):
        return True
    # updated_at chỉ chính xác tới giây: so ở cùng độ chính xác.
    return mtime.replace(microsecond=0) > updated


_RENAME_NOTE = "Đích là mẫu chưa có tệp/thư mục thật: đổi đường dẫn sau khi tạo"


def _is_pattern_missing(t: st.TaskState) -> bool:
    return not t.target and any(m in t.target_hint.rsplit("/", 1)[-1] for m in ("...", "*"))


def _verify_command(t: st.TaskState, target: str) -> str:
    if t.kind not in GATES:
        return ""
    cmd = f'python -m core.harness verify "{target}" --kind {t.kind}'
    return cmd + " --runtime" if t.kind in _RUNTIME_GATES else cmd


def _block(t: st.TaskState, course_dir: Path, notes: str, spec, spec_path: Path) -> dict:
    target = _target_of(t, course_dir)
    command = _verify_command(t, target)
    extra = {} if not spec.pm else {
        "action": _ACTIONS.get(t.status, "fix"), "brief": brief(spec, t),
        "review_command": f'python -m core.harness review "{spec_path}" {t.id} --result pass|fail|needs-person|reopen '
                          '--by "<người soát>" --note "<lý do>"'}
    if spec.pm:  # phạm vi ghi ở dòng của buổi áp cho mọi lesson
        session = spec.sessions[t.session_index]
        t = replace(t, allowed=[*session.allowed, *t.allowed], forbidden=[*session.forbidden, *t.forbidden])
    return {
        **extra,
        "id": t.id, "kind": t.kind, "wave": t.wave, "target": target, "status": t.status,
        "skill": f"goi_ky_nang_hoc_lieu/skills/{t.skill}/SKILL.md", "depends_on": list(t.depends_on), "notes": notes,
        "allowed": list(t.allowed), "forbidden": list(t.forbidden), "first_error": t.first_error,
        "verify_command": command,
        "verify_note": _EXISTENCE_NOTE if not command else (_RENAME_NOTE if _is_pattern_missing(t) else ""),
    }


def _print_lessons(title: str, lessons: list[dict]) -> None:
    for l in lessons:
        print(f"   {title}: {l['id']} - {l['title']}")
        if l["details"]:
            print(f"      Nội dung: {l['details']}")
        if l["expected_output"]:
            print(f"      Chuẩn đầu ra: {l['expected_output']}")
        for label, key in (("Đã học", "allowed"), ("Cấm", "forbidden")):
            if l[key]:
                print(f"      {label}: {'; '.join(l[key])}")


def _print_brief(b: dict) -> None:
    info = b["brief"]
    print(f"   Việc: {_ACTION_LABELS[b['action']]}")
    print(f"   Buổi: {info['session']}")
    for label, key in (("Nội dung cả buổi", "details"), ("Chuẩn đầu ra cả buổi", "expected_output"),
                       ("Đã học (cả buổi)", "allowed"), ("Cấm (cả buổi)", "forbidden")):
        if value := info.get(f"session_{key}"):
            print(f"      {label}: {'; '.join(value) if isinstance(value, list) else value}")
    _print_lessons("Lesson", info["lessons"])
    _print_lessons("Bài cũ", info.get("previous_lessons", []))
    for label, key in (("Lesson đã học trước đó", "learned"), ("Lesson chưa học, không dạy trước", "not_yet")):
        if info.get(key):
            print(f"   {label}: {'; '.join(info[key])}")
    print(f"   Công nghệ: {info['tech_stack'] or '(PM không ghi)'}")
    print(f"   Hồ sơ nhóm môn: {info['profile'] or '(môn này chưa có hồ sơ, bỏ qua)'}")
    print(f"   Kinh nghiệm phải đọc: {', '.join(info['experience_files'])}")


def _print_block(b: dict) -> None:
    print(f"== [{b['wave']}] {b['id']} ({b['kind']}, {b['status']})")
    if "brief" in b:
        _print_brief(b)
    print(f"   Đích: {b['target']}")
    print(f"   Skill: {b['skill']}")
    print(f"   Phụ thuộc: {', '.join(b['depends_on']) or '(không)'}")
    if b["notes"]:
        print(f"   Ghi chú môn: {b['notes']}")
    if b["allowed"] and "brief" not in b:
        print(f"   Được dạy: {', '.join(b['allowed'])}")
    if b["forbidden"] and "brief" not in b:
        print(f"   Không được dạy: {', '.join(b['forbidden'])}")
    if b["first_error"]:
        print(f"   Lỗi đầu tiên: {b['first_error']}")
    print(f"   Kiểm: {b['verify_command'] or b['verify_note']}")
    if "brief" in b:
        print(f"   Ghi kết quả soát: {b['review_command']}")


def _cmd_next(args) -> int:
    spec_path = Path(args.spec)
    spec = _load(spec_path)
    untitled = missing_titles(spec, spec_path.parent)
    if untitled:
        raise _UserError([f"Còn {len(untitled)} mục chưa có tên tiếng Anh (title_en) để đặt thư mục; điền vào {spec_path} "
                          "rồi cho người dùng xem trước khi viết:", *(f"  - {u}" for u in untitled)])
    snap = st.load_state(spec.course_id) if args.cached else None
    if snap is None or _is_stale(snap, spec, spec_path):
        snap = _compute(spec_path, runtime=False)  # luôn tĩnh; kiểm runtime dùng `status --runtime`
    course_dir = spec_path.parent.resolve()
    notes = str((course_dir / spec.notes).resolve()) if spec.notes else ""
    if spec.pm and notes and not Path(notes).is_file():
        notes = ""  # môn mới: tệp ghi chú chỉ có sau góp ý đầu tiên
    ready = [t for t in st.ready_tasks(snap) if t.id.startswith(args.only or "")]
    if args.limit:
        ready = ready[:args.limit]
    blocks = [_block(t, course_dir, notes, spec, spec_path) for t in ready]
    waiting = [t.id for t in snap.tasks.values() if t.status == "needs_person"]
    blocked = [t for t in snap.tasks.values() if args.only and t.id.startswith(args.only) and t.status != "needs_person"
               and any(snap.tasks[d].status != "done" for d in t.depends_on)]
    if args.json:
        print(json.dumps({"updated_at": snap.updated_at, "tasks": blocks,
                          **({"needs_person": waiting, "unsupported": snap.unsupported} if spec.pm else {})},
                         ensure_ascii=False, indent=2))
        return 0
    print(f"Trạng thái tính lúc {snap.updated_at}")
    for t in blocked:
        need = [d for d in t.depends_on if snap.tasks[d].status != "done"]
        print(f"Chưa tới lượt: {t.id}, chờ {', '.join(need)} được soát đạt")
    if waiting:
        print(f"Chờ người dùng quyết định: {', '.join(waiting)}")
    if not blocks:
        done = all(t.status == "done" for t in snap.tasks.values())
        _print_unsupported(snap)
        print("Mọi nhiệm vụ đã xong." if done and not snap.unsupported else
              "Các việc được giao tự động đã xong; môn còn buổi chưa hỗ trợ." if done else
              f"Không có nhiệm vụ sẵn sàng có mã bắt đầu bằng '{args.only}'." if args.only else
              "Không có nhiệm vụ sẵn sàng; chạy `status` để xem nhiệm vụ đang chờ.")
        return 0
    for b in blocks:
        _print_block(b)
    return 0


def _cmd_review(args) -> int:
    spec_path = Path(args.spec)
    spec = _load(spec_path)
    if not spec.pm:
        raise _UserError(["Lệnh review chỉ dùng cho đặc tả tạo từ PM (init --pm); môn khác chỉ xét cổng kiểm"])
    by, note = args.by.strip(), args.note.strip()
    if not by:
        raise _UserError(["--by: ghi rõ ai soát"])
    if args.result != "pass" and not note:
        raise _UserError([f"--note: bắt buộc nêu lý do khi kết quả là {args.result}"])
    try:
        by_id = {t.id: t for t in build_tasks(spec, spec_path.parent)}
        task = by_id.get(args.task_id)
        if task is None:
            raise _UserError([f"Không có việc '{args.task_id}'; xem mã việc bằng lệnh plan"])
        with contextlib.redirect_stdout(sys.stderr):
            snap = st.compute_status(spec_path, verify=st.verify_path, only={task.id, *task.depends_on})
            gate = st.gate_status(task)
        if args.result == "pass" and gate["status"] != "done":
            raise _UserError([f"Không ghi được 'pass': {task.id} chưa qua cổng kiểm ({gate['status']}) "
                              f"{gate.get('first_error', '')}".rstrip()])
        if args.result == "fail" and gate["status"] == "missing":
            raise _UserError([f"{task.id} chưa có học liệu để soát"])
        waiting = [d for d in task.depends_on if snap.tasks[d].status != "done"]
        if args.result == "pass" and waiting:
            raise _UserError([f"Không ghi được 'pass': học liệu mà {task.id} dựa vào chưa được soát đạt: {', '.join(waiting)}"])
        path = reviews.add_review(spec_path.parent, task.id, args.result, by, note, st.review_marks(spec, task, by_id))
        st.state_path(spec.course_id).unlink(missing_ok=True)  # để `next --cached` không dùng trạng thái trước khi soát
    except PlanError as exc:
        raise _UserError([str(exc)]) from exc
    except OSError as exc:
        raise _UserError([f"Không ghi được kết quả soát: {exc}"]) from exc
    print(f"Đã ghi: {task.id} {args.result} ({by}) - {path}")
    if args.result != "pass" and reviews.needs_person(reviews.load_history(spec_path.parent, task.id)):
        print("Việc này chờ người dùng quyết định; làm việc khác.")
    return 0


def _cmd_export_quiz(args) -> int:
    try:
        with contextlib.redirect_stdout(sys.stderr):
            written = export_quiz(Path(args.quiz_json), balance=args.balance)
    except QuizExportError as exc:
        raise _UserError(exc.messages) from exc
    for path in written:
        print(f"Đã ghi: {path}")
    return 0


_COMMANDS = {"verify": _cmd_verify, "init": _cmd_init, "plan": _cmd_plan,
             "status": _cmd_status, "next": _cmd_next, "review": _cmd_review,
             "export-quiz": _cmd_export_quiz}


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    args = _build_parser().parse_args(argv)
    try:
        return _COMMANDS[args.command](args)
    except _UserError as exc:
        for msg in exc.messages:
            print(msg, file=sys.stderr)
        return 1
