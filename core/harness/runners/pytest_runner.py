"""Chạy pytest cho một dự án Python (starter hoặc đáp án mẫu).

Mỗi lần chạy chép dự án sang thư mục tạm (bỏ __pycache__, .pytest_cache, .git, .venv, node_modules), chạy
`python -m pytest` với cwd là bản chép để mô-đun ở gốc import được bằng tên thường, đọc báo cáo JUnit XML
rồi xóa thư mục tạm. Không chạy và không ghi gì trong thư mục dự án gốc.
"""
from __future__ import annotations

import importlib.util
import shutil
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

from core.harness.runners import RunnerError, ToolUnavailable, tooling

PYTEST_TIMEOUT_S = 120
_COPY_IGNORE = shutil.ignore_patterns("__pycache__", ".pytest_cache", ".git", ".venv", "node_modules")
_COLLECTION_MSG = "collection failure"


def parse_junit(xml_text: str) -> dict:
    """`{passed, failed, total, ok, failed_tests, suite_errors}` từ báo cáo JUnit XML của pytest."""
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as exc:
        raise RunnerError(f"Báo cáo JUnit của pytest hỏng: {exc}") from exc
    passed = failed = total = 0
    failed_tests: list[str] = []
    suite_errors: list[str] = []
    for case in root.iter("testcase"):
        name = ".".join(x for x in (case.get("classname"), case.get("name")) if x)
        bad = case.find("failure")
        if bad is None:
            bad = case.find("error")
        if bad is not None and bad.get("message") == _COLLECTION_MSG:
            first = next((ln for ln in (bad.text or "").splitlines() if ln.startswith("E ")), "")
            suite_errors.append(f"{name}: {first[1:].strip() or _COLLECTION_MSG}"[:300])
            continue
        total += 1
        if bad is not None:
            failed += 1
            failed_tests.append(name)
        elif case.find("skipped") is None:
            passed += 1
    return {"passed": passed, "failed": failed, "total": total,
            "ok": total > 0 and passed == total and failed == 0 and not suite_errors,
            "failed_tests": failed_tests, "suite_errors": suite_errors}


def run_pytest(proj: Path) -> dict:
    """Kết quả cùng dạng `run_vitest`; không có báo cáo (pytest chết sớm) → total 0 kèm `error`."""
    if importlib.util.find_spec("pytest") is None:
        raise ToolUnavailable("Không tìm thấy pytest trong Python đang chạy harness (cài bằng `pip install pytest`)")
    tmp = Path(tempfile.mkdtemp(prefix="harness_pytest_"))
    try:
        result = _run_in(Path(proj), tmp)
    finally:
        cleaned = tooling.rmtree(tmp)
    if not cleaned:
        result["cleanup_warning"] = f"không xóa hết thư mục chạy tạm {tmp}"
    return result


def _run_in(proj: Path, tmp: Path) -> dict:
    work = tmp / "proj"
    shutil.copytree(proj, work, ignore=_COPY_IGNORE)
    report = tmp / "result.xml"
    cmd = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", f"--junitxml={report}"]
    env = tooling.child_env({"PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8"})
    code, log = tooling.run_command(cmd, work, env=env, timeout=PYTEST_TIMEOUT_S)
    if not report.is_file():
        return {"passed": 0, "failed": 0, "total": 0, "ok": False, "failed_tests": [], "suite_errors": [],
                "error": log.strip()[-800:] or f"pytest thoát mã {code} mà không có báo cáo"}
    return parse_junit(report.read_text(encoding="utf-8"))
