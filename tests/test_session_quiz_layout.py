"""Quiz buổi KS26: bộ nào cho buổi nào, tệp ghi ra, số gạch đầu dòng gợi ý và prompt quiz."""
from __future__ import annotations

import openpyxl
import pytest

from cli.commands import workflow_cmd
from core import quiz_engine
from core.course_layout import folder_name
from core.harness.quiz_rules import SESSION_IMPORT_HEADERS, SESSION_IMPORT_SHEET
from core.harness.reading_questions_rules import validate_reading_questions_md
from tests.test_existing_content import OLD_MD, _setup, _write
from tests.test_session_quiz_markdown import make_questions


def _pm():
    titles = ("Định hướng môn học", "Biến", "Thực hành biến", "Vòng lặp", "Mini project quản lý điểm", "Thi cuối môn")
    return [
        {"session_id": f"Session {n:02d}", "title": title, "details": "", "lessons": [
            {"lesson_id": "Lesson 01", "title": f"Bài của {title}", "details": ""}]}
        for n, title in enumerate(titles, 1)
    ]


def _run(tmp_path, monkeypatch, session="all", force=False, prepare=None, parts="quiz"):
    course, calls, args = _setup(tmp_path, monkeypatch, parts, force=force)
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


# ---------------------------------------------------------------- loại buổi khai báo trong PM quyết định


def _sessions(*rows):
    return [{"session_id": f"Session {n:02d}", "session_type": kind, "title": title, "lessons": [
        {"lesson_id": "Lesson 01", "title": f"Bài {n}", "details": ""}]} for n, (kind, title) in enumerate(rows, 1)]


def _sets(sessions):
    from core.session_types import session_quiz_sets

    return [session_quiz_sets(sessions, s["session_id"]) for s in sessions]


BOTH = [("exit_quiz",), ("entrance_quiz", "exit_quiz")]


@pytest.mark.parametrize("title", [
    "REST API best practice", "Luyện tập tư duy thuật toán", "Định hướng luồng dữ liệu trong React",
    "Thi công giao diện với lab thực tế", "Mini project quản lý điểm", "Thực hành tốt khi đặt tên",
])
@pytest.mark.parametrize("kind", ["Lý thuyết", "THEORY", "lý thuyết "])
def test_explicit_theory_type_beats_title_keywords(kind, title):
    from core.session_types import SessionType, detect_session_type, first_theory_lesson

    sessions = _sessions((kind, title), ("Lý thuyết", "Biến"))
    assert _sets(sessions) == BOTH
    assert detect_session_type(sessions[0]) is SessionType.THEORY
    assert first_theory_lesson(sessions) == ("Session 01", "Lesson 01")


@pytest.mark.parametrize("kind", [
    "Thực hành", "PRACTICE", "Kiểm tra", "Thi cuối môn", "Thi Giữa Môn", "Dự án", "Dự án cuối khóa", "Project",
    "Mini project", "MINI_PROJECT", "Hackathon", "Định hướng", "Orientation", "ORIENTATION", "FINAL_PROJECT",
])
def test_explicit_non_theory_type_with_neutral_title_has_no_quiz(kind):
    sessions = _sessions(("Lý thuyết", "Biến"), (kind, "Vòng lặp"), ("Lý thuyết", "Hàm"))
    assert _sets(sessions) == [("exit_quiz",), (), ("entrance_quiz", "exit_quiz")]


@pytest.mark.parametrize("kind", ["", "Buổi học"])
def test_missing_or_unknown_type_uses_title_keywords(kind):
    sessions = _sessions((kind, "Thực hành biến"), (kind, "Biến"))
    assert _sets(sessions) == [(), ("exit_quiz",)]


def _excel(path, header, rows, start):
    wb = openpyxl.Workbook()
    ws = wb.active
    for column, value in enumerate(header, 1):
        ws.cell(start - 1, column, value)
    for offset, row in enumerate(rows):
        for column, value in enumerate(row, 1):
            ws.cell(start + offset, column, value)
    wb.save(path)
    return str(path)


ROWS = [("Lý thuyết", "REST API best practice"), ("Lý thuyết", "Định hướng luồng dữ liệu trong React"),
        ("Kiểm tra", "Vòng lặp"), (None, "Thực hành biến"), ("Lý thuyết", "Biến")]
