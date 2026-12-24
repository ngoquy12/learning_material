"""Trạng thái nhiệm vụ: chạy cổng kiểm chứng trên đích của từng nhiệm vụ và lưu ảnh chụp (spec 4.3)."""
from __future__ import annotations

import json
import os
import re
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Literal, get_args

from core.existing_content import holds_only_skeletons, is_placeholder
from core.harness import reviews
from core.harness.briefing import review_facts
from core.harness.course_spec import CourseSpec, load_spec
from core.harness.options import VerifyOptions
from core.harness.planner import Task, build_tasks
from core.harness.verify import verify_path

Status = Literal["missing", "failed", "blocked_tool", "done", "needs_review", "review_failed", "needs_person"]
EXIT_UNSUPPORTED = 4  # mọi việc được giao đã xong nhưng môn còn buổi chưa hỗ trợ

STATE_ROOT = Path(__file__).resolve().parents[2] / "storage" / "harness"
_STATUSES = set(get_args(Status))
_LESSON_TASK_RE = re.compile(r"^(s\d+)/(l\d+)/")
_RUNTIME_GATES = {"exercise", "slide_html"}


@dataclass
class TaskState:
    id: str
    kind: str
    status: Status
    target: str
    target_hint: str
    wave: int
    depends_on: list[str] = field(default_factory=list)
    errors: int = 0
    warnings: int = 0
    first_error: str = ""
    checked_at: str = ""
    skill: str = ""
    allowed: list[str] = field(default_factory=list)
    forbidden: list[str] = field(default_factory=list)
    session_index: int = 0
    lesson_index: int | None = None


@dataclass
class StateSnapshot:
    course_id: str
    spec_path: str
    updated_at: str
    runtime: bool
    tasks: dict[str, TaskState] = field(default_factory=dict)
    unsupported: list[str] = field(default_factory=list)
    from_pm: bool = False

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False, indent=2)

    @classmethod
    def from_json(cls, text: str) -> "StateSnapshot":
        data = json.loads(text)
        raw = data["tasks"]
        if not isinstance(raw, dict):
            raise ValueError("tasks phải là dict")
        tasks = {}
        for k, v in raw.items():
            if (not isinstance(v, dict) or v.get("status") not in _STATUSES
                    or not isinstance(v.get("depends_on", []), list)):
                raise ValueError(f"nhiệm vụ {k} không hợp lệ")
            tasks[k] = TaskState(**v)
        return cls(course_id=data["course_id"], spec_path=data["spec_path"],
                   updated_at=data["updated_at"], runtime=data["runtime"], tasks=tasks,
                   unsupported=list(data.get("unsupported", [])), from_pm=bool(data.get("from_pm", False)))


def state_path(course_id: str) -> Path:
    return STATE_ROOT / course_id / "state.json"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _is_empty(target: Path) -> bool:
    """Chưa có nội dung: rỗng, hoặc chỉ là tệp khung do bước dựng thư mục tạo ra."""
    if target.is_dir():
        return not any(target.iterdir()) or holds_only_skeletons(target)
    return target.stat().st_size == 0 or is_placeholder(target)


def _check(task, runtime: bool, verify: Callable) -> dict:
    target = task.target
    if target is None or not target.exists() or _is_empty(target):
        return {"status": "missing"}
    if task.gate is None:
        return {"status": "done"}
    opts = VerifyOptions(kind=task.gate, runtime=runtime and task.gate in _RUNTIME_GATES)
    try:
        report = verify(target, opts)
    except Exception as exc:  # noqa: BLE001 - lỗi của cổng thành `failed`, không dừng cả lần quét
        return {"status": "failed", "errors": 1, "first_error": f"Lỗi khi kiểm chứng: {exc}"}
    findings = [f for r in report.results for f in r.findings]
    errors = [f for f in findings if f.severity == "error"]
    status = {0: "done", 1: "failed", 2: "blocked_tool"}.get(report.exit_code, "failed")
    return {"status": status, "errors": len(errors),
            "warnings": sum(1 for f in findings if f.severity == "warning"),
            "first_error": errors[0].message if errors else
            "; ".join(r.skipped_reason for r in report.results if r.skipped_reason)
            if status == "blocked_tool" else ""}


def gate_status(task: Task) -> dict:
    """Chỉ kết quả cổng của một việc, chưa xét kết quả soát."""
    return _check(task, False, verify_path)


