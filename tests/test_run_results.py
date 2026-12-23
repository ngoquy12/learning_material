"""core/run_results.py: danh sách kết quả của lượt chạy quyết định mã thoát, báo cáo cuối và trang rà soát."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from core.artifact_status import ArtifactStatus as S
from core.run_results import Outcome, exit_code, lesson_row, stopped_row, unfinished_units, unit_row

WRITTEN = {"html": "a", "quiz": "b", "video_script": "c"}


def row(status, parts=None):
    return unit_row("Session 01", "Lesson 01", "Bài", status, parts=parts)


@pytest.mark.parametrize("status, code", [
    (S.PUBLISHED, 0), (S.APPROVED, 0), (S.KEPT, 0), ("SKIPPED", 0), (S.APPROVED_WITH_WARNINGS, 0),
    (S.FAILED, 1), ("FAILED (hết lượt thử)", 1), (S.BLOCKED, 1), (S.PENDING_HUMAN_REVIEW, 1), (S.PENDING, 1), ("trạng thái lạ", 1),
])
def test_exit_code_by_status(status, code):
    assert exit_code([row(S.PUBLISHED), row(status)]) == code


def test_a_part_awaiting_review_counts_even_when_the_unit_is_published():
    assert exit_code([row(S.PUBLISHED, {"quiz": S.PENDING_HUMAN_REVIEW, "html": S.KEPT})]) == 1


def test_stopped_rows():
    failed, blocked = stopped_row("S", "L", "t", ValueError("hỏng")), stopped_row("S", "L", "t", "sửa PM", blocked=True)
    assert (failed["outcome"], failed["status"], failed["reason"]) == (Outcome.EXCEPTION, "FAILED (hỏng)", "hỏng")
    assert (blocked["outcome"], blocked["status"]) == (Outcome.BLOCKED, "BLOCKED (sửa PM)")
    assert unfinished_units([failed, blocked]) == [failed, blocked]


def test_part_not_requested_is_not_reported(tmp_path):
    state = {"requested_parts": ["html"], "artifacts_status": {"html": S.APPROVED, "reading_questions": S.APPROVED, "slide": S.PENDING, "quiz": S.PENDING,
                                                                    "session": S.PUBLISHED}}
    assert lesson_row(state, "S", "L", "t", tmp_path, WRITTEN, "")["parts"] == {"html": S.APPROVED, "reading_questions": S.APPROVED}


def test_part_not_requested_but_still_broken_is_reported(tmp_path):
    state = {"requested_parts": ["html"], "artifacts_status": {"html": S.APPROVED, "reading_questions": S.APPROVED, "quiz": S.PENDING_HUMAN_REVIEW,
                                                                    "session": S.PUBLISHED}}
    assert exit_code([lesson_row(state, "S", "L", "t", tmp_path, WRITTEN, "")]) == 1


def _dashboard(tmp_path, rows):
    from cli.publisher import write_review_dashboard

    write_review_dashboard("KS26", rows, tmp_path)
    page = tmp_path / "review_dashboard.html"
    return page.read_text(encoding="utf-8") if page.exists() else ""


def test_dashboard_labels_kept_parts_and_counts_only_work_to_do(tmp_path, capsys):
    page = _dashboard(tmp_path, [row(S.KEPT, {"html": S.KEPT}), row(S.PUBLISHED, {"quiz": S.APPROVED})])
    assert "Giữ bản cũ" in page
    assert "Không có tài nguyên nào cần xử lý" in capsys.readouterr().out
    _dashboard(tmp_path, [stopped_row("S", "L", "t", "PM sai", blocked=True)])
    assert "1 tài nguyên cần người xử lý" in capsys.readouterr().out


@pytest.mark.parametrize("rows", [[], [row("SKIPPED")]])
def test_dashboard_is_not_replaced_by_an_empty_one(tmp_path, rows):
    (tmp_path / "review_dashboard.html").write_text("bản đang có", encoding="utf-8")
    assert _dashboard(tmp_path, rows) == "bản đang có"


def test_cli_exits_with_the_code_after_reporting_the_guard(monkeypatch):
    """Mã nguồn vẫn được đối chiếu và báo cáo trước khi thoát 1."""
    import cli.runner as runner

    events = []
    monkeypatch.setattr("core.source_guard.SourceGuard", SimpleNamespace(start=lambda: SimpleNamespace(report=lambda: events.append("guard"))))
    monkeypatch.setattr(runner, "execute_course_workflow", lambda args: 1)
    monkeypatch.setattr("sys.argv", ["main.py", "--pm", "x.xlsx"])
    with pytest.raises(SystemExit) as stop:
        runner.main_entry()
    assert stop.value.code == 1 and events == ["guard"]