EXPECTED = [("exit_quiz",), ("entrance_quiz", "exit_quiz"), (), (), ("entrance_quiz", "exit_quiz")]


def test_types_through_the_standard_excel_layout(tmp_path):
    from cli.curriculum_parser import parse_all_sessions

    pm = _excel(tmp_path / "pm.xlsx", ("Session", "Loại session", "Mã session", "Tên tiêu đề session", "Tên lesson"),
                [(f"Session {n:02d}", kind, None, title, "Lesson 01: Bài") for n, (kind, title) in enumerate(ROWS, 1)], 2)
    assert _sets(parse_all_sessions(pm)) == EXPECTED


def test_types_through_the_ptit_excel_layout(tmp_path):
    from cli.curriculum_parser import parse_all_sessions

    pm = _excel(tmp_path / "pm.xlsx", ("STT", "Hình thức học", "", "", "Session", "", "Lesson"),
                [(n, kind, None, None, title, 1, "Bài") for n, (kind, title) in enumerate(ROWS, 1)], 4)
    assert _sets(parse_all_sessions(pm)) == EXPECTED


def test_session_without_quiz_says_why(tmp_path, monkeypatch, capsys):
    _run(tmp_path, monkeypatch)
    out = capsys.readouterr().out
    assert "Session 03 không có quiz đầu/cuối giờ" in out and "thực hành" in out.lower()


# ---------------------------------------------------------------- khung quiz đầu giờ của buổi lý thuyết đầu


def _skeleton(folder, kind):
    _write(folder / f"{kind}.md", f"# Quiz: {kind}\n")
    _write(folder / f"{kind}.json", "[]\n")


def _scaffolded_course(tmp_path):
    course = tmp_path / "mon"
    for session in ("Session 02 - Variables", "Session 03 - Loops"):
        for kind in ("entrance_quiz", "exit_quiz"):
            _skeleton(course / session / kind, kind)
    (course / "Session 01 - Orientation").mkdir()
    return course


def _quiz_targets(path):
    from core.harness.registry import discover

    return {p.relative_to(path).as_posix() for kind, p in discover(path)[0] if kind == "quiz_session"}


def test_gate_ignores_skeleton_entrance_quiz_of_first_theory_session(tmp_path):
    course = _scaffolded_course(tmp_path)
    first = course / "Session 02 - Variables"
    assert _quiz_targets(first) == {"exit_quiz"}
    assert _quiz_targets(course / "Session 03 - Loops") == {"entrance_quiz", "exit_quiz"}
    _write(first / "entrance_quiz" / "entrance_quiz.md", "# Quiz\n\n### Câu 1\nNội dung thật?\n")
    assert _quiz_targets(first) == {"entrance_quiz", "exit_quiz"}


def test_planner_ignores_skeleton_entrance_quiz_of_first_theory_session(tmp_path):
    from core.harness.course_spec import CourseSpec
    from core.harness.planner import build_tasks

    course = _scaffolded_course(tmp_path)
    spec = CourseSpec(course_id="mon", sessions=[
        {"folder": name, "resources": ["quiz_session"]} for name in ("Session 02 - Variables", "Session 03 - Loops")])

    def ids():
        return [t.id for t in build_tasks(spec, course)]

    assert ids() == ["s01/exit_quiz", "s02/entrance_quiz", "s02/exit_quiz"]
    _write(course / "Session 02 - Variables" / "entrance_quiz" / "entrance_quiz.md", "# Quiz\n\nCâu 1?\n")
    assert ids()[0] == "s01/entrance_quiz"


# ---------------------------------------------------------------- không ghi bộ thiếu câu, không ghi lệch md và xlsx


def _files_bytes(folder):
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*") if p.is_file()}


def _bad_sets():
    good = make_questions()
    garbage = [{"question_content": "", "answer_1": "a"} for _ in range(45)]
    return {"empty": [], "short": good[:42], "garbage": garbage, "one_blank": good[:44] + garbage[:1]}


