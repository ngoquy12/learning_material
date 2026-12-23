"""Cổng bài tập: thư mục `Bai tap/<N>_<slug>/` cùng đáp án mẫu và hướng dẫn giảng viên.

Tĩnh: `_static_findings`. Với `--runtime`: `_runtime_findings` chạy test thật của đáp án mẫu và starter;
bộ chạy chọn theo nội dung thư mục (spec 4.2), không theo tên môn.
"""
from __future__ import annotations

import json
import os
import re
import time
from contextlib import nullcontext
from pathlib import Path

from core.harness.findings import Finding, GateResult
from core.harness.gates import GATES
from core.harness.options import VerifyOptions
from core.harness import runners
from core.harness.runners import RunnerError, ToolUnavailable
from core.harness.runners import browser as browser_runner
from core.harness.runners import pytest_runner
from core.harness.runners import vitest as vitest_runner
from core.harness.runners.mysql_sandbox import MySQLSandbox
from core.harness.registry import normalize_name
from core.harness.text_rules import find_all_caps, find_banned_words, find_bracket_tags, find_emoji

GATE = "exercise"
BRIEF, CRITERIA, STARTER = "de_bai_bai_tap.md", "tieu_chi_cham_diem_ai.md", "starter"
H3_COUNT = 5
# Dải đo thực tế: đề Claude 737-1276 từ ngoài khối mã, đề CTDL 571-1360; mục tiêu sinh của pipeline là 500-1000 từ.
# Ngoài dải chỉ là cảnh báo.
WORD_MIN, WORD_MAX = 150, 900
LAST_REGULAR = 15  # bài 1..15 theo cấp độ; số lớn hơn (bài 16, tổng hợp trên lớp) là bài đặc biệt có bộ luật riêng
_H3_RE = re.compile(r"^###\s+\S")
_WORD_RE = re.compile(r"\S+")
_H2_NUM_RE = re.compile(r"^##\s+(\d+)\.\s*(.*)$")
_INLINE_CODE_RE = re.compile(r"`[^`\n]*`")
# Bài 16: bốn mục `## n.` theo thứ tự; mỗi mục phải chứa một trong các cụm khóa (không phân biệt hoa thường).
INCLASS_SECTIONS: tuple[tuple[str, ...], ...] = (
    ("mục tiêu",), ("bối cảnh", "yêu cầu bài toán"), ("thực hiện", "quy định", "quy chuẩn"), ("checklist", "nghiệm thu"),
)
_POINTS_HEADING_RE = re.compile(r"^####\s+.*?(\d+(?:[.,]\d+)?)\s*điểm\W*$", re.IGNORECASE)
_POINTS_ROW_RE = re.compile(r"\|\s*(\d+(?:[.,]\d+)?)\s*đ\s*\|")


def exercise_number(path: Path) -> int:
    m = re.match(r"^(\d+)", Path(path).name)
    if not m:
        raise ValueError(f"Tên thư mục bài tập không bắt đầu bằng số: {Path(path).name}")
    return int(m.group(1))


def is_homework_bank(path: Path) -> bool:
    """Ngân hàng 16 bài về nhà KS26 (thư mục homework/): bài 16 là bài thường, không phải bài tổng hợp trên lớp."""
    return normalize_name(Path(path).parent.name) == "homework"


def is_special(n: int) -> bool:
    """Bài 16 (tổng hợp trên lớp): chỉ cần đề và tiêu chí, không starter/đáp án/hướng dẫn."""
    return n > LAST_REGULAR


def brief_path(path: Path) -> Path:
    """Đề: tên tiếng Anh exercise_brief.md, học liệu cũ dùng BRIEF."""
    english = Path(path) / "exercise_brief.md"
    return english if english.is_file() else Path(path) / BRIEF


def criteria_path(path: Path) -> Path:
    english = Path(path) / "grading_criteria.md"
    return english if english.is_file() else Path(path) / CRITERIA


def teacher_dir(path: Path) -> Path:
    english = Path(path).parent / "teacher_materials"
    return english if english.is_dir() else Path(path).parent / "tai_lieu_giang_vien"


def solution_dir(path: Path) -> Path:
    english = teacher_dir(path) / "reference_solutions" / f"exercise_{exercise_number(path)}"
    return english if english.is_dir() else teacher_dir(path) / "dap_an_mau" / f"bai_{exercise_number(path)}"


