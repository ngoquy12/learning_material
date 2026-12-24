"""Kết quả soát nội dung của từng việc, lưu trong thư mục môn (`reviews/<mã việc>.json`).

Mỗi lần soát ghi kèm dấu của học liệu, của các học liệu nó dựa vào và của thông tin PM: một trong các phần đó đổi
thì kết quả hết hiệu lực. Đây là lời khai của người soát, không chứng minh việc soát đã diễn ra.
"""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from core.course_layout import to_long_path

REVIEWS_DIR = "reviews"
RESULTS = ("pass", "fail", "needs-person", "reopen")  # reopen: người dùng cho làm lại, đếm lại từ đầu
MAX_FAILURES = 3
_TEXT = {".html", ".md", ".json", ".txt", ".css", ".js", ".py"}


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fingerprint(target: Path | None) -> str:
    """Dấu của một tệp hoặc mọi tệp trong thư mục; "" nếu chưa có. Kiểu xuống dòng không tính là thay đổi."""
    if target is None:
        return ""
    root = to_long_path(target)
    if root.is_file():
        files = [root]
    elif root.is_dir():
        files = sorted(p for p in root.rglob("*") if p.is_file() and not p.name.startswith(("~$", ".tmp")))
    else:
        return ""
    parts = []
    for p in files:
        data = p.read_bytes()
        if p.suffix.lower() in _TEXT:
            data = data.replace(b"\r\n", b"\n")
        parts.append(f"{p.name if p == root else p.relative_to(root).as_posix()}:{_digest(data)}")
    return _digest("\n".join(parts).encode())


def text_digest(value) -> str:
    return _digest(json.dumps(value, ensure_ascii=False, sort_keys=True).encode())


def review_path(course_dir: Path, task_id: str) -> Path:
    return Path(course_dir) / REVIEWS_DIR / (task_id.replace("/", "_") + ".json")


def load_history(course_dir: Path, task_id: str) -> list[dict]:
    """Các lần soát, cũ trước; tệp hỏng coi như chưa soát (không bao giờ thành "đạt")."""
    try:
        data = json.loads(to_long_path(review_path(course_dir, task_id)).read_text(encoding="utf-8"))
        history = data["history"]
        return history if all(h["result"] in RESULTS for h in history) else []
    except (OSError, ValueError, KeyError, TypeError):
        return []


def add_review(course_dir: Path, task_id: str, result: str, by: str, note: str, marks: dict) -> Path:
    history = load_history(course_dir, task_id)
    history.append({"result": result, "by": by, "note": note,
                    "at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "marks": marks})
    path = to_long_path(review_path(course_dir, task_id))
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps({"task": task_id, "history": history}, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, path)
    return review_path(course_dir, task_id)


def needs_person(history: list[dict]) -> bool:
    """Được giao cho người, hoặc ba lần liền không đạt; giữ tới khi có kết quả "đạt" hoặc được cho làm lại."""
    failures = 0
    for item in reversed(history):
        if item["result"] == "needs-person":
            return True
        if item["result"] in ("pass", "reopen"):
            break
        failures += 1
    return failures >= MAX_FAILURES


def review_status(history: list[dict], gate_status: str, marks: dict) -> tuple[str, str]:
    """(trạng thái, lý do) sau khi xét kết quả soát; cổng không đạt thì không bao giờ thành "done"."""
    last = history[-1] if history else None
    if needs_person(history):
        return "needs_person", last.get("note", "")
    if gate_status != "done":
        return gate_status, ""
    if last is None or last.get("marks") != marks:
        return "needs_review", ""
    return ("done", "") if last["result"] == "pass" else ("review_failed", last.get("note", ""))
