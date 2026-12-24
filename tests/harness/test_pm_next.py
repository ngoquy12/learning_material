"""`plan`, `next`, `status` với đặc tả tạo từ PM; cổng kiểm được thay bằng bản giả."""
from __future__ import annotations

import json

import pytest

from core.harness import state as st
from core.harness.cli import main
from core.harness.course_spec import load_spec
from core.harness.findings import Finding, GateResult, Report
from core.harness.planner import build_tasks
from core.harness.pm_spec import init_from_pm
from tests.harness._course_spec_samples import VALID, make_course_tree, write_yaml
from tests.harness._pm_samples import STANDARD, fill_titles, row, theory, write_pm


@pytest.fixture(autouse=True)
def _state_root(tmp_path, monkeypatch):
    monkeypatch.setattr(st, "STATE_ROOT", tmp_path / "state_root")

    def fake(target, opts):
        path = target if target.is_file() else next(p for p in target.iterdir() if p.suffix == ".md")
        bad = "HỎNG" in path.read_text(encoding="utf-8")
        return Report("p", [GateResult("k", "p", "k", findings=[Finding("error", "k", "sai")] if bad else [])], "t")

    monkeypatch.setattr(st, "verify_path", fake)


@pytest.fixture
def course(tmp_path):
    path = init_from_pm(write_pm(tmp_path / "pm.xlsx"), tmp_path / "mon").path
    fill_titles(path)
    return path


def put(spec_path, task_id, text="Nội dung thật."):
    """Ghi học liệu giả vào đúng đích của một việc."""
    task = next(t for t in build_tasks(load_spec(spec_path), spec_path.parent) if t.id == task_id)
    target = spec_path.parent / task.target_hint
    if not target.suffix:
        target = target / "quiz.md"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(f"<p>{text}</p>\n", encoding="utf-8")
    return target


def approve(spec_path, *ids):
    for i in ids:
        put(spec_path, i)
        assert main(["review", str(spec_path), i, "--result", "pass", "--by", "agent-b"]) == 0


def ready(spec_path, capsys, *extra):
    capsys.readouterr()
    assert main(["next", str(spec_path), "--json", *extra]) == 0
    return json.loads(capsys.readouterr().out)["tasks"]


def test_next_waits_for_english_titles(tmp_path, capsys):
    path = init_from_pm(write_pm(tmp_path / "pm.xlsx"), tmp_path / "mon").path
    assert main(["next", str(path)]) == 1
    err = capsys.readouterr().err
    assert "title_en" in err and "Session 02 / Lesson 01" in err


def test_task_ids_follow_pm_numbers(tmp_path):
    path = init_from_pm(write_pm(tmp_path / "pm.xlsx", [*theory(2, "A", 1), *theory(5, "B", 1)]), tmp_path / "mon").path
    fill_titles(path)
    assert {t.id.split("/")[0] for t in build_tasks(load_spec(path), path.parent)} == {"s02", "s05"}


def test_first_task_is_a_reading_with_its_pm_brief(course, capsys):
    first = ready(course, capsys)[0]
    assert first["id"] == "s01/l01/reading" and first["action"] == "write"
    block = next(b for b in ready(course, capsys) if b["id"] == "s02/l01/reading")
    brief = block["brief"]
    assert brief["tech_stack"] == "Python 3.12"
    assert brief["lessons"][0]["details"] == "Chi tiết 2.1"
    assert brief["lessons"][0]["expected_output"] == "Làm được 2.1"
    assert block["forbidden"] == ["Cấm 2.1"]
    names = [p.rsplit("/", 1)[-1] for p in brief["experience_files"]]
    assert names == ["common.md", "ks26.md", "python.md"]
    assert main(["next", str(course)]) == 0
    out = capsys.readouterr().out
    assert "Chi tiết 2.1" in out and "Làm được 2.1" in out and "common.md" in out


def test_profile_is_named_for_a_known_course(tmp_path, capsys):
    path = init_from_pm(write_pm(tmp_path / "PM_IT301.xlsx"), tmp_path / "IT301").path
    fill_titles(path)
    assert ready(path, capsys)[0]["brief"]["profile"].endswith("ho_so_mon/thuat_toan_python.md")


