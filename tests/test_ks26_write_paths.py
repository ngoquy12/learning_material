"""Đường ghi, đường đọc học liệu dùng tên thư mục và tên tệp KS26 (core/course_layout.py)."""
from __future__ import annotations

import zipfile
from argparse import Namespace
from pathlib import Path

import openpyxl
import pytest

from agents.creators.lab_guide_creator import _read_one_reading
from agents.creators.slide_deck_creator import read_lesson_reading
from cli.commands import workflow_cmd
from core.course_migration import find_retired_folders
from core.lesson_summary import session_reading_digest
from core.scorm_exporter import export_scorm_package
from scripts.scaffold_course_resources import scaffold_course_resources
from tests.test_session_quiz_markdown import make_questions

READING = "<html><body><article><h2>Biến</h2><p>" + "Biến lưu dữ liệu của chương trình. " * 40 + "</p></article></body></html>"


def _files(root: Path) -> set[str]:
    return {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}


def test_readers_find_the_lesson_in_the_reading_folder(tmp_path):
    lesson = tmp_path / "Session 01 - Variables" / "Lesson 01 - Declaring"
    (lesson / "reading").mkdir(parents=True)
    (lesson / "reading" / "reading.html").write_text(READING, encoding="utf-8")
    (lesson / "lesson_quiz").mkdir()
    (lesson / "lesson_quiz" / "quiz.json").write_text("[1]", encoding="utf-8")

    assert "Biến lưu dữ liệu" in session_reading_digest(lesson.parent)
    assert "Biến lưu dữ liệu" in _read_one_reading(lesson, 5000)
    assert "Biến lưu dữ liệu" in read_lesson_reading(lesson)

    package = tmp_path.parent / f"{tmp_path.name}.zip"
    export_scorm_package(str(tmp_path), "Mon", str(package))
    with zipfile.ZipFile(package) as zf:
        base = "course/Session 01 - Variables/Lesson 01 - Declaring"
        assert "Biến lưu dữ liệu" in zf.read(f"{base}/reading.html").decode("utf-8")
        assert zf.read(f"{base}/quiz.json") == b"[1]"


def _pm(path: Path, rows) -> Path:
    wb = openpyxl.Workbook()
    ws = wb.active
    for offset, (session, kind, title, lesson) in enumerate(rows):
        for column, value in ((1, session), (2, kind), (4, title), (5, lesson)):
            ws.cell(6 + offset, column, value)
    wb.save(path)
    return path


def test_scaffold_creates_the_new_tree(tmp_path):
    pm = _pm(tmp_path / "PM.xlsx", [("Session 01", "Lý thuyết", "Biến", "Khai báo biến"),
                                    ("Session 02", "Lý thuyết", "Vòng lặp", "Vòng lặp for")])
    root = tmp_path / "mon"
    scaffold_course_resources(str(pm), str(root))

    session = root / "Session 01 - Biến"
    files = _files(session)
    # Buổi lý thuyết đầu tiên chỉ có khung bộ cuối giờ; buổi sau có cả hai bộ.
    assert {"exit_quiz/exit_quiz.md", "exit_quiz/exit_quiz.json"} <= files
    assert not (session / "entrance_quiz").exists()
    second = _files(root / "Session 02 - Vòng lặp")
    for kind in ("entrance_quiz", "exit_quiz"):
        assert {f"{kind}/{kind}.md", f"{kind}/{kind}.json"} <= second
    lesson = "Lesson 01 - Khai báo biến"
    assert {f"{lesson}/reading/reading.html", f"{lesson}/reading_questions/reading_questions.md",
            f"{lesson}/lesson_quiz/quiz.md", f"{lesson}/lesson_quiz/quiz.json"} <= files
    assert not (session / "Quizz session").exists()
    assert find_retired_folders(root) == []


def _course():
    return [
        {"session_id": f"Session {n:02d}", "title": title, "details": "", "lessons": [
            {"lesson_id": "Lesson 01", "title": lesson, "details": ""}]}
        for n, title, lesson in ((1, "Biến", "Khai báo biến"), (2, "Vòng lặp", "Vòng lặp for"))
    ]


