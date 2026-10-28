"""Reviewer bài đọc trả nhiều lỗi cho mô hình ở mỗi lần thử, không chỉ 2 lỗi đầu."""
from __future__ import annotations

import io
from contextlib import redirect_stdout
from unittest import mock

from agents import reviewer_agents


def test_select_feedback_errors_cap_and_length_errors_kept():
    errors = [f"lỗi {i}" for i in range(1, 13)] + ["Bài đọc quá dài (đang 2772 từ, cần <= 2000 từ)"]
    shown = reviewer_agents.select_feedback_errors(errors)
    assert shown[: reviewer_agents.MAX_FEEDBACK_ERRORS] == errors[: reviewer_agents.MAX_FEEDBACK_ERRORS]
    assert "lỗi 8" in shown and "lỗi 9" not in shown
    assert shown[-1].startswith("Bài đọc quá dài")
    assert reviewer_agents.MAX_FEEDBACK_ERRORS > 2


def test_html_ux_reviewer_feedback_has_more_than_two_errors():
    errs = [f"lỗi {i}" for i in range(1, 7)]
    state = {"session_id": "Session 01", "lesson_id": "Lesson 01", "tech_stack": "python",
             "html_content": "<html></html>", "core_ssot": {"session_title": "Biến"}}
    with mock.patch.object(reviewer_agents, "validate_resource", lambda *a: (False, errs)), \
         redirect_stdout(io.StringIO()):
        review = reviewer_agents.html_ux_reviewer(state)
    for e in errs:
        assert e in review["feedback"]


def test_syntax_feedback_shows_all_errors_up_to_cap():
    errs = [f"thẻ {i} chưa đóng" for i in range(1, 6)]
    with mock.patch.object(reviewer_agents, "lint_html_syntax", lambda h: (False, errs)):
        msg = reviewer_agents.check_syntax_errors("<p>x")
    assert all(e in msg for e in errs)
