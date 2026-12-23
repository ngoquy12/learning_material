"""Chặn môn còn tên thư mục cũ và chuyển đổi có hoàn tác (tên KS26 đợt 1)."""
from __future__ import annotations

import json
import shutil
from argparse import Namespace
from pathlib import Path

import pytest

from cli.commands import workflow_cmd
from core import course_migration as cm
from core.course_layout import LayoutError, to_long_path
from core.harness.quiz_rules import needs_review_path
from scripts import migrate_course_to_ks26 as script

FILES = {
    "Session 01 - Intro/Quizz session/quizz_dau_gio.md": b"dau",
    "Session 01 - Intro/Quizz session/Session01._Quizz_Dau_Gio_Intro.xlsx": b"dau-x",
    "Session 01 - Intro/Quizz session/quizz_cuoi_gio.md": b"cuoi",
    "Session 01 - Intro/Quizz session/Session01._Quizz_Cuoi_Gio_Intro.xlsx": b"cuoi-x",
    "Session 01 - Intro/Quizz session/Session01._Quizz_Cuoi_Gio_Intro.needs_review.json": b"cuoi-nr",
    "Session 01 - Intro/Quizz session/ghi_chu.md": b"note",
    "Session 01 - Intro/Bài tập/bai_1.md": b"bt",
    "Session 01 - Intro/Bài giảng trên lớp/slides.html": b"slide",
    "Session 01 - Intro/Câu hỏi Quizz/quiz.json": b"session-level",
    "Session 01 - Intro/Lesson 01 - A/Bài đọc/reading.html": b"html",
    "Session 01 - Intro/Lesson 01 - A/Bài đọc/images/a.png": b"png",
    "Session 01 - Intro/Lesson 01 - A/Câu hỏi bài đọc/reading_questions.md": b"rq",
    "Session 01 - Intro/Lesson 01 - A/Quizz lesson/quiz.json": b"[1]",
    "Session 01 - Intro/Lesson 01 - A/Quizz lesson/Quizz_Session01_Lesson01.xlsx": b"lq",
    "Session 01 - Intro/Lesson 01 - A/Quizz lesson/Quizz_Session01_Lesson01.needs_review.json": b"lq-nr",
    "Session 01 - Intro/Lesson 02 - B/Câu hỏi Quizz/quiz.json": b"old",
}


def _write(root: Path, files: dict) -> None:
    for rel, data in files.items():
        path = to_long_path(root / rel)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)


def _tree(root: Path) -> dict:
    long_root = to_long_path(root)
    return {p.relative_to(long_root).as_posix(): p.read_bytes() if p.is_file() else None
            for p in long_root.rglob("*") if p.name != cm.JOURNAL_NAME}


@pytest.fixture
def course(tmp_path):
    course_dir = tmp_path / "mon"
    _write(course_dir, FILES)
    (course_dir / "Session 01 - Intro" / "Lesson 02 - B" / "Bài đọc").mkdir()
    return course_dir


def _apply(course_dir: Path) -> Path:
    return cm.apply_migration(course_dir, cm.plan_migration(course_dir))


S1 = "Session 01 - Intro"


def test_find_retired_folders(course):
    found = {p.relative_to(course).as_posix() for p in cm.find_retired_folders(course)}
    assert found == {
        f"{S1}/Quizz session", f"{S1}/Lesson 01 - A/Bài đọc", f"{S1}/Lesson 01 - A/Câu hỏi bài đọc",
        f"{S1}/Lesson 01 - A/Quizz lesson", f"{S1}/Lesson 02 - B/Câu hỏi Quizz", f"{S1}/Lesson 02 - B/Bài đọc"}


def test_plan_is_dry_run(course):
    before = _tree(course)
    plan = cm.plan_migration(course)
    assert plan.moves and not plan.conflicts
    assert any("ghi_chu.md" in note for note in plan.notes)
    assert _tree(course) == before
    assert not (course / cm.JOURNAL_NAME).exists()