@pytest.mark.parametrize("bad", ["empty", "short", "garbage", "one_blank"])
def test_incomplete_set_is_never_written_and_is_generated_again(tmp_path, monkeypatch, capsys, bad):
    course, _, args = _setup(tmp_path, monkeypatch, "quiz")
    monkeypatch.setattr(workflow_cmd, "parse_all_sessions", lambda p: _sessions(("Lý thuyết", "Biến")))
    fake = quiz_engine.generate_exit_quiz
    monkeypatch.setattr("core.quiz_engine.generate_exit_quiz", lambda **k: _bad_sets()[bad])
    folder = course / "Session 01" / "exit_quiz"

    workflow_cmd.execute_course_workflow(args)
    out = capsys.readouterr().out
    assert not list(folder.glob("*"))
    assert "không ghi" in out and "/45 câu hợp lệ" in out and "FAILED" in out

    monkeypatch.setattr("core.quiz_engine.generate_exit_quiz", fake)
    workflow_cmd.execute_course_workflow(args)
    assert (folder / "exit_quiz.xlsx").is_file() and (folder / "exit_quiz.md").is_file()

    # --force với câu trả lời hỏng: giữ nguyên bộ thật đang có.
    before = _files_bytes(folder)
    args.force = True
    monkeypatch.setattr("core.quiz_engine.generate_exit_quiz", lambda **k: _bad_sets()[bad])
    workflow_cmd.execute_course_workflow(args)
    assert _files_bytes(folder) == before


def test_zero_question_set_of_an_older_version_is_generated_again(tmp_path, monkeypatch):
    from core.existing_content import session_quizzes_on_disk
    from core.quiz_excel import export_quiz_to_excel, write_session_quiz_markdown

    course, calls, args = _setup(tmp_path, monkeypatch, "quiz")
    monkeypatch.setattr(workflow_cmd, "parse_all_sessions", lambda p: _sessions(("Lý thuyết", "Biến")))
    session = course / "Session 01"
    folder = session / "exit_quiz"
    export_quiz_to_excel([], str(folder / "exit_quiz.xlsx"))
    write_session_quiz_markdown([], str(folder / "exit_quiz.md"), "Quizz cuối giờ: Biến")
    assert session_quizzes_on_disk(session) == set()

    workflow_cmd.execute_course_workflow(args)

    assert (folder / "exit_quiz.md").read_text(encoding="utf-8").count("### Câu ") == 45
    assert session_quizzes_on_disk(session) == {"exit_quiz"}


def _lock(monkeypatch, suffix):
    """Giả lập tệp đang mở trong Excel: Windows không cho thay tệp đó."""
    import os

    real = os.replace

    def replace(src, dst):
        if str(dst).endswith(suffix):
            raise PermissionError(13, "tệp đang mở", str(dst))
        return real(src, dst)

    monkeypatch.setattr(os, "replace", replace)


@pytest.mark.parametrize("locked", ["exit_quiz.xlsx", "exit_quiz.md"])
def test_open_file_leaves_md_and_xlsx_of_the_same_set(tmp_path, monkeypatch, capsys, locked):
    course, _, args = _setup(tmp_path, monkeypatch, "quiz")
    monkeypatch.setattr(workflow_cmd, "parse_all_sessions", lambda p: _sessions(("Lý thuyết", "Biến")))
    folder = course / "Session 01" / "exit_quiz"
    workflow_cmd.execute_course_workflow(args)
    before = _files_bytes(folder)
    args.force = True
    _lock(monkeypatch, locked)
    capsys.readouterr()

    workflow_cmd.execute_course_workflow(args)

    out = capsys.readouterr().out
    assert _files_bytes(folder) == before  # không có _new.xlsx, không còn tệp tạm
    assert locked in out and "FAILED" in out


@pytest.mark.parametrize("locked", ["lesson_quiz_s01_l01.xlsx", "quiz.md"])
def test_open_lesson_quiz_file_keeps_the_three_files_together(tmp_path, monkeypatch, capsys, locked):
    from core.artifact_writer import write_state_artifacts_to_disk

    def state(tag):
        return {"session_id": "Session 01", "lesson_id": "Lesson 01", "requested_parts": ["quiz"], "quiz_json": [
            {"question": f"{tag} {i}?", "options": ["a", "b", "c", "d"], "correct_option_index": 0,
             "explanation": "Vì vậy."} for i in range(5)]}

    write_state_artifacts_to_disk(state("Cũ"), lesson_dir=tmp_path)
    before = _files_bytes(tmp_path)
    _lock(monkeypatch, locked)

    written = write_state_artifacts_to_disk(state("Mới"), lesson_dir=tmp_path)

    assert _files_bytes(tmp_path) == before
    assert written["quiz"].startswith("FAILED") and locked in capsys.readouterr().out