_LESSON_QUIZ = [{"question": f"Câu hỏi số {i}?", "options": ["a", "b", "c", "d"], "correct_option_index": 0,
                 "explanation": "Vì vậy."} for i in range(5)]


class _FakeWorkflow:
    def run(self, state):
        state.update(html_content=READING, quiz_json=list(_LESSON_QUIZ),
                     reading_questions_markdown="# Câu hỏi")
        return state


def _quiz_with_flag(**kwargs):
    questions = make_questions()
    questions[0]["needs_review"] = True
    questions[0]["explanation_answer_1"] = "Theo bài giảng, sum cộng mọi phần tử."  # vi phạm thật: kiểm lại vẫn không đạt
    return questions


def test_pipeline_runs_twice_on_one_course(tmp_path, monkeypatch):
    """Lần chạy đầu chỉ tạo tên mới, nên lần chạy sau không bị chặn vì tên cũ."""
    pm = tmp_path / "Mon.xlsx"
    pm.write_bytes(b"")
    course = tmp_path / "output" / "pms" / "Mon"
    # Tệp còn sót trong thư mục đầu giờ của buổi lý thuyết đầu tiên: pipeline không xóa gì, cũng không sinh bộ đó.
    stale = course / "Session 01" / "entrance_quiz"
    stale.mkdir(parents=True)
    for name in ("entrance_quiz.md", "entrance_quiz.needs_review.json"):
        (stale / name).write_text("# Quizz đầu giờ", encoding="utf-8")

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(workflow_cmd, "handle_approval_command", lambda a: False)
    monkeypatch.setattr(workflow_cmd, "handle_xapi_ingest", lambda a: False)
    monkeypatch.setattr(workflow_cmd, "parse_all_sessions", lambda p: _course())
    monkeypatch.setattr(workflow_cmd, "translate_course_titles", lambda s, c, llm=None: {})
    monkeypatch.setattr(workflow_cmd, "compile_learning_content_workflow", _FakeWorkflow)
    monkeypatch.setattr(workflow_cmd, "set_cache_namespace_prefix", lambda name: None)
    monkeypatch.setattr(workflow_cmd, "stamp_course_version", lambda *a: None)
    monkeypatch.setattr(workflow_cmd, "write_review_dashboard", lambda *a: None)
    monkeypatch.setattr(workflow_cmd, "is_session_asset_locked", lambda *a: False)
    monkeypatch.setattr("core.persistence.load_checkpoint", lambda key: None)
    monkeypatch.setattr("core.quiz_engine.generate_entrance_quiz", _quiz_with_flag)
    monkeypatch.setattr("core.quiz_engine.generate_exit_quiz", _quiz_with_flag)
    args = Namespace(pm=str(pm), cache_stats=False, scorm=False, obsidian=False, scaffold=False, parts="html,quiz",
                     session="all", lesson="", domain="auto", tech_stack="python", approve_pm=True, force=False)

    workflow_cmd.execute_course_workflow(args)
    first = _files(course)
    workflow_cmd.execute_course_workflow(args)  # sys.exit nếu môn bị coi là còn tên cũ

    assert find_retired_folders(course) == []
    assert _files(course) == first
    for session, kinds in (("Session 01", ("exit_quiz",)), ("Session 02", ("entrance_quiz", "exit_quiz"))):
        for kind in kinds:
            assert {p.name for p in (course / session / kind).iterdir()} == {
                f"{kind}.md", f"{kind}.xlsx", f"{kind}.needs_review.json"}
    assert {p.name for p in stale.iterdir()} == {"entrance_quiz.md", "entrance_quiz.needs_review.json"}
    assert (stale / "entrance_quiz.md").read_text(encoding="utf-8") == "# Quizz đầu giờ"
    assert "Session 02/Lesson 01/lesson_quiz/lesson_quiz_s02_l01.xlsx" in first
    assert "Session 02/Lesson 01/reading/reading.html" in first
    assert "Session 02/Lesson 01/reading_questions/reading_questions.md" in first