def guide_path(path: Path) -> Path:
    english = teacher_dir(path) / f"teacher_guide_exercise_{exercise_number(path)}.md"
    return english if english.is_file() else teacher_dir(path) / f"huong_dan_bai_{exercise_number(path)}.md"


def _split_prose(text: str) -> tuple[str, int]:
    """Văn bản ngoài khối mã và số tiêu đề `### ` ngoài khối mã."""
    prose: list[str] = []
    h3 = 0
    in_fence = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        prose.append(line)
        if _H3_RE.match(line):
            h3 += 1
    return "\n".join(prose), h3


def _nonempty_dir(p: Path) -> bool:
    return p.is_dir() and any(p.iterdir())


def _prose_text_findings(rel: str, prose: str, err) -> None:
    """Từ cấm, emoji, thẻ ngoặc vuông, chữ HOA: một bộ luật cho mọi văn bản gửi sinh viên (bài 1-15 và bài 16)."""
    for w in find_banned_words(prose):
        err(f"{rel}: chứa từ cấm `{w}`", rel)
    if find_emoji(prose):
        err(f"{rel}: chứa emoji", rel)
    plain = _INLINE_CODE_RE.sub("", prose)
    for tag in find_bracket_tags(plain):
        err(f"{rel}: chứa thẻ ngoặc vuông `{tag}`; dùng nhãn thường như `Lưu ý:`", rel)
    for caps in find_all_caps(plain):
        err(f"{rel}: chứa cụm viết HOA toàn bộ `{caps[:40]}`; dùng chữ thường theo câu", rel)


def _inclass_sections(prose: str) -> list[tuple[int, str]]:
    return [(int(m.group(1)), m.group(2).strip()) for m in map(_H2_NUM_RE.match, prose.splitlines()) if m]


def _check_inclass_sections(prose: str, err) -> None:
    """Bài 16: đúng bốn mục `## n.` theo thứ tự 1-4, mỗi mục đúng tên chuẩn của skill session_inclass_exercise_generator."""
    sections = _inclass_sections(prose)
    numbers = [n for n, _ in sections]
    if numbers != [1, 2, 3, 4]:
        err(f"{BRIEF}: bài 16 cần đúng 4 mục `## 1.` đến `## 4.` theo thứ tự, hiện có {numbers or 'không mục nào'}", BRIEF)
        return
    for (n, title), keys in zip(sections, INCLASS_SECTIONS):
        if not any(k in title.lower() for k in keys):
            err(f"{BRIEF}: mục `## {n}.` của bài 16 phải có tên chứa một trong: {', '.join(keys)} (hiện là `{title}`)", BRIEF)


def rubric_points(text: str) -> tuple[list[float], bool, bool]:
    """(điểm các mục chính, có mục Bonus, đọc được điểm) của tiêu chí chấm; hiểu cả `####` mới lẫn bảng `| 30đ |` cũ."""
    main: list[float] = []
    bonus = False
    in_fence = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        low = line.lower()
        if line.startswith("####") and ("bonus" in low or "điểm cộng" in low):
            bonus = True
            continue
        m = _POINTS_HEADING_RE.match(line)
        if m:
            main.append(float(m.group(1).replace(",", ".")))
            continue
        row = _POINTS_ROW_RE.search(line)
        if row:
            if "bonus" in line.lower() or "điểm cộng" in line.lower():
                bonus = True
            else:
                main.append(float(row.group(1).replace(",", ".")))
    return main, bonus, bool(main)


def _criteria_findings(path: Path, err, warn) -> None:
    crit = criteria_path(path)
    if not crit.is_file():
        err(f"Thiếu tệp {CRITERIA}", str(path))
        return
    try:
        text = crit.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        err(f"Không đọc được {CRITERIA}: {exc}", CRITERIA)
        return
    _prose_text_findings(CRITERIA, _split_prose(text)[0], err)
    main, has_bonus, readable = rubric_points(text)
    if not readable:
        warn(f"{CRITERIA}: không đọc được điểm của các mục (cần `#### ... — N điểm`)", CRITERIA)
        return
    total = sum(main)
    if abs(total - 100) > 1e-6:
        err(f"{CRITERIA}: các mục chính cộng {total:g} điểm, cần đúng 100 điểm (không tính Bonus)", CRITERIA)
    if not has_bonus:
        err(f"{CRITERIA}: thiếu mục Bonus (điểm cộng khuyến khích, tối đa 10 điểm ngoài 100)", CRITERIA)