def test_apply_renames_and_splits_session_quiz(course):
    journal = _apply(course)
    s1, l1 = course / S1, course / S1 / "Lesson 01 - A"
    for rel in ("entrance_quiz/entrance_quiz.xlsx", "entrance_quiz/entrance_quiz.md",
                "exit_quiz/exit_quiz.xlsx", "exit_quiz/exit_quiz.md"):
        assert (s1 / rel).exists(), rel
    assert (l1 / "lesson_quiz/lesson_quiz_s01_l01.xlsx").read_bytes() == b"lq"
    assert (l1 / "reading/images/a.png").read_bytes() == b"png"
    assert (l1 / "reading_questions/reading_questions.md").exists()
    assert not (s1 / "Quizz session").exists() and not (l1 / "Bài đọc").exists()
    assert not (s1 / "Lesson 02 - B" / "Bài đọc").exists()
    assert cm.find_retired_folders(course) == []
    cm.ensure_ks26_layout(course)
    entries = json.loads(journal.read_text(encoding="utf-8"))["moves"]
    assert entries and all(not Path(p).is_absolute() for pair in entries for p in pair)


def test_needs_review_marker_follows_file(course):
    _apply(course)
    s1 = course / S1
    lesson_xlsx = s1 / "Lesson 01 - A/lesson_quiz/lesson_quiz_s01_l01.xlsx"
    assert needs_review_path(lesson_xlsx).read_bytes() == b"lq-nr"
    assert needs_review_path(s1 / "exit_quiz/exit_quiz.xlsx").read_bytes() == b"cuoi-nr"


def test_merge_two_old_dirs_and_file_conflict(tmp_path):
    lesson = tmp_path / "mon" / S1 / "Lesson 01 - A"
    _write(lesson, {"Bài đọc/reading.html": b"1", "Bai doc/reading.md": b"2"})
    course_dir = tmp_path / "mon"
    plan = cm.plan_migration(course_dir)
    assert not plan.conflicts
    assert {m.target.parent.name for m in plan.moves} == {"reading"}

    _write(lesson, {"Bai doc/reading.html": b"3"})
    before = _tree(course_dir)
    plan = cm.plan_migration(course_dir)
    assert len(plan.conflicts) == 1 and "reading.html" in plan.conflicts[0]
    with pytest.raises(LayoutError):
        cm.apply_migration(course_dir, plan)
    assert _tree(course_dir) == before
    assert not (course_dir / cm.JOURNAL_NAME).exists()


def test_existing_target_is_a_conflict(course):
    _write(course / S1, {"Lesson 01 - A/reading/reading.html": b"new"})
    before = _tree(course)
    plan = cm.plan_migration(course)
    assert len(plan.conflicts) == 1
    assert script.main([str(course), "--apply"]) == 1
    assert _tree(course) == before


def test_file_in_place_of_target_folder_is_a_conflict(course):
    _write(course / S1, {"entrance_quiz": b"tep"})
    before = _tree(course)
    plan = cm.plan_migration(course)
    assert plan.conflicts
    with pytest.raises(LayoutError):
        cm.apply_migration(course, plan)
    assert _tree(course) == before


def test_file_and_folder_of_same_name_is_a_conflict(tmp_path):
    course_dir = tmp_path / "mon"
    _write(course_dir / S1, {"Lesson 01 - A/Bài đọc/images": b"tep", "Lesson 01 - A/Bai doc/images/a.png": b"png"})
    before = _tree(course_dir)
    with pytest.raises(LayoutError):
        _apply(course_dir)
    assert _tree(course_dir) == before


def test_undo_with_file_in_place_of_old_folder_changes_nothing(course):
    _apply(course)
    _write(course / S1, {"Quizz session": b"chan"})
    before = _tree(course)
    with pytest.raises(LayoutError):
        cm.undo_migration(course)
    assert _tree(course) == before


def test_stale_plan_changes_nothing(course):
    plan = cm.plan_migration(course)
    _write(course / S1, {"exit_quiz/exit_quiz.md": b"moi"})
    before = _tree(course)
    with pytest.raises(LayoutError):
        cm.apply_migration(course, plan)
    assert _tree(course) == before


