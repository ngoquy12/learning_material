"""`review`: kết quả soát nội dung và hiệu lực của nó."""
from __future__ import annotations

import pytest
import yaml

from core.harness import state as st
from core.harness.cli import main
from tests.harness._course_spec_samples import VALID, make_course_tree, write_yaml
from tests.harness.test_pm_next import _state_root, approve, course, put, ready  # noqa: F401 - fixture dùng chung

READING, QUIZ = "s02/l01/reading", "s02/l01/quiz_lesson"


def status(spec_path, task_id):
    return st.compute_status(spec_path, verify=st.verify_path).tasks[task_id].status


def review(spec_path, task_id, result, note="lý do", by="agent-b"):
    return main(["review", str(spec_path), task_id, "--result", result, "--by", by, "--note", note])


def test_gate_pass_alone_is_not_done(course, capsys):
    put(course, READING)
    assert status(course, READING) == "needs_review"
    block = next(b for b in ready(course, capsys) if b["id"] == READING)
    assert block["action"] == "review" and "review" in block["review_command"]
    assert review(course, READING, "pass") == 0
    assert status(course, READING) == "done"


def test_review_cannot_pass_a_failing_or_missing_material(course, capsys):
    assert review(course, READING, "pass") == 1
    put(course, READING, "HỎNG")
    assert review(course, READING, "pass") == 1
    assert "sai" in capsys.readouterr().err
    assert status(course, READING) == "failed"


def test_gate_failure_after_a_pass_wins(course):
    approve(course, READING)
    put(course, READING, "HỎNG")
    assert status(course, READING) == "failed"


def test_quiz_needs_its_reading_reviewed_first(course):
    put(course, READING)
    put(course, QUIZ)
    assert review(course, QUIZ, "pass") == 1


def test_changed_material_or_reading_expires_the_review(course):
    approve(course, READING, QUIZ)
    assert status(course, QUIZ) == "done"
    put(course, READING, "Bài đọc sửa lại.")
    assert (status(course, READING), status(course, QUIZ)) == ("needs_review", "needs_review")
    approve(course, READING, QUIZ)
    put(course, QUIZ, "Quiz sửa lại.")
    assert (status(course, READING), status(course, QUIZ)) == ("done", "needs_review")


def test_line_endings_do_not_expire_a_review(course):
    target = put(course, READING)
    assert review(course, READING, "pass") == 0
    target.write_bytes(target.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
    assert status(course, READING) == "done"


def test_changed_pm_scope_expires_the_review(course):
    approve(course, READING)
    data = yaml.safe_load(course.read_text(encoding="utf-8"))
    data["sessions"][1]["lessons"][0]["forbidden"] = ["Cấm thêm vòng lặp"]
    course.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    assert status(course, READING) == "needs_review"


def test_failed_review_shows_its_reason_and_reopens_after_a_rewrite(course, capsys):
    put(course, READING)
    assert review(course, READING, "fail", "Dùng vòng lặp") == 0
    block = next(b for b in ready(course, capsys) if b["id"] == READING)
    assert (block["status"], block["action"]) == ("review_failed", "fix")
    assert "Dùng vòng lặp" in block["first_error"]
    assert main(["status", str(course)]) == 1
    put(course, READING, "Đã sửa.")
    assert status(course, READING) == "needs_review"


def test_three_failures_need_a_person(course, capsys):
    for n in range(3):
        put(course, READING, f"Bản {n}")
        assert review(course, READING, "fail") == 0
    put(course, READING, "Bản 4")
    assert status(course, READING) == "needs_person"
    assert READING not in [b["id"] for b in ready(course, capsys)]
    assert main(["next", str(course)]) == 0
    assert READING in capsys.readouterr().out  # vẫn được nêu là đang chờ người
    assert review(course, READING, "pass", by="người dùng") == 0
    assert status(course, READING) == "done"


def test_needs_person_works_even_before_the_gate_passes(course):
    put(course, READING, "HỎNG")
    assert review(course, READING, "needs-person") == 0
    assert status(course, READING) == "needs_person"


def test_inputs_are_checked(course, capsys):
    put(course, READING)
    assert review(course, READING, "fail", note="") == 1
    assert review(course, READING, "pass", by=" ") == 1
    assert review(course, "s99/x", "pass") == 1
    assert "s99/x" in capsys.readouterr().err


def test_old_specs_do_not_need_reviews(tmp_path, capsys):
    spec = write_yaml(make_course_tree(tmp_path, VALID), VALID)
    reading = spec.parent / "Session 01 - Ly thuyet" / "Lesson 01 - Tong quan" / "reading"
    reading.mkdir()
    (reading / "reading.html").write_text("<p>x</p>", encoding="utf-8")
    assert status(spec, "s01/l01/reading") == "done"
    assert review(spec, "s01/l01/reading", "pass") == 1


def test_cached_next_sees_a_new_review(course, capsys):
    put(course, READING)
    ready(course, capsys)
    assert review(course, READING, "pass") == 0
    assert READING not in [b["id"] for b in ready(course, capsys, "--cached")]