def test_one_lesson_is_finished_before_the_next(course, capsys):
    approve(course, "s02/l01/reading")
    ids = [b["id"] for b in ready(course, capsys) if b["id"].startswith("s02")]
    assert ids == ["s02/l01/quiz_lesson", "s02/l01/reading_questions", "s02/l02/reading"]
    assert [b["id"] for b in ready(course, capsys, "--only", "s02/l01")] == ids[:2]


def test_session_quiz_waits_for_readings_of_both_sessions(course):
    tasks = {t.id: t for t in build_tasks(load_spec(course), course.parent)}
    assert "s02/entrance_quiz" not in tasks
    assert tasks["s02/exit_quiz"].depends_on == ["s02/l01/reading", "s02/l02/reading"]
    assert tasks["s04/entrance_quiz"].depends_on == [
        "s02/l01/reading", "s02/l02/reading", "s04/l01/reading", "s04/l02/reading"]


def test_session_quiz_brief_lists_old_and_new_lessons(course, capsys):
    approve(course, *(f"s{s}/l{l}/reading" for s in ("02", "04") for l in ("01", "02")))
    brief = next(b for b in ready(course, capsys) if b["id"] == "s04/entrance_quiz")["brief"]
    assert [l["title"] for l in brief["lessons"]] == ["Bài 4.1", "Bài 4.2"]
    assert [l["title"] for l in brief["previous_lessons"]] == ["Bài 2.1", "Bài 2.2"]


def test_without_scope_the_brief_lists_learned_and_later_lessons(tmp_path, capsys):
    rows = [*theory(2, "A", forbidden="", allowed=""), *theory(4, "B", forbidden="", allowed="")]
    path = init_from_pm(write_pm(tmp_path / "pm.xlsx", rows), tmp_path / "mon").path
    fill_titles(path)
    brief = next(b for b in ready(path, capsys) if b["id"] == "s02/l02/reading")["brief"]
    assert brief["learned"] == ["Bài 2.1"] and brief["not_yet"] == ["Bài 4.1", "Bài 4.2"]


@pytest.mark.parametrize("name, text", [
    ("slides.html", "<!-- khung -->"), ("lab_guide.md", "# Lab\n"), ("reading.html", "<!-- khung -->\n")])
def test_skeleton_files_are_missing_for_every_kind(tmp_path, name, text):
    (tmp_path / name).write_text(text, encoding="utf-8")
    assert st._is_empty(tmp_path / name)
    assert st._is_empty(tmp_path)


def test_skeleton_slides_are_not_done_in_an_old_spec(tmp_path):
    course = make_course_tree(tmp_path, VALID)
    slides = course / "Session 01 - Ly thuyet" / "Bài giảng trên lớp"
    slides.mkdir()
    (slides / "slides.html").write_text("<!-- khung -->", encoding="utf-8")
    snap = st.compute_status(write_yaml(course, VALID), verify=st.verify_path)
    assert snap.tasks["s01/slide_html"].status == "missing"


def test_unsupported_sessions_keep_the_course_unfinished(tmp_path, capsys):
    path = init_from_pm(write_pm(tmp_path / "pm.xlsx", [STANDARD[0], row("Session 03", "Thực hành", "Thực hành biến")]),
                        tmp_path / "mon").path
    fill_titles(path)
    approve(path, "s01/l01/reading")
    capsys.readouterr()
    assert main(["status", str(path)]) == 4
    out = capsys.readouterr().out
    assert "Chưa hỗ trợ" in out and "Session 03" in out
    assert main(["next", str(path)]) == 0
    out = capsys.readouterr().out
    assert "Mọi nhiệm vụ đã xong" not in out and "Session 03" in out


def test_theory_session_without_lessons_is_not_silently_complete(tmp_path):
    path = init_from_pm(write_pm(tmp_path / "pm.xlsx", [STANDARD[0], row("Session 02", "Lý thuyết", "Biến")]),
                        tmp_path / "mon").path
    fill_titles(path)
    assert any("Session 02" in u for u in st.compute_status(path, verify=st.verify_path).unsupported)