def test_older_lesson_quiz_name_migrates(course):
    _apply(course)
    assert (course / S1 / "Lesson 02 - B/lesson_quiz/quiz.json").read_bytes() == b"old"


def test_stage_2_and_3_folders_untouched(course):
    _apply(course)
    s1 = course / S1
    assert (s1 / "Bài tập/bai_1.md").exists() and (s1 / "Bài giảng trên lớp/slides.html").exists()
    assert (s1 / "Câu hỏi Quizz/quiz.json").exists()


def test_unclassified_session_quiz_goes_to_legacy(course):
    _apply(course)
    assert (course / S1 / "legacy/Quizz session/ghi_chu.md").read_bytes() == b"note"


def test_undo_restores_exact_tree_and_bytes(course):
    before = _tree(course)
    _apply(course)
    assert cm.undo_migration(course) == sum(1 for rel in FILES
                                            if not any(k in rel for k in ("Bài tập", "Bài giảng", "Intro/Câu hỏi Quizz")))
    assert _tree(course) == before
    assert not (course / cm.JOURNAL_NAME).exists()


def test_undo_after_partial_apply(course, monkeypatch):
    before = _tree(course)
    real, calls = Path.rename, []

    def rename(self, target):
        calls.append(self)
        if len(calls) == 3:
            raise PermissionError("tệp đang mở")
        return real(self, target)

    monkeypatch.setattr(Path, "rename", rename)
    with pytest.raises(PermissionError):
        _apply(course)
    monkeypatch.setattr(Path, "rename", real)
    assert cm.undo_migration(course) == 2
    assert _tree(course) == before


def test_second_apply_keeps_the_first_journal(course):
    before = _tree(course)
    _apply(course)
    _write(course / S1, {"Lesson 02 - B/Bài đọc/reading.html": b"them"})
    _apply(course)
    cm.undo_migration(course)
    after = _tree(course)
    assert after.pop(f"{S1}/Lesson 02 - B/Bài đọc/reading.html") == b"them"
    assert after == before


def test_undo_refuses_to_overwrite(course):
    _apply(course)
    _write(course / S1, {"Lesson 01 - A/Bài đọc/reading.html": b"moi"})
    before = _tree(course)
    with pytest.raises(LayoutError):
        cm.undo_migration(course)
    assert _tree(course) == before
    assert (course / cm.JOURNAL_NAME).exists()


def test_undo_skips_a_missing_file_and_restores_the_rest(course, capsys):
    before = _tree(course)
    _apply(course)
    lost_new = course / S1 / "Lesson 01 - A/reading/reading.html"
    lost_old, content = f"{S1}/Lesson 01 - A/Bài đọc/reading.html", lost_new.read_bytes()
    lost_new.unlink()

    assert script.main([str(course), "--undo"]) == 0
    out = capsys.readouterr().out
    assert "Lesson 01 - A/reading/reading.html" in out and "1 tệp không còn" in out
    assert _tree(course) == {rel: data for rel, data in before.items() if rel != lost_old}

    # Chạy lại khi tệp vẫn mất: không lỗi, không đổi gì, vẫn nói rõ tệp nào thiếu.
    again = _tree(course)
    assert script.main([str(course), "--undo"]) == 0
    assert "Đã trả 0 tệp" in capsys.readouterr().out
    assert _tree(course) == again

    # Tệp được khôi phục (thùng rác, bản sao lưu): chạy lại trả nốt về chỗ cũ và xóa nhật ký.
    lost_new.parent.mkdir(parents=True, exist_ok=True)
    lost_new.write_bytes(content)
    assert cm.undo_migration(course) == 1
    assert _tree(course) == before
    assert not lost_new.parent.exists()


def test_apply_again_after_a_partial_undo_can_be_undone(course):
    _apply(course)
    (course / S1 / "Lesson 01 - A/reading/reading.html").unlink()
    cm.undo_migration(course)
    before = _tree(course)
    _apply(course)
    cm.undo_migration(course)
    assert _tree(course) == before


def test_undo_without_journal(course):
    with pytest.raises(LayoutError):
        cm.undo_migration(course)
    assert script.main([str(course), "--undo"]) == 1