# ---------------------------------------------------------------- "Kiểm tra": tên buổi chọn luồng; loại ghép giữ cách cũ


def _flow(session):
    from cli import curriculum_parser as cp
    from core.session_types import detect_session_type

    flow = ("exam" if cp.is_exam_session(session) else "project" if cp.is_project_or_hackathon_session(session)
            else "practice" if cp.is_practice_session(session) else "lesson")
    return flow, detect_session_type(session).value


def _one(kind, title, code=""):
    return {"session_id": "Session 01", "session_type": kind, "session_code": code, "title": title, "lessons": []}


# (hình thức, mã, tên buổi) -> (luồng, loại) đúng như ở 7e10b73.
@pytest.mark.parametrize("kind, code, title, expected", [
    # Danh sách của bộ sinh PM và PM_Template_Standard.xlsx.
    ("Lý thuyết", "THEORY", "Vòng lặp", ("lesson", "THEORY")),
    ("Thực hành", "PRACTICE", "Vòng lặp", ("practice", "PRACTICE")),
    ("Mini project", "MINI_PROJECT", "Vòng lặp", ("project", "MINI_PROJECT")),
    ("Mini Project", "MINI_PROJECT", "Vòng lặp", ("project", "MINI_PROJECT")),
    ("Thi giữa môn", "MIDTERM", "Vòng lặp", ("exam", "THEORY")),
    ("Thi cuối môn", "FINAL", "Vòng lặp", ("exam", "THEORY")),
    ("Orientation", "ORIENTATION", "Vòng lặp", ("lesson", "ORIENTATION")),
    ("Dự án cuối khóa", "FINAL_PROJECT", "Vòng lặp", ("project", "FINAL_PROJECT")),
    # "Kiểm tra": tên buổi chọn luồng.
    ("Kiểm tra", "", "Vòng lặp", ("lesson", "THEORY")),
    ("Kiểm tra", "", "Thi cuối môn", ("exam", "THEORY")),
    ("Kiểm tra cuối môn", "", "Thi thực hành cuối kỳ", ("exam", "PRACTICE")),
    ("Kiểm tra", "", "Mini project kho", ("project", "MINI_PROJECT")),
    ("Kiểm tra", "", "Hackathon", ("project", "THEORY")),
    ("Kiểm tra", "", "Thực hành biến", ("practice", "PRACTICE")),
    ("Kiểm tra", "", "Định hướng môn học", ("lesson", "ORIENTATION")),
])
def test_flow_and_kind_match_the_behaviour_before_this_task(kind, code, title, expected):
    assert _flow(_one(kind, title, code)) == expected


@pytest.mark.parametrize("title", ["Vòng lặp", "Thi cuối môn", "Mini project kho", "Thực hành biến"])
def test_test_type_never_has_session_quizzes(title):
    sessions = _sessions(("Lý thuyết", "Biến"), ("Kiểm tra", title), ("Lý thuyết", "Hàm"))
    assert _sets(sessions) == [("exit_quiz",), (), ("entrance_quiz", "exit_quiz")]


COMBINED = ["Lý thuyết + Thực hành", "Thực hành + Lý thuyết", "Lý thuyết/Thực hành", "Thực hành và Lý thuyết",
            "Lý thuyết, Thực hành", "lý thuyết+thực hành", "Lý thuyết & Thực hành"]


@pytest.mark.parametrize("kind", COMBINED)
def test_combined_type_stays_a_practice_session(kind):
    flow = _flow(_one(kind, "Vòng lặp"))
    assert flow == ("practice", "THEORY")
    sessions = _sessions(("Lý thuyết", "Biến"), (kind, "Vòng lặp"), ("Lý thuyết", "Hàm"))
    assert _sets(sessions) == [("exit_quiz",), (), ("entrance_quiz", "exit_quiz")]


def _workflow_one(tmp_path, monkeypatch, kind, title, parts="quiz,homework"):
    """Chạy workflow thật cho một buổi; bộ sinh đề thi, thực hành, mini project là bản giả có ghi lời gọi."""
    agents = []

    def prepare(course):
        monkeypatch.setattr(workflow_cmd, "parse_all_sessions", lambda p: _sessions((kind, title)))
        for name, target in (
            ("exam", "agents.exam_agents.generate_exam_session"),
            ("practice", "agents.creators.practice_package_creator.generate_practice_suite"),
            ("practice", "agents.practice_agents.generate_practice_session_exercises"),
            ("mini", "agents.creators.mini_project_creator.generate_mini_project_package"),
            ("mini", "agents.project_agents.generate_mini_project_session"),
        ):
            monkeypatch.setattr(target, lambda _name=name, **k: agents.append(_name) or {"approved": True})

    course, generated, _ = _run(tmp_path, monkeypatch, prepare=prepare, parts=parts)
    return course / "Session 01", agents, generated


