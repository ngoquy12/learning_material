"""Danh sách kết quả của một lượt chạy: nguồn duy nhất cho báo cáo cuối, trang rà soát, dòng [Rà soát] và mã thoát.

Mỗi đơn vị (buổi, lesson, hoặc bộ tài nguyên cấp buổi) là một dòng do `unit_row` dựng; `cli/commands/workflow_cmd.py` thêm dòng
ở mọi nhánh, kể cả khi đơn vị được giữ, bị bỏ qua, bị chặn hay dừng vì ngoại lệ.
"""
from __future__ import annotations

import json
from enum import Enum
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional
from urllib.parse import quote

from core.artifact_status import ArtifactStatus, is_skipped
from core.existing_content import part_path, requested_lesson_parts
from core.review_dashboard import categorize, needs_action

LESSON_PARTS = ("html", "reading_questions", "quiz", "video_script")


class Outcome(str, Enum):
    """Điều đã xảy ra với đơn vị trong lượt chạy này."""

    GENERATED = "generated"
    KEPT = "kept"
    PUBLISHED_EARLIER = "published_earlier"
    SKIPPED = "skipped"
    FAILED = "failed"
    EXCEPTION = "exception"
    BLOCKED = "blocked"
    AWAITING_REVIEW = "awaiting_review"


def _outcome_of(status: Any) -> Outcome:
    return {"failed": Outcome.FAILED, "blocked": Outcome.BLOCKED, "needs_review": Outcome.AWAITING_REVIEW, "pending": Outcome.FAILED,
            "kept": Outcome.KEPT, "skipped": Outcome.SKIPPED}.get(categorize(status), Outcome.GENERATED)


def unit_row(
    session_id: str, lesson_id: str, title: str, status: Any, *,
    outcome: Optional[Outcome] = None, artifact: str = "session", reason: str = "", requested: Iterable[str] = (),
    parts: Optional[Mapping[str, Any]] = None, paths: Optional[Mapping[str, str]] = None, note: str = "Skipped",
    html_file: str = "", slides_file: str = "", quiz_file: str = "", video_script_file: str = "",
    review_logs: Iterable[dict] = (), scope_audits: Optional[dict] = None,
) -> Dict[str, Any]:
    """Một dòng kết quả. `note` điền vào những ô tệp không được truyền; `outcome` mặc định suy từ `status`."""
    logs = list(review_logs or [])
    return {
        "session_id": session_id, "lesson_id": lesson_id, "title": title,
        "html_file": html_file or note, "slides_file": slides_file or note,
        "quiz_file": quiz_file or note, "video_script_file": video_script_file or note,
        "status": status, "review_count": len(logs),
        "outcome": outcome or _outcome_of(status), "artifact": artifact, "reason": reason,
        "requested": sorted(requested), "parts": dict(parts or {}), "paths": dict(paths or {}),
        "review_logs": logs, "scope_audits": scope_audits or {},
    }


def stopped_row(session_id: str, lesson_id: str, title: str, err: BaseException | str, blocked: bool = False) -> Dict[str, Any]:
    """Đơn vị dừng vì ngoại lệ, hoặc bị phép kiểm tiên quyết chặn (`blocked`)."""
    status = f"{ArtifactStatus.BLOCKED if blocked else ArtifactStatus.FAILED} ({err})"
    return unit_row(session_id, lesson_id, title, status, note="ERROR", reason=str(err),
                    outcome=Outcome.BLOCKED if blocked else Outcome.EXCEPTION)


def lesson_part_statuses(state: Mapping[str, Any]) -> Dict[str, Any]:
    """
    Trạng thái các phần của một lesson đáng báo cáo: phần được yêu cầu, phần bị loại buổi bỏ qua, và phần không yêu cầu
    nhưng còn dở, hỏng hay chờ duyệt từ lượt trước. Phần không yêu cầu mà chưa từng chạy thì không phải việc cần làm.
    """
    statuses = state.get("artifacts_status") or {}
    wanted = requested_lesson_parts(state.get("requested_parts") or [], state.get("session_kind", ""))
    shown = {}
    for part in LESSON_PARTS:
        status = statuses.get(part, ArtifactStatus.PENDING)
        unfinished = str(status) != ArtifactStatus.PENDING and (needs_action(status) or is_skipped(status) and "(" in str(status))
        if part in wanted or unfinished or part in (state.get("unfinished_parts") or []):
            shown[part] = status
    return shown