def test_script_dry_run_apply_undo(course, capsys):
    before = _tree(course)
    assert script.main([str(course)]) == 0
    assert _tree(course) == before
    assert "lesson_quiz_s01_l01.xlsx" in capsys.readouterr().out
    assert script.main([str(course), "--apply"]) == 0
    assert (course / S1 / "entrance_quiz").is_dir()
    assert script.main([str(course), "--undo"]) == 0
    assert _tree(course) == before
    assert script.main([str(course / "khong_co")]) == 1


def test_paths_over_260_characters(tmp_path):
    course_dir = tmp_path / ("c" * max(1, 190 - len(str(tmp_path))))
    lesson = f"Session 01 - {'x' * 60}/Lesson 01 - {'y' * 60}"
    try:
        _write(course_dir, {f"{lesson}/Bài đọc/reading.html": b"dai",
                            f"{lesson}/Quizz lesson/Quizz_Session01_Lesson01.xlsx": b"lq"})
        assert len(str(course_dir / lesson)) > 260
        before = _tree(course_dir)
        with pytest.raises(cm.LegacyLayoutError):
            cm.ensure_ks26_layout(course_dir)
        _apply(course_dir)
        new = to_long_path(course_dir / lesson)
        assert (new / "reading/reading.html").read_bytes() == b"dai"
        assert (new / "lesson_quiz/lesson_quiz_s01_l01.xlsx").is_file()
        assert cm.undo_migration(course_dir) == 2
        assert _tree(course_dir) == before
    finally:
        shutil.rmtree(to_long_path(course_dir), ignore_errors=True)


def test_pipeline_stops_before_llm(tmp_path, monkeypatch, capsys):
    def no_llm(*args, **kwargs):
        raise AssertionError("không được gọi LLM")

    course_dir = tmp_path / "output" / "pms" / "mon"
    _write(course_dir, {"PM.xlsx": b"pm", f"{S1}/Lesson 01 - A/Bài đọc/reading.html": b"html"})
    for target in ("core.llm.call_llm", "core.course_titles.call_llm"):
        monkeypatch.setattr(target, no_llm, raising=False)
    monkeypatch.setattr(workflow_cmd, "translate_course_titles", no_llm)
    monkeypatch.setattr(workflow_cmd, "parse_all_sessions",
                        lambda path: [{"session_id": "Session 01", "title": "Mở đầu", "lessons": []}])
    monkeypatch.chdir(tmp_path)
    before = _tree(tmp_path)
    args = Namespace(pm=str(course_dir / "PM.xlsx"), cache_stats=False, scorm=False, obsidian=False,
                     scaffold=False, parts="all", session="all", lesson="", domain="auto",
                     tech_stack="python", approve_pm=True, approve="", revoke="", xapi_ingest="")
    monkeypatch.setattr(workflow_cmd, "handle_approval_command", lambda a: False)
    monkeypatch.setattr(workflow_cmd, "handle_xapi_ingest", lambda a: False)
    with pytest.raises(SystemExit) as stop:
        workflow_cmd.execute_course_workflow(args)
    assert stop.value.code == 1
    out = capsys.readouterr().out
    assert "Bài đọc" in out and "migrate_course_to_ks26.py" in out
    assert _tree(tmp_path) == before


@pytest.mark.parametrize("name, kind", [("QuizCuoiGio.xlsx", "exit_quiz"), ("Quiz-Dau-Gio.xlsx", "entrance_quiz"),
                                        ("quiz dau gio.md", "entrance_quiz"), ("quizDauGioCuoiGio.md", None)])
def test_session_quiz_marks_without_underscore(tmp_path, name, kind):
    """Tên viết liền (CuoiGio, DauGio) vẫn nói rõ là bộ nào; không được đẩy vào legacy/. Có cả hai thì vẫn là không rõ."""
    _write(tmp_path, {f"Session 02 - A/Quizz session/{name}": b"x"})
    plan = cm.plan_migration(tmp_path)
    target = plan.moves[0].target
    assert target.parent.name == kind if kind else "legacy" in target.parts