@pytest.mark.parametrize("parts, expected", [
    ("html,reading_questions,quiz", []), ("homework", ["practice"]), ("practical_lab", ["practice"]),
])
def test_practice_set_is_generated_only_when_exercises_are_requested(tmp_path, monkeypatch, capsys, parts, expected):
    """Bộ sinh cất bộ đang có vào storage/archive rồi sinh lại: lượt chỉ làm bài đọc và quiz không được chạm tới nó."""
    _, agents, _ = _workflow_one(tmp_path, monkeypatch, "Thực hành", "Luyện tập vòng lặp", parts=parts)
    assert agents == expected
    assert ("bỏ qua bộ bài thực hành" in capsys.readouterr().out) == (not expected)


@pytest.mark.parametrize("kind, title, agent, folders", [
    ("Kiểm tra", "Thi cuối môn", "exam", ("exam_practical", "exam_mcq", "exam_oral")),
    ("Hackathon", "Hackathon giữa môn", "mini", ("entrance_test", "srs", "mini_project")),
    ("Mini project", "Mini project quản lý điểm", "mini", ("entrance_test", "srs", "mini_project")),
    ("Thực hành", "Luyện tập vòng lặp", "practice", ("practice_exercises",)),
])
def test_session_outside_stage_1_is_left_alone_unless_exercises_are_requested(tmp_path, monkeypatch, capsys, kind, title, agent, folders):
    """Bộ sinh đề thi, dự án ghi đè hoặc xóa tệp cũ: lượt chỉ làm bài đọc và quiz không được tạo thư mục hay gọi tới chúng."""
    def run(parts):
        box = tmp_path / parts.replace(",", "_")
        box.mkdir()
        return _workflow_one(box, monkeypatch, kind, title, parts=parts)

    session, agents, _ = run("html,reading_questions,quiz")
    out = capsys.readouterr().out
    assert agents == [] and not session.exists()
    assert len([line for line in out.splitlines() if "Session 01: bỏ qua" in line and "--parts" in line]) == 1
    assert "- Status: SKIPPED" in out
    for parts in ("homework", "html,practical_lab", "all"):
        session, agents, _ = run(parts)
        assert agents == [agent], parts
        assert all((session / folder_name(folder)).is_dir() for folder in folders)
        assert "--parts không gồm" not in capsys.readouterr().out


@pytest.mark.parametrize("kind, title", [("Kiểm tra", "Thi cuối môn"), ("Kiểm tra cuối môn", "Thi thực hành cuối kỳ")])
def test_test_session_with_exam_title_gets_its_exam(tmp_path, monkeypatch, kind, title):
    from agents import exam_agents

    real_exam = exam_agents.generate_exam_session
    calls = []

    def prepare(course):
        monkeypatch.setattr(workflow_cmd, "parse_all_sessions", lambda p: _sessions((kind, title)))
        # Bộ sinh đề thi thật (dựng thư mục, ghi tệp), chỉ các bước gọi LLM là bản giả.
        monkeypatch.setattr(exam_agents, "generate_exam_session", lambda **k: calls.append(k["session_id"]) or real_exam(**k))
        monkeypatch.setattr(exam_agents, "exam_practical_creator", lambda *a: {"content": "# Đề"})
        monkeypatch.setattr(exam_agents, "exam_mcq_creator", lambda *a: [])
        monkeypatch.setattr(exam_agents, "exam_oral_questions_creator", lambda *a: "# Vấn đáp")
        monkeypatch.setattr(exam_agents, "exam_reviewer_agent", lambda *a: {"status": "APPROVED", "feedback": ""})
        monkeypatch.setattr(exam_agents, "generate_and_link_srs_diagram", lambda content, *a: content)

    course, generated, _ = _run(tmp_path, monkeypatch, prepare=prepare, parts="quiz,homework")

    session = course / "Session 01"
    assert calls == ["Session 01"] and generated == []
    assert all((session / folder_name(k)).is_dir() for k in ("exam_practical", "exam_mcq", "exam_oral"))
    assert not list(session.glob("Lesson*"))