def lesson_row(state: Mapping[str, Any], session_id: str, lesson_id: str, title: str, unit_dir: Path, written: Mapping[str, str],
               slides_note: str, outcome: Optional[Outcome] = None) -> Dict[str, Any]:
    """Dòng kết quả của một lesson (hoặc buổi không có lesson con) từ state cuối của nó."""
    parts = lesson_part_statuses(state)
    status = (state.get("artifacts_status") or {}).get("session", ArtifactStatus.FAILED)
    logs = [log for log in state.get("review_logs") or [] if isinstance(log, dict)]
    return unit_row(
        session_id, lesson_id, title, status, outcome=outcome, requested=state.get("requested_parts") or [], parts=parts,
        paths={p: str(part_path(unit_dir, p)) for p in parts}, html_file=str(written["html"]), slides_file=slides_note,
        quiz_file=str(written["quiz"]), video_script_file=str(written["video_script"]),
        review_logs=logs, scope_audits=state.get("scope_audits"),
    )


def unfinished_units(rows: Iterable[Mapping[str, Any]]) -> List[Mapping[str, Any]]:
    """Các đơn vị hỏng, bị chặn, chưa xong hoặc còn chờ người duyệt (ở chính nó hoặc ở một phần của nó)."""
    return [r for r in rows if any(needs_action(s) for s in (r.get("status"), *(r.get("parts") or {}).values()))]


def exit_code(rows: Iterable[Mapping[str, Any]]) -> int:
    """1 nếu còn đơn vị cần người xử lý. Phần giữ từ lượt cũ và phần bị bỏ qua không ảnh hưởng."""
    return 1 if unfinished_units(rows) else 0


def covered_parts(requested_parts: Iterable[str]) -> List[str]:
    """Các phần cấp lesson mà một lượt chạy với `--parts` này sinh hoặc kiểm (`--parts quiz` gồm cả câu hỏi bài đọc)."""
    return sorted(requested_lesson_parts(list(requested_parts), ""))


def write_results(rows: Iterable[Mapping[str, Any]], path: Path, requested_parts: Iterable[str] = LESSON_PARTS) -> None:
    """
    Ghi kết quả của từng đơn vị cho tiến trình gọi main.py: trạng thái từng phần (`parts`) và các phần mà lượt này chạy (`covered`),
    để nơi gộp nhiều lượt chỉ thay kết quả của đúng những phần đó. `needs_action` theo đúng quy tắc của mã thoát.
    """
    def entry(r: Mapping[str, Any]) -> Dict[str, Any]:
        parts = r.get("parts") or {}
        covered = covered_parts(r.get("requested") or requested_parts) if r["artifact"] == "session" else sorted({r["artifact"], *parts})
        return {"session_id": r["session_id"], "lesson_id": r["lesson_id"], "artifact": r["artifact"], "status": str(r["status"]),
                "needs_action": bool(unfinished_units([r])), "covered": covered,
                "parts": {p: {"status": str(s), "needs_action": needs_action(s)} for p, s in parts.items()}}

    Path(path).write_text(json.dumps([entry(r) for r in rows], ensure_ascii=False, indent=1), encoding="utf-8")


def dashboard_input(rows: Iterable[Mapping[str, Any]], course_dir: Path) -> tuple[List[dict], Dict[str, Dict[str, str]]]:
    """(states, file_paths) cho `core.review_dashboard`: mỗi đơn vị một mục, liên kết tương đối với thư mục môn."""
    states, links = [], {}
    root = Path(course_dir)
    for row in rows:
        artifact = row.get("artifact") or "session"
        states.append({
            "session_id": row["session_id"], "lesson_id": row["lesson_id"], "core_ssot": {"session_title": row["title"]},
            "artifacts_status": {artifact: row["status"], **(row.get("parts") or {})},
            "review_logs": row.get("review_logs") or [], "scope_audits": row.get("scope_audits") or {},
        })
        unit = links.setdefault(f"{row['session_id']}|{row['lesson_id']}", {})
        for part, path in (row.get("paths") or {}).items():
            try:
                unit[part] = quote(Path(path).relative_to(root).as_posix())
            except ValueError:
                pass  # tệp ngoài thư mục môn: không có liên kết
    return states, links
