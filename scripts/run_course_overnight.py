"""Chạy toàn bộ tài nguyên một môn theo chính sách của docs/runbook_IT301_full_course.md, không cần agent LLM điều phối.

    python scripts/run_course_overnight.py --pm "<PM.xlsx>" --course-dir "output/pms/<môn>" [--first 1] [--last 26]
                                           [--no-runtime] [--restart]

Với mỗi session (theo thứ tự): chạy lệnh `main.py` đúng loại (lý thuyết có `--parts`, buổi khác không), kiểm bằng cổng
`core.harness`, sinh lại ĐÚNG lesson rớt cổng cấp lesson một lần (`--lesson K --force`), ghi nhật ký `run_log_<môn>.md`.
Session chỉ hoàn tất khi sau bước cuối cùng không còn phần nào của đơn vị nào hỏng hay chờ duyệt (kết quả mới nhất của từng phần, gộp từ mọi
lượt `main.py` của session) và mọi cổng đều đạt. Ngược lại, hoặc khi không xác định được, session được ghi là cần duyệt tay: không
tính là hoàn tất, không tự chạy lại, và được liệt kê ở cuối báo cáo. Cổng rớt không làm dừng. Chỉ dừng khi proxy Gemini mất quá hạn hoặc N session liên tiếp chết bằng lỗi chương trình và không
sinh tệp nào. Chạy lại cùng lệnh sẽ bỏ qua các session đã hoàn tất (trạng thái ở storage/run_state_<môn>.json).
Giữ máy không ngủ trong lúc chạy (SetThreadExecutionState). Cuối cùng gọi scripts/review_course.py.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from core.course_layout import folder_name  # noqa: E402
from core.run_results import LESSON_PARTS, covered_parts  # noqa: E402
from core.session_types import is_theory_session  # noqa: E402

PROXY_URL = "http://127.0.0.1:8045/v1/models"
LESSON_KINDS = ("reading", "reading_questions")  # rớt thì sinh lại cả lesson; quiz lesson rớt thì sửa theo câu (xem _repair_quizzes)
THEORY_PARTS = "html,quiz,practical_lab,homework,slide"


@dataclass
class Config:
    pm: str
    course_dir: str
    python: str = sys.executable
    tech_stack: str = "python/core"
    domain: str = "none"
    first: int = 1
    last: int = 26
    crash_limit: int = 5
    proxy_wait_s: int = 3600
    proxy_poll_s: int = 300
    main_timeout_s: int = 28800
    regen_timeout_s: int = 10800
    runtime_checks: bool = True
    skip: set = field(default_factory=set)
    adopt: dict = field(default_factory=dict)  # {số session: PID tiến trình main.py đang chạy sẵn, chờ nó xong rồi làm bước sau}


def _base(cfg: Config, n: int) -> List[str]:
    return [cfg.python, "main.py", "--pm", cfg.pm, "--session", f"Session {n:02d}"]


def _tail(cfg: Config) -> List[str]:
    return ["--tech-stack", cfg.tech_stack, "--domain", cfg.domain, "--approve-pm"]


def build_main_command(cfg: Config, n: int, kind: str) -> List[str]:
    cmd = _base(cfg, n)
    if kind == "theory":
        cmd += ["--parts", THEORY_PARTS]
    return cmd + _tail(cfg)


def build_regen_command(cfg: Config, n: int, lesson: int) -> List[str]:
    return _base(cfg, n) + ["--lesson", str(lesson), "--parts", "html,quiz", "--force"] + _tail(cfg)[:-1] + ["--approve-pm"]


def classify(session: dict) -> str:
    return "theory" if session.get("lessons") and is_theory_session(session) else "other"


def failing_lessons(results: Sequence[dict]) -> List[int]:
    numbers = set()
    for r in results:
        if r.get("kind") in LESSON_KINDS and any(f.get("severity") == "error" for f in r.get("findings", [])):
            m = re.search(r"Lesson\s*0*(\d+)", str(r.get("path", "")), re.I)
            if m:
                numbers.add(int(m.group(1)))
    return sorted(numbers)


def find_session_dir(course_dir: str, n: int) -> Optional[Path]:
    root = Path(course_dir)
    if not root.is_dir():
        return None
    for p in sorted(root.iterdir()):
        if p.is_dir() and re.match(rf"^Session\s*0*{n}(\D|$)", p.name):
            return p
    return None


class CrashCounter:
    def __init__(self, limit: int):
        self.limit, self.streak = limit, 0

    def record(self, crashed: bool) -> bool:
        self.streak = self.streak + 1 if crashed else 0
        return self.streak >= self.limit


def _wait_for_proxy(cfg: Config, io) -> bool:
    if io.proxy_ok():
        return True
    waited = 0
    while waited < cfg.proxy_wait_s:
        io.sleep(cfg.proxy_poll_s)
        waited += cfg.proxy_poll_s
        if io.proxy_ok():
            return True
    return False


def build_quiz_regen_command(cfg: Config, n: int, lesson: int) -> List[str]:
    """Sinh lại riêng quiz của một lesson (bài đọc trên đĩa giữ nguyên và là nguồn cho câu hỏi)."""
    return _base(cfg, n) + ["--lesson", str(lesson), "--parts", "quiz", "--force"] + _tail(cfg)


def missing_quiz_lessons(results: Sequence[dict]) -> List[int]:
    numbers = set()
    for r in results:
        if r.get("kind") == "quiz_lesson" and any("hiện có 0" in f.get("message", "") for f in r.get("findings", [])):
            m = re.search(r"Lesson\s*0*(\d+)", str(r.get("path", "")), re.I)
            if m:
                numbers.add(int(m.group(1)))
    return sorted(numbers)


def _quiz_failing(results: Sequence[dict]) -> bool:
    return any(r.get("kind") == "quiz_lesson" and any(f.get("severity") == "error" for f in r.get("findings", [])) for r in results)


def _status(results: Sequence[dict]) -> str:
    kinds: Dict[str, List[bool]] = {}
    for r in results:
        if r.get("kind") == "unknown":
            continue
        bad = (not r.get("skipped_reason")) and any(f.get("severity") == "error" for f in r.get("findings", []))
        kinds.setdefault(r.get("kind", "?"), []).append(bad)
    if not kinds:
        return "chưa có cổng"
    return ", ".join(f"{k}={'fail' if any(v) else 'pass'}" for k, v in sorted(kinds.items()))


def _failing_kinds(results: Sequence[dict]) -> List[str]:
    return sorted({r.get("kind", "?") for r in results if not r.get("skipped_reason")
                   and any(f.get("severity") == "error" for f in r.get("findings", []))})


def _parts_of(command: Sequence[str]) -> List[str]:
    """Các phần cấp lesson mà lệnh main.py này chạy; không có `--parts` là mọi phần."""
    return covered_parts(command[command.index("--parts") + 1].split(",")) if "--parts" in command else list(LESSON_PARTS)


class SessionOutcome:
    """Kết quả mới nhất của từng phần trong một session: một lượt chạy chỉ thay kết quả của đúng những phần mà nó chạy."""

    def __init__(self):
        self.open: Dict[Tuple[str, str], str] = {}  # (lesson, phần hoặc tài nguyên cấp buổi) còn hỏng, còn dở hoặc chờ duyệt
        self.unknown: Dict[Tuple[str, str], str] = {}  # (lesson, phần) mà lượt chạy cuối của phần đó không cho biết kết quả

    def record(self, lesson: str, rc: int, rows: Optional[Sequence[dict]], parts: Optional[Sequence[str]] = None) -> None:
        """
        Một lượt main.py cho `lesson` ("": cả session) chạy các phần `parts` (None: mọi phần cấp lesson).
        `rows` None: lượt đó không ghi được danh sách kết quả.
        """
        parts = list(LESSON_PARTS if parts is None else parts)
        covered, failing = set(), {}
        for r in rows or []:
            unit = re.sub(r"^.*?(\d+).*$", lambda m: f"Lesson {int(m[1]):02d}", r["lesson_id"])
            artifact, name = r["artifact"], unit or "cả buổi"
            ran = r.get("covered", parts if artifact == "session" else [artifact]) or [artifact]
            covered |= {(unit, p) for p in ran}
            bad = {p: f"{name} {p}: {s['status']}" for p, s in (r.get("parts") or {}).items() if s["needs_action"]}
            if r["needs_action"] and not bad:  # dừng vì ngoại lệ hoặc bị chặn: không phần nào của lượt này được xác nhận
                bad = dict.fromkeys(ran, f"{name} {artifact}: {r['status']}")
            failing.update({(unit, p): text for p, text in bad.items()})
        # Phần không thuộc lượt này vẫn giữ kết quả cũ; phần mà lượt này báo còn dở thì luôn tính, dù nó có chạy phần đó hay không.
        self.open = {**{k: v for k, v in self.open.items() if k not in covered}, **failing}
        self.unknown = {k: v for k, v in self.unknown.items() if k not in covered}
        if not covered or (lesson and lesson not in {unit for unit, _ in covered}) or (rc != 0 and not failing):
            for part in parts if lesson else [""]:
                self.unknown[lesson, part] = f"{f'{lesson} {part}' if lesson else 'main.py'}: không xác định được kết quả (rc={rc})"

    def problems(self) -> List[str]:
        return list(dict.fromkeys([*self.open.values(), *self.unknown.values()]))


def run_course(cfg: Config, sessions: Sequence[dict], io) -> dict:
    summary: dict = {"sessions": [], "stopped": None}
    crashes = CrashCounter(cfg.crash_limit)
    for session in sessions:
        sid = session["session_id"]
        n = int(re.search(r"(\d+)", sid).group(1))
        if not cfg.first <= n <= cfg.last or n in cfg.skip or io.is_done(n):
            continue
        if n not in cfg.adopt and not io.claim(n):  # luồng khác đã nhận session này
            continue
        kind = classify(session)
        sdir = find_session_dir(cfg.course_dir, n)
        started = datetime.now()
        if not _wait_for_proxy(cfg, io):
            summary["stopped"] = f"Proxy Gemini mất quá {cfg.proxy_wait_s // 60} phút trước {sid}"
            io.write_log(f"| {sid} | {kind} | dừng | {summary['stopped']} |")
            break
        regens: List[int] = []
        outcome = SessionOutcome()

        def regenerate(command, k: int, step: str) -> None:
            label = f"{sid}_{step}_{k}"
            cmd = command(cfg, n, k)
            code, _ = io.run(cmd, label, cfg.regen_timeout_s)
            outcome.record(f"Lesson {k:02d}", code, io.results(label), _parts_of(cmd))

        adopted = n in cfg.adopt
        if adopted:
            io.wait_pid(cfg.adopt[n])
        if kind == "theory" and sdir is not None and not adopted:  # lesson đã có nội dung từ lần chạy trước: kiểm trước khi sinh tài nguyên cấp buổi
            for ldir in sorted(p for p in sdir.iterdir() if p.is_dir() and p.name.startswith("Lesson")):
                reading = ldir / folder_name("reading") / "reading.html"
                if reading.is_file() and reading.stat().st_size > 500:
                    for k in failing_lessons(io.verify(ldir, False)):
                        if k not in regens:
                            regenerate(build_regen_command, k, "regen")
                            regens.append(k)
        if adopted:
            rc, produced = 0, True
            outcome.unknown["", ""] = "tiến trình nhận nuôi: không có danh sách kết quả"
        else:
            cmd = build_main_command(cfg, n, kind)
            rc, produced = io.run(cmd, f"{sid}_main", cfg.main_timeout_s)
            outcome.record("", rc, io.results(f"{sid}_main"), _parts_of(cmd))
        # main.py chạy hết mà còn đơn vị cần xử lý cũng thoát 1; chỉ là chết khi chưa in được báo cáo cuối.
        crashed = rc != 0 and not produced and not io.log_contains(f"{sid}_main", "FINAL GENERATION REPORT")
        note = "BLOCKER" if io.log_contains(f"{sid}_main", "BLOCKER") else ""
        status = "không kiểm được"
        failing: List[str] = []
        sdir = find_session_dir(cfg.course_dir, n)
        if kind == "theory" and sdir is not None and not crashed:
            for k in failing_lessons(io.verify(sdir, False)):
                if k not in regens:
                    regenerate(build_regen_command, k, "regen")
                    regens.append(k)
            for k in missing_quiz_lessons(io.verify(sdir, False)):  # lesson chưa có quiz: sinh riêng quiz
                regenerate(build_quiz_regen_command, k, "quiz")
            if _quiz_failing(io.verify(sdir, False)):  # sửa đúng câu quiz sai, không sinh lại lesson
                io.repair(sdir)
            final = io.verify(sdir, cfg.runtime_checks)
            status = _status(final)
            failing = _failing_kinds(final)
        elif kind == "other":
            status = "đã sinh (chưa có cổng)" if produced else "không sinh được tệp nào"
        problems = outcome.problems() + [f"cổng {k} rớt" for k in failing]
        if kind == "theory" and status in ("không kiểm được", "chưa có cổng") and not failing:
            problems.append("không kiểm được bằng cổng")
        elapsed = int((datetime.now() - started).total_seconds() // 60)
        row = {"session": sid, "kind": kind, "returncode": rc, "regens": regens, "status": status, "minutes": elapsed, "note": note,
               "done": not crashed and not problems, "needs_review": not crashed and bool(problems)}
        if row["needs_review"]:
            reasons = re.sub(r"[|\s]+", " ", "; ".join(problems))[:400]
            row["note"] = note = ", ".join(filter(None, (note, f"cần duyệt tay ({reasons})")))
        summary["sessions"].append(row)
        io.write_log(f"| {sid} | {kind} | rc={rc} | sinh lại lesson: {regens or '-'} | {status} | {elapsed} phút | {note} |")
        io.session_done(n, row)
        if crashes.record(crashed):
            summary["stopped"] = f"{cfg.crash_limit} session liên tiếp chết bằng lỗi chương trình và không sinh tệp nào (dừng sau {sid})"
            io.write_log(f"| dừng | {summary['stopped']} |")
            break
    return summary


class RealIO:
    def __init__(self, cfg: Config, course_name: str):
        self.cfg = cfg
        self.log_dir = REPO / "storage" / "run_logs"
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.run_log = Path(cfg.course_dir) / f"run_log_{course_name}.md"
        self.state_path = REPO / "storage" / f"run_state_{course_name}.json"
        self.claims_dir = REPO / "storage" / f"run_claims_{course_name}"
        self.state = self._load_state()
        self._logs: Dict[str, Path] = {}
        self._results: Dict[str, Path] = {}
        if not self.run_log.exists():
            self.run_log.write_text("# Nhật ký chạy toàn môn\n\n| Session | Loại | Mã thoát | Sinh lại lesson | Trạng thái cổng | Thời gian | Ghi chú |\n|---|---|---|---|---|---|---|\n", encoding="utf-8")

    def _load_state(self) -> dict:
        try:
            return json.loads(self.state_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {"done": {}}

    def completed(self) -> set:
        return {int(k) for k in self._load_state().get("done", {})}

    def awaiting_review(self) -> set:
        """Session đã chạy nhưng còn đơn vị cần người xử lý: chưa xong, và chạy lại tự động cũng không giải quyết được."""
        return {int(k) for k in self._load_state().get("needs_review", {})}

    def is_done(self, n: int) -> bool:
        return n in self.completed()

    def is_settled(self, n: int) -> bool:
        return n in self.completed() | self.awaiting_review()

    def session_done(self, n: int, row: dict) -> None:
        if row.get("done", row["returncode"] == 0) or row.get("needs_review"):
            self.state = self._load_state()  # nhiều luồng cùng ghi: đọc lại ngay trước khi ghi
            bucket, other = ("needs_review", "done") if row.get("needs_review") else ("done", "needs_review")
            self.state.setdefault(other, {}).pop(str(n), None)
            self.state.setdefault(bucket, {})[str(n)] = {"at": datetime.now().isoformat(timespec="seconds"), "status": row["status"]}
            tmp = self.state_path.with_suffix(f".{os.getpid()}.tmp")
            tmp.write_text(json.dumps(self.state, ensure_ascii=False, indent=2), encoding="utf-8")
            os.replace(tmp, self.state_path)

    def claim(self, n: int) -> bool:
        """Nhận session n bằng tệp tạo nguyên tử; luồng nào tạo được trước thì chạy session đó."""
        self.claims_dir.mkdir(parents=True, exist_ok=True)
        try:
            fd = os.open(self.claims_dir / f"Session {n:02d}.claim", os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            return False
        os.write(fd, f"pid={os.getpid()} {datetime.now().isoformat(timespec='seconds')}".encode())
        os.close(fd)
        return True

    def wait_pid(self, pid: int) -> None:
        while self._pid_alive(pid):
            time.sleep(30)

    @staticmethod
    def _pid_alive(pid: int) -> bool:
        if os.name == "nt":
            out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True).stdout
            return str(pid) in out
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False

    def proxy_ok(self) -> bool:
        try:
            with urllib.request.urlopen(PROXY_URL, timeout=10) as resp:
                return resp.status == 200
        except Exception:
            return False

    def sleep(self, seconds: int) -> None:
        time.sleep(seconds)

    def _newest(self, root: Optional[Path]) -> float:
        if root is None or not root.exists():
            return 0.0
        newest = 0.0
        for p in root.rglob("*"):
            try:
                newest = max(newest, p.stat().st_mtime)
            except OSError:
                pass
        return newest

    def run(self, cmd: List[str], label: str, timeout: int) -> Tuple[int, bool]:
        log = self.log_dir / f"{label}_{datetime.now():%Y%m%d_%H%M%S}.log"
        self._logs[label] = log
        results = self._results[label] = log.with_suffix(".results.json")
        results.unlink(missing_ok=True)
        cmd = [*cmd, "--results-file", str(results)]
        m = re.search(r"Session (\d+)", label)
        sdir = find_session_dir(self.cfg.course_dir, int(m.group(1))) if m else None
        before = self._newest(sdir if sdir else Path(self.cfg.course_dir))
        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
        with open(log, "w", encoding="utf-8") as fh:
            fh.write("$ " + " ".join(cmd) + "\n\n")
            fh.flush()
            try:
                rc = subprocess.run(cmd, stdout=fh, stderr=subprocess.STDOUT, cwd=REPO, env=env, timeout=timeout).returncode
            except subprocess.TimeoutExpired:
                fh.write(f"\n[điều phối] quá thời gian {timeout}s\n")
                rc = 124
        sdir = find_session_dir(self.cfg.course_dir, int(m.group(1))) if m else None
        after = self._newest(sdir if sdir else Path(self.cfg.course_dir))
        return rc, after > before

    def results(self, label: str) -> Optional[List[dict]]:
        """Danh sách kết quả mà lượt main.py mang nhãn `label` ghi lại; None nếu nó chết, quá giờ hoặc dừng sớm."""
        try:
            return json.loads(self._results[label].read_text(encoding="utf-8"))
        except (KeyError, OSError, ValueError):
            return None

    def verify(self, directory, runtime: bool) -> List[dict]:
        cmd = [self.cfg.python, "-m", "core.harness", "verify", str(directory), "--json"] + (["--runtime"] if runtime else [])
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", cwd=REPO, timeout=3600,
                                  env=dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1"))
            data = json.loads(proc.stdout)
        except (subprocess.TimeoutExpired, ValueError):
            return []
        return data["results"] if isinstance(data, dict) and "results" in data else data

    def repair(self, directory) -> None:
        log = self.log_dir / f"{Path(directory).name[:10].strip()}_repair_{datetime.now():%Y%m%d_%H%M%S}.log"
        cmd = [self.cfg.python, "scripts/repair_course.py", str(directory), "--tech-stack", self.cfg.tech_stack]
        with open(log, "w", encoding="utf-8") as fh:
            try:
                subprocess.run(cmd, stdout=fh, stderr=subprocess.STDOUT, cwd=REPO, timeout=3600,
                               env=dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1"))
            except subprocess.TimeoutExpired:
                fh.write("\n[điều phối] sửa quiz quá thời gian\n")

    def write_log(self, line: str) -> None:
        with open(self.run_log, "a", encoding="utf-8") as fh:
            fh.write(line + "\n")

    def log_contains(self, label: str, needle: str) -> bool:
        path = self._logs.get(label)
        try:
            return bool(path) and needle in path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return False


def _keep_awake() -> None:
    if os.name == "nt":
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)  # ES_CONTINUOUS | ES_SYSTEM_REQUIRED


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--pm", required=True)
    parser.add_argument("--course-dir", required=True)
    parser.add_argument("--first", type=int, default=1)
    parser.add_argument("--last", type=int, default=26)
    parser.add_argument("--no-runtime", action="store_true", help="bỏ --runtime khi kiểm (nhanh hơn, bớt đáng tin)")
    parser.add_argument("--restart", action="store_true", help="bỏ qua trạng thái cũ, chạy lại mọi session trong khoảng")
    parser.add_argument("--adopt", default=None, metavar="SỐ:PID", help="nhận nuôi một main.py đang chạy sẵn (ví dụ 3:19652): chờ nó xong rồi làm bước kiểm và sinh lại")
    args = parser.parse_args(argv)

    sys.path.insert(0, str(REPO))
    from cli.curriculum_parser import parse_all_sessions

    cfg = Config(pm=args.pm, course_dir=args.course_dir, first=args.first, last=args.last, runtime_checks=not args.no_runtime)
    if args.adopt:
        num, pid = args.adopt.split(":")
        cfg.adopt = {int(num): int(pid)}
    course_name = re.sub(r"\W+", "_", Path(args.course_dir).name)[:30]
    io = RealIO(cfg, course_name)
    cfg.skip = set() if args.restart else io.completed() | io.awaiting_review()
    sessions = parse_all_sessions(args.pm)
    _keep_awake()
    io.write_log(f"\nBắt đầu {datetime.now():%Y-%m-%d %H:%M}; commit: " + subprocess.run(["git", "log", "--oneline", "-1"], capture_output=True, text=True, cwd=REPO).stdout.strip())
    summary = run_course(cfg, sessions, io)
    if summary["stopped"]:
        io.write_log(f"\nDỪNG: {summary['stopped']}")
    unfinished = [n for n in range(cfg.first, cfg.last + 1) if not io.is_settled(n)]
    if unfinished and not summary["stopped"]:  # luồng khác còn đang chạy: luồng xong sau cùng sẽ làm báo cáo cuối
        io.write_log(f"\nLuồng này hết việc lúc {datetime.now():%H:%M}; còn session chưa xong (luồng khác): {unfinished}")
        return 0
    subprocess.run([cfg.python, "scripts/review_course.py", args.course_dir] + ([] if args.no_runtime else ["--runtime"]),
                   cwd=REPO, env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    report = Path(args.course_dir) / "bao_cao_cuoi_IT301.md"
    lines = ["# Báo cáo cuối chạy toàn môn", "", f"Kết thúc {datetime.now():%Y-%m-%d %H:%M}.", ""]
    if summary["stopped"]:
        lines += [f"Dừng sớm: {summary['stopped']}", ""]
    lines += ["| Session | Loại | Mã thoát | Sinh lại lesson | Trạng thái cổng | Phút | Ghi chú |", "|---|---|---|---|---|---|---|"]
    for r in summary["sessions"]:
        lines.append(f"| {r['session']} | {r['kind']} | {r['returncode']} | {r['regens'] or '-'} | {r['status']} | {r['minutes']} | {r['note']} |")
    awaiting = sorted(io.awaiting_review())
    if awaiting:
        lines += ["", f"CHƯA XONG, cần duyệt tay: {', '.join(f'Session {n:02d}' for n in awaiting)}. Xem {Path(args.course_dir) / 'review_dashboard.html'}, "
                      "xử lý rồi chạy lại main.py cho từng session."]
    lines += ["", f"Chi tiết cổng: {Path(args.course_dir) / 'review_toan_mon.md'}", f"Nhật ký: {io.run_log}", f"Log từng lệnh: {io.log_dir}"]
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return 0 if not summary["stopped"] else 2


if __name__ == "__main__":
    sys.exit(main())