def test_hyphenated_combined_session_gets_the_practice_set(tmp_path, monkeypatch):
    assert _workflow_one(tmp_path, monkeypatch, "Lý thuyết - Thực hành", "Vòng lặp")[1:] == (["practice"], [])


def test_type_that_contradicts_the_title_is_warned_once(tmp_path, monkeypatch, capsys):
    _, agents, _ = _workflow_one(tmp_path, monkeypatch, "Thực hành", "Mini project quản lý kho")
    assert agents == ["practice"]  # loại khai báo vẫn thắng
    lines = [line for line in capsys.readouterr().out.splitlines() if "gợi ý dự án" in line]
    assert len(lines) == 1 and all(part in lines[0] for part in ("CẢNH BÁO", "Session 01", "Thực hành", "Mini project quản lý kho"))


def test_combined_session_gets_the_practice_set_and_says_so(tmp_path, monkeypatch, capsys):
    session, agents, generated = _workflow_one(tmp_path, monkeypatch, "Lý thuyết + Thực hành", "Vòng lặp")
    assert agents == ["practice"] and generated == []
    out = capsys.readouterr().out
    lines = [line for line in out.splitlines() if "hình thức ghép" in line and "[Session Kind]" in line]
    assert len(lines) == 1 and "Lý thuyết + Thực hành" in lines[0] and "buổi thực hành" in lines[0]


@pytest.mark.parametrize("kind", ["Lý thuyết + Thực hành", "thực hành và lý thuyết"])
def test_scaffold_treats_a_combined_type_as_practice(tmp_path, capsys, kind):
    from scripts.scaffold_course_resources import scaffold_course_resources

    pm = _excel(tmp_path / "pm.xlsx", ("Session", "Loại session", "Mã session", "Tên tiêu đề session", "Tên lesson"),
                [("Session 01", kind, None, "Vòng lặp", "Lesson 01: Bài")], 6)
    scaffold_course_resources(pm, str(tmp_path / "mon"))
    session = tmp_path / "mon" / "Session 01 - Vòng lặp"
    exercises = session / folder_name("practice_exercises")
    assert (exercises / "1_bai_tap_muc_do_de").is_dir() and not list(exercises.glob("*co_ban*"))
    assert not (session / folder_name("exit_quiz")).exists()
    assert "hình thức ghép" in capsys.readouterr().out.lower()


def test_skipped_skeleton_entrance_quiz_is_reported(tmp_path):
    from core.harness.verify import VerifyOptions, _summary, verify_path

    course = _scaffolded_course(tmp_path)
    report = verify_path(course, VerifyOptions())
    text = _summary(report, tmp_path)
    lines = [line for line in text.splitlines() if "Session 02 - Variables" in line and "đầu giờ" in line
             and "buổi lý thuyết đầu tiên" in line]
    assert len(lines) == 1, text
    assert "Session 03 - Loops" not in lines[0]


def test_unreadable_quiz_file_does_not_stop_the_next_set(tmp_path, monkeypatch, capsys):
    from pathlib import Path

    course, _, args = _setup(tmp_path, monkeypatch, "quiz")
    monkeypatch.setattr(workflow_cmd, "parse_all_sessions",
                        lambda p: _sessions(("Lý thuyết", "Biến"), ("Lý thuyết", "Hàm")))
    args.session = "Session 02"
    workflow_cmd.execute_course_workflow(args)
    session = course / "Session 02"
    before = _files_bytes(session / "entrance_quiz")
    (session / "exit_quiz" / "exit_quiz.md").write_text("cũ", encoding="utf-8")
    args.force = True
    real = Path.read_bytes

    def read_bytes(path):
        if path.name == "entrance_quiz.xlsx":
            raise PermissionError(13, "không đọc được", str(path))
        return real(path)

    monkeypatch.setattr(Path, "read_bytes", read_bytes)
    capsys.readouterr()

    workflow_cmd.execute_course_workflow(args)

    monkeypatch.setattr(Path, "read_bytes", real)
    out = capsys.readouterr().out
    assert _files_bytes(session / "entrance_quiz") == before
    assert (session / "exit_quiz" / "exit_quiz.md").read_text(encoding="utf-8").count("### Câu ") == 45
    assert "entrance_quiz.xlsx" in out and "FAILED" in out