def _static_findings(path: Path, result: GateResult) -> None:
    def err(msg: str, loc: str = "") -> None:
        result.findings.append(Finding("error", GATE, msg, loc))

    def warn(msg: str, loc: str = "") -> None:
        result.findings.append(Finding("warning", GATE, msg, loc))

    try:
        n = exercise_number(path)
    except ValueError as exc:
        err(str(exc))
        return
    result.detail["exercise"] = n
    special = is_special(n) and not is_homework_bank(path)
    brief = brief_path(path)
    if not brief.is_file():
        err(f"Thiếu tệp {BRIEF}", str(path))
    else:
        try:
            text = brief.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            err(f"Không đọc được {BRIEF}: {exc}", BRIEF)
        else:
            prose, h3 = _split_prose(text)
            words = len(_WORD_RE.findall(prose))
            result.detail["word_count"] = words
            result.detail["h3_count"] = h3
            if special:
                # Bài 16 có bộ luật riêng: bốn mục `## n.`; không áp luật 5 tiêu đề `###` và dải từ của bài 1-15.
                if not text.strip():
                    err(f"{BRIEF} rỗng", BRIEF)
                else:
                    _check_inclass_sections(prose, err)
            else:
                if h3 != H3_COUNT:
                    err(f"{BRIEF} cần đúng {H3_COUNT} tiêu đề `### `, hiện có {h3}", BRIEF)
                if not WORD_MIN <= words <= WORD_MAX:
                    warn(f"{BRIEF}: số từ {words} ngoài khoảng {WORD_MIN}-{WORD_MAX}", BRIEF)
            _prose_text_findings(BRIEF, prose, err)
    _criteria_findings(path, err, warn)
    if special:
        return
    if not _nonempty_dir(path / STARTER):
        err(f"Thiếu thư mục {STARTER}/ hoặc thư mục rỗng", str(path))
    sol = solution_dir(path)
    if not _nonempty_dir(sol):
        err(f"Thiếu đáp án mẫu hoặc thư mục rỗng: tai_lieu_giang_vien/dap_an_mau/bai_{n}", str(sol))
    if not guide_path(path).is_file():
        err(f"Thiếu hướng dẫn giảng viên: tai_lieu_giang_vien/huong_dan_bai_{n}.md", str(guide_path(path)))


NO_RUNNER = "Không có bộ test chạy được"
_SQL_DIRS = ("db", "sql", "database")