def review_marks(spec: CourseSpec, task: Task, by_id: dict[str, Task]) -> dict:
    """Dấu của mọi thứ mà một lần soát dựa vào."""
    return {"target": reviews.fingerprint(task.target),
            "depends_on": {d: reviews.fingerprint(by_id[d].target) for d in task.depends_on},
            "pm": reviews.text_digest(review_facts(spec, task))}


def _unsupported(spec: CourseSpec, tasks: list[Task]) -> list[str]:
    """Buổi của môn tạo từ PM mà chưa có việc nào được giao."""
    covered = {t.session_index for t in tasks}
    out = []
    for i, s in enumerate(spec.sessions):
        name = f"{s.id or s.folder} ({s.kind}) {s.title}".rstrip()
        if i not in covered:
            out.append(name + (": chưa có lesson trong đặc tả" if s.kind == "theory" else ""))
        elif s.kind == "combined":
            out.append(f"{name}: phần thực hành")
    return out


def compute_status(spec_path: Path, runtime: bool = False, verify=verify_path, only: set[str] | None = None) -> StateSnapshot:
    """Chỉ đọc đặc tả và đích; không ghi báo cáo vào thư mục môn (verify_path không ghi tệp)."""
    spec_path = Path(spec_path)
    spec = load_spec(spec_path)
    tasks: dict[str, TaskState] = {}
    planned = build_tasks(spec, spec_path.parent)
    by_id = {t.id: t for t in planned}
    for task in planned:
        if only is not None and task.id not in only:
            continue
        res = _check(task, runtime, verify)
        if spec.pm:
            status, reason = reviews.review_status(
                reviews.load_history(spec_path.parent, task.id), res["status"],
                review_marks(spec, task, by_id) if res["status"] == "done" else {})
            res = {**res, "status": status, "first_error": reason or res.get("first_error", "")}
        tasks[task.id] = TaskState(
            id=task.id, kind=task.kind, status=res["status"],
            target=str(task.target) if task.target else "", target_hint=task.target_hint,
            wave=task.wave, depends_on=list(task.depends_on),
            errors=res.get("errors", 0), warnings=res.get("warnings", 0),
            first_error=res.get("first_error", ""), checked_at=_now(),
            skill=task.skill, allowed=list(task.allowed), forbidden=list(task.forbidden),
            session_index=task.session_index, lesson_index=task.lesson_index)
    return StateSnapshot(course_id=spec.course_id, spec_path=str(spec_path),
                         updated_at=_now(), runtime=runtime, tasks=tasks,
                         unsupported=_unsupported(spec, planned) if spec.pm else [], from_pm=bool(spec.pm))


def save_state(snap: StateSnapshot) -> Path:
    path = state_path(snap.course_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")  # nhiều agent có thể chạy `next` cùng lúc
    tmp.write_text(snap.to_json(), encoding="utf-8")
    for attempt in range(5):
        try:
            os.replace(tmp, path)
            return path
        except PermissionError:  # Windows: tiến trình khác đang mở tệp
            if attempt == 4:
                tmp.unlink(missing_ok=True)
                raise
            time.sleep(0.1)
    return path


def load_state(course_id: str) -> StateSnapshot | None:
    try:
        return StateSnapshot.from_json(state_path(course_id).read_text(encoding="utf-8"))
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None


def _by_lesson(task: TaskState) -> tuple:
    """Buổi, rồi lesson, rồi đợt; việc cấp buổi đứng sau mọi lesson của buổi."""
    match = _LESSON_TASK_RE.match(task.id)
    return (match.group(1), match.group(2)) if match else (task.id.split("/")[0], "~")


def ready_tasks(snap: StateSnapshot) -> list[TaskState]:
    ready = [t for t in snap.tasks.values() if t.status not in ("done", "needs_person")
             and all(d in snap.tasks and snap.tasks[d].status == "done" for d in t.depends_on)]
    if snap.from_pm:  # làm trọn một lesson rồi mới sang lesson sau
        return sorted(ready, key=lambda t: (*_by_lesson(t), t.wave, t.id))
    return sorted(ready, key=lambda t: (t.wave, t.id))


def status_exit_code(snap: StateSnapshot) -> int:
    statuses = {t.status for t in snap.tasks.values()}
    if statuses & {"failed", "review_failed"}:
        return 1
    if statuses & {"missing", "needs_review", "needs_person"}:
        return 3
    if "blocked_tool" in statuses:
        return 2
    return EXIT_UNSUPPORTED if snap.unsupported else 0