class _PublishingWorkflow(_FakeWorkflow):
    def run(self, state):
        state = super().run(state)
        state["artifacts_status"].update(html="Approved", quiz="Approved", reading_questions="Approved", session="PUBLISHED")
        return state


def _run_with_checkpoints(tmp_path, monkeypatch, generate):
    """Lượt chạy có điểm lưu trong bộ nhớ, chỉ xét quiz cuối giờ của Session 01."""
    pm = tmp_path / "Mon.xlsx"
    pm.write_bytes(b"")
    store = {}
    monkeypatch.chdir(tmp_path)
    for name, value in (("handle_approval_command", lambda a: False), ("handle_xapi_ingest", lambda a: False),
                        ("parse_all_sessions", lambda p: _course()), ("translate_course_titles", lambda s, c, llm=None: {}),
                        ("compile_learning_content_workflow", _PublishingWorkflow), ("set_cache_namespace_prefix", lambda name: None),
                        ("stamp_course_version", lambda *a: None), ("write_review_dashboard", lambda *a: None),
                        ("is_session_asset_locked", lambda *a: False)):
        monkeypatch.setattr(workflow_cmd, name, value)
    monkeypatch.setattr("core.persistence.load_checkpoint", store.get)
    monkeypatch.setattr("core.persistence.save_checkpoint", store.__setitem__)
    monkeypatch.setattr("core.quiz_engine.generate_entrance_quiz", generate)
    monkeypatch.setattr("core.quiz_engine.generate_exit_quiz", generate)
    args = Namespace(pm=str(pm), cache_stats=False, scorm=False, obsidian=False, scaffold=False, parts="html,quiz",
                     session="Session 01", lesson="", domain="auto", tech_stack="python", approve_pm=True, force=False)
    return lambda: workflow_cmd.execute_course_workflow(args), tmp_path / "output" / "pms" / "Mon" / "Session 01"


def test_untouched_session_quiz_draft_is_regenerated_and_archived(tmp_path, monkeypatch):
    drafts = [_quiz_with_flag(), make_questions()]
    run, session = _run_with_checkpoints(tmp_path, monkeypatch, lambda **kw: drafts.pop(0))
    assert run() == 1
    old = (session / "exit_quiz" / "exit_quiz.md").read_bytes()
    assert run() == 0 and drafts == []
    assert (session / "legacy" / "exit_quiz" / "exit_quiz.md").read_bytes() == old
    assert {p.name for p in (session / "exit_quiz").iterdir()} == {"exit_quiz.md", "exit_quiz.xlsx"}


def test_hand_edited_session_quiz_draft_is_only_reviewed_again(tmp_path, monkeypatch):
    drafts = [_quiz_with_flag()]
    run, session = _run_with_checkpoints(tmp_path, monkeypatch, lambda **kw: drafts.pop(0))
    assert run() == 1
    folder = session / "exit_quiz"
    fixed = make_questions()
    fixed[0]["explanation_answer_1"] = "Đúng vì hàm sum cộng mọi phần tử lại."
    bad = [dict(q) for q in fixed]
    bad[1]["answer_4"] = "Không đáp án nào đúng"
    from core.quiz_excel import write_session_quiz_set

    for questions, code in ((bad, 1), (fixed, 0)):
        write_session_quiz_set(questions, folder / "exit_quiz.xlsx", folder / "exit_quiz.md", "Quiz cuối giờ")
        (folder / "exit_quiz.needs_review.json").write_text('{"needs_review": true}', encoding="utf-8")
        before = {p.name: p.read_bytes() for p in folder.glob("exit_quiz.[mx]*")}
        assert run() == code  # generate_exit_quiz hết bản trả về: gọi tới là IndexError
        assert {p.name: p.read_bytes() for p in folder.glob("exit_quiz.[mx]*")} == before
        assert (folder / "exit_quiz.needs_review.json").exists() == bool(code)
    assert not (session / "legacy").exists()