def _package(proj: Path) -> dict | None:
    try:
        return json.loads((proj / "package.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _tests_html(proj: Path) -> Path | None:
    """tests.html nằm cùng thư mục với harness.js (ưu tiên gốc dự án)."""
    for root, dirs, files in os.walk(proj):
        dirs[:] = sorted(d for d in dirs if d not in ("node_modules", ".git"))
        if "tests.html" in files and "harness.js" in files:
            return Path(root) / "tests.html"
    return None


def _has_pytest_tests(proj: Path) -> bool:
    return any((proj / "tests").glob("test_*.py")) or any(proj.glob("test_*.py"))


def select_runner(proj: Path) -> str | None:
    """"vitest" | "browser" | "pytest" | None theo nội dung thư mục dự án."""
    pkg = _package(proj)
    if pkg and any("vitest" in (pkg.get(sec) or {}) for sec in ("dependencies", "devDependencies")):
        return "vitest"
    if _tests_html(proj):
        return "browser"
    if _has_pytest_tests(proj):
        return "pytest"
    return None


def needs_mysql(proj: Path) -> bool:
    """Có thư mục SQL khởi tạo (db/*.sql...) hoặc biến DB_* trong .env.example."""
    if any(any((proj / d).glob("*.sql")) for d in _SQL_DIRS if (proj / d).is_dir()):
        return True
    try:
        env = (proj / ".env.example").read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return False
    return any(line.strip().startswith("DB_") for line in env.splitlines())


def db_env(db: dict) -> dict:
    return {"DB_HOST": str(db["host"]), "DB_PORT": str(db["port"]),
            "DB_USER": str(db["user"]), "DB_PASSWORD": str(db["password"])}


def run_project(proj: Path, db: dict | None = None) -> dict:
    """Chạy bộ test của một dự án; trả `{runner, passed, failed, total, ok, failed_tests, suite_errors}`."""
    runner = select_runner(proj)
    if runner == "vitest":
        ws = vitest_runner.NodeWorkspace(runners.CACHE_ROOT / "node_ws").prepare(proj / "package.json")
        out = vitest_runner.run_vitest(proj, ws, env=db_env(db) if db else None)
    elif runner == "browser":
        out = browser_runner.run_tests_html(_tests_html(proj))
    elif runner == "pytest":
        out = pytest_runner.run_pytest(proj)
    else:
        raise RunnerError(NO_RUNNER)
    out["runner"] = runner
    return out


def _judge(label: str, is_solution: bool, r: dict, result: GateResult, loc: str) -> None:
    def add(sev: str, msg: str) -> None:
        result.findings.append(Finding(sev, GATE, msg, loc))

    p, t = r.get("passed", 0), r.get("total", 0)
    failed = "; ".join(x for x in r.get("failed_tests", [])[:3] if x)
    suites = "; ".join(r.get("suite_errors", [])[:2])
    if t == 0:
        tail = f": {r['error'][-300:]}" if r.get("error") else (f": {suites}" if suites else "")
        add("error", f"{label} chạy được 0 test (không chạy được hoặc lỗi khi nạp){tail}")
        return
    if is_solution:
        if p < t:
            add("error", f"{label} chỉ đạt {p}/{t} test, cần đạt 100%" + (f"; hỏng: {failed}" if failed else ""))
        if suites:
            add("error", f"{label} có tệp test không chạy được: {suites}")
    else:
        if p >= t:
            add("error", f"Thư mục starter đã đạt hết {p}/{t} test; starter phải còn test chưa đạt để sinh viên làm")
        if suites:
            add("warning", f"{label} có tệp test không nạp được: {suites}")


def _runtime_findings(path: Path, result: GateResult) -> None:
    try:
        if is_special(exercise_number(path)) and not is_homework_bank(path):
            return
        sol = solution_dir(path)
    except ValueError:
        return
    targets = [(key, label, proj, key == "solution") for key, label, proj in
               (("solution", "Đáp án mẫu", sol), ("starter", "Starter", path / STARTER)) if _nonempty_dir(proj)]
    plan = [(key, label, proj, is_sol, select_runner(proj)) for key, label, proj, is_sol in targets]
    if not any(runner for *_, runner in plan):
        result.skipped_reason = NO_RUNNER
        return
    detail: dict = {}
    result.detail["runtime"] = detail
    for key, label, proj, is_sol, runner in plan:
        if runner is None:
            result.findings.append(Finding("error", GATE, f"{label}: {NO_RUNNER.lower()}", str(proj)))
            continue
        # Mỗi dự án một MySQL tạm riêng: dữ liệu đáp án mẫu để lại không ảnh hưởng kết quả starter.
        sandbox = MySQLSandbox() if runner == "vitest" and needs_mysql(proj) else None
        try:
            with (sandbox if sandbox is not None else nullcontext(None)) as db:
                r = run_project(proj, db)
        except ToolUnavailable as exc:
            result.skipped_reason = str(exc)
            return
        except Exception as exc:  # noqa: BLE001 - mọi lỗi khi chạy một dự án thành lỗi của cổng, không dừng cả lượt
            result.findings.append(Finding("error", GATE, f"{label}: {exc}", str(proj)))
            continue
        detail[key] = {k: r.get(k) for k in ("runner", "passed", "failed", "total")}
        _judge(label, is_sol, r, result, str(proj))
        if is_sol and runner == "pytest" and r.get("ok"):
            # Độ mạnh của bộ test: phải bắt được phần lớn bản cài sai sinh từ đáp án (core/harness/mutation.py).
            from core.harness.mutation import mutation_findings

            weak, mutation = mutation_findings(proj)
            detail["mutation"] = {k: mutation.get(k) for k in ("total", "killed")}
            result.findings += [Finding("error", GATE, msg, str(proj)) for msg in weak]
        if r.get("cleanup_warning"):
            result.findings.append(Finding("warning", GATE, f"{label}: {r['cleanup_warning']}", str(proj)))
        if sandbox is not None and not getattr(sandbox, "cleanup_ok", True):
            result.findings.append(Finding("warning", GATE, f"{label}: không xóa hết thư mục MySQL tạm "
                                                           f"{getattr(sandbox, 'root', '')}", str(proj)))


def check_exercise(path: Path, opts: VerifyOptions) -> GateResult:
    start = time.perf_counter()
    path = Path(path)
    result = GateResult(kind="exercise", path=str(path), gate=GATE)
    _static_findings(path, result)
    if opts.runtime:
        _runtime_findings(path, result)
    result.duration_s = time.perf_counter() - start
    return result


GATES["exercise"] = check_exercise
