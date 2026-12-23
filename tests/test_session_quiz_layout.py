"""Quiz buổi KS26: bộ nào cho buổi nào, tệp ghi ra, số gạch đầu dòng gợi ý và prompt quiz."""
from __future__ import annotations

import openpyxl
import pytest

from cli.commands import workflow_cmd
from core import quiz_engine
from core.harness.quiz_rules import SESSION_IMPORT_HEADERS, SESSION_IMPORT_SHEET
from core.harness.reading_questions_rules import validate_reading_questions_md
from tests.test_existing_content import OLD_MD, _setup, _write


def _pm():
    titles = ("Định hướng môn học", "Biến", "Thực hành biến", "Vòng lặp", "Mini project quản lý điểm", "Thi cuối môn")
    return [
        {"session_id": f"Session {n:02d}", "title": title, "details": "", "lessons": [
            {"lesson_id": "Lesson 01", "title": f"Bài của {title}", "details": ""}]}
        for n, title in enumerate(titles, 1)
    ]


def _run(tmp_path, monkeypatch, session="all", force=False, prepare=None):
    course, calls, args = _setup(tmp_path, monkeypatch, "quiz", force=force)
    monkeypatch.setattr(workflow_cmd, "parse_all_sessions", lambda p: _pm())
    # Buổi thực hành, mini project và thi có bộ sinh riêng (gọi LLM), không thuộc phạm vi các test này.
    for target in ("agents.creators.practice_package_creator.generate_practice_suite",
                   "agents.practice_agents.generate_practice_session_exercises",
                   "agents.creators.mini_project_creator.generate_mini_project_package",
                   "agents.project_agents.generate_mini_project_session",
                   "agents.exam_agents.generate_exam_session"):
        monkeypatch.setattr(target, lambda **k: {})
    args.session = session
    if prepare:
        prepare(course)
    before = _quiz_files(course)
    workflow_cmd.execute_course_workflow(args)
    generated = [(name, sid) for name, sid, _ in calls if name.endswith("_quiz") and name != "quiz"]
    return course, generated, _quiz_files(course) - before


def _quiz_files(course) -> set[str]:
    """Tệp trong các thư mục quiz buổi (đường dẫn tương đối với môn)."""
    return {
        p.relative_to(course).as_posix()
        for kind in ("entrance_quiz", "exit_quiz") for p in course.glob(f"*/{kind}/**/*") if p.is_file()
    }


def test_session_quiz_sets():
    from core.session_types import session_quiz_sets

    pm = _pm()
    assert [session_quiz_sets(pm, s["session_id"]) for s in pm] == [
        (), ("exit_quiz",), (), ("entrance_quiz", "exit_quiz"), (), ()]
    assert session_quiz_sets(pm, "Session 99") == ()


def test_only_theory_sessions_get_quizzes(tmp_path, monkeypatch):
    _, generated, _ = _run(tmp_path, monkeypatch)
    assert generated == [("exit_quiz", "Session 02"), ("entrance_quiz", "Session 04"), ("exit_quiz", "Session 04")]


def test_filtered_run_still_has_entrance(tmp_path, monkeypatch):
    _, generated, _ = _run(tmp_path, monkeypatch, session="Session 04")
    assert generated == [("entrance_quiz", "Session 04"), ("exit_quiz", "Session 04")]


def test_session_quiz_files_written(tmp_path, monkeypatch):
    course, _, new = _run(tmp_path, monkeypatch, session="Session 04")
    assert new == {f"Session 04/{kind}/{kind}.{ext}" for kind in ("entrance_quiz", "exit_quiz") for ext in ("md", "xlsx")}
    for kind, label in (("entrance_quiz", "đầu giờ"), ("exit_quiz", "cuối giờ")):
        folder = course / "Session 04" / kind
        sheet = openpyxl.load_workbook(folder / f"{kind}.xlsx")[SESSION_IMPORT_SHEET]
        rows = list(sheet.iter_rows(values_only=True))
        assert rows[0] == SESSION_IMPORT_HEADERS and len(rows[0]) == 14 and len(rows) == 46
        md = (folder / f"{kind}.md").read_text(encoding="utf-8")
        assert md.startswith(f"# Quiz {label}: Vòng lặp") and md.count("### Câu ") == 45


@pytest.mark.parametrize("force", [False, True])
def test_no_stale_files_deleted_from_user_folder(tmp_path, monkeypatch, capsys, force):
    names = ("entrance_quiz.md", "entrance_quiz.ban_cu.xlsx", "entrance_quiz_backup.xlsx",
             "Session02_Quizz_Dau_Gio.xlsx", "ghi_chu.txt")

    def prepare(course):
        for session in ("Session 02", "Session 04"):
            for name in names[1:]:
                _write(course / session / "entrance_quiz" / name, "của người dùng")
        _write(course / "Session 02" / "entrance_quiz" / names[0], OLD_MD)

    course, generated, _ = _run(tmp_path, monkeypatch, force=force, prepare=prepare)

    assert ("entrance_quiz", "Session 02") not in generated
    for name in names:
        assert (course / "Session 02" / "entrance_quiz" / name).exists(), name
    for name in names[1:]:
        assert (course / "Session 04" / "entrance_quiz" / name).read_text(encoding="utf-8") == "của người dùng"
    assert (course / "Session 02" / "entrance_quiz" / names[0]).read_bytes() == OLD_MD.encode("utf-8")
    out = capsys.readouterr().out
    assert "Session 02" in out and "entrance_quiz" in out and "không xóa" in out


def _md(bullets: int) -> str:
    hint = "".join(f"> - Ý thứ {i}.\n" for i in range(1, bullets + 1))
    blocks = "".join(
        f"### Câu {n}: Dòng `total += price` làm gì?\n> **Gợi ý trả lời & Định hướng đáp án:**\n{hint}\n---\n\n"
        for n in (1, 2, 3))
    return "# Bộ câu hỏi kiểm tra bài đọc (Reading Comprehension Questions)\n\n" + blocks


@pytest.mark.parametrize("bullets, ok", [(1, False), (2, True), (3, True), (4, False)])
def test_hint_bullets(bullets, ok):
    errors, _ = validate_reading_questions_md(_md(bullets), None)
    assert (errors == []) is ok, errors
    assert ok or any("2-3 dòng gạch đầu dòng" in e for e in errors)


def test_quiz_prompts_state_30_seconds_and_ai_level_0(monkeypatch):
    from core.prompts import render_prompt

    session_prompts = []
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    monkeypatch.setattr("core.llm.call_llm", lambda **kw: session_prompts.append(kw["system_prompt"]) or "[]")
    quiz_engine.generate_quiz_batch_via_llm("Biến", "python/core", 1, "APPLICATION", "BAI_MOI", 1)
    lesson = render_prompt("quiz_creator.j2", {"tech_stack": "python/core", "lang_tag": "python"})
    for prompt in (session_prompts[0], lesson):
        assert "30 seconds" in prompt and "level AI-0" in prompt
    assert "Level AI-0" in render_prompt("reading_questions_system.j2", {"tech_stack": "python/core"})
