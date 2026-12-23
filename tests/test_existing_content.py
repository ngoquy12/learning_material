"""Học liệu đã có trên đĩa: nhận diện nội dung thật, giữ nguyên từng byte, chỉ sinh phần thiếu."""
from __future__ import annotations

import importlib
import zipfile
from argparse import Namespace
from pathlib import Path

import pytest

from cli.commands import workflow_cmd
from cli.curriculum_parser import initialize_skeleton_structure
from core.course_layout import to_long_path
from core.existing_content import kept_parts, lesson_parts_on_disk, missing_parts, session_quizzes_on_disk
from core.lesson_summary import approved_reading_text, build_lesson_summary
from core.scorm_exporter import export_scorm_package
from scripts.scaffold_course_resources import scaffold_course_resources
from tests.test_ks26_write_paths import _pm
from tests.test_session_quiz_markdown import make_questions

# Bản cũ: LF, khối mã không nhãn (bước chuẩn hóa fence cuối lượt chạy sẽ sửa nếu không được bỏ qua).
OLD_HTML = ('<html><body><section id="section-1"><h2>Biến</h2><p>'
            + "Biến lưu dữ liệu của chương trình. " * 40 + "</p></section></body></html>\n")
OLD_MD = "# Tiêu đề\n\nCâu 1?\n\n```\ndef f():\n\treturn 1\n```\n"
OLD_QUIZ = '[{"question": "Cũ?"}]\n'


def _write(path: Path, text: str) -> None:
    to_long_path(path.parent).mkdir(parents=True, exist_ok=True)
    to_long_path(path).write_bytes(text.encode("utf-8"))


def _course():
    return [
        {"session_id": f"Session {n:02d}", "title": title, "details": "", "lessons": [
            {"lesson_id": "Lesson 01", "title": lesson, "details": ""}]}
        for n, title, lesson in ((1, "Biến", "Khai báo biến"), (2, "Vòng lặp", "Vòng lặp for"))
    ]


def _fill_lesson(lesson: Path, parts=("html", "reading_questions", "quiz", "video_script")) -> None:
    if "html" in parts:
        _write(lesson / "reading" / "reading.html", OLD_HTML)
        _write(lesson / "reading" / "reading.md", OLD_MD)
    if "reading_questions" in parts:
        _write(lesson / "reading_questions" / "reading_questions.md", OLD_MD)
    if "quiz" in parts:
        _write(lesson / "lesson_quiz" / "quiz.json", OLD_QUIZ)
        _write(lesson / "lesson_quiz" / "quiz.md", OLD_MD)
    if "video_script" in parts:
        _write(lesson / "video" / "SCRIPT.md", OLD_MD)


def _snapshot(root: Path) -> dict[str, bytes]:
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()}


def test_placeholders_are_not_content(tmp_path):
    initialize_skeleton_structure(_course(), tmp_path, ["html", "quiz", "slide"], "all")
    lesson = tmp_path / "Session 01" / "Lesson 01"
    assert (lesson / "reading" / "reading.html").is_file()
    assert lesson_parts_on_disk(lesson) == set()
    assert session_quizzes_on_disk(lesson.parent) == set()


def test_real_files_are_content(tmp_path):
    _fill_lesson(tmp_path, ("html", "quiz"))
    assert lesson_parts_on_disk(tmp_path) == {"html", "quiz"}


def test_real_files_are_found_beyond_260_characters(tmp_path):
    lesson = tmp_path / ("a" * 120) / ("b" * 120) / "Lesson 01"
    _fill_lesson(lesson)
    assert lesson_parts_on_disk(lesson) == {"html", "reading_questions", "quiz", "video_script"}


def test_force_keeps_nothing(tmp_path):
    _fill_lesson(tmp_path)
    assert kept_parts(tmp_path, None, force=True) == set()


def test_unfinished_ks26_checkpoint_resumes(tmp_path):
    _fill_lesson(tmp_path)
    assert kept_parts(tmp_path, {"artifacts_status": {"session": "Pending"}}, False) == set()
    assert kept_parts(tmp_path, {"artifacts_status": {"session": "Pending Human Review"}}, False) == set()
    assert kept_parts(tmp_path, {"artifacts_status": {"session": "PUBLISHED"}}, False) == lesson_parts_on_disk(tmp_path)


def test_resumed_checkpoint_still_keeps_what_it_never_generated(tmp_path):
    """Lượt dở từng giữ bản cũ thì lượt chạy tiếp vẫn giữ, không sinh đè lên bản đó."""
    _fill_lesson(tmp_path, ("html",))
    cached = {"artifacts_status": {"session": "Pending"}, "kept_parts": ["html", "quiz"]}
    assert kept_parts(tmp_path, cached, False) == {"html"}


# ---------------------------------------------------------------- chạy qua CLI và đồ thị thật


def _setup(tmp_path, monkeypatch, parts, force=False):
    """CLI thật trong thư mục tạm; mọi agent gọi LLM được thay bằng bản giả có ghi lại lời gọi."""
    pm = tmp_path / "Mon.xlsx"
    pm.write_bytes(b"")
    course = tmp_path / "output" / "pms" / "Mon"
    calls: list = []

    def generator(name, **updates):
        def fake(state, *args, **kwargs):
            calls.append((name, state.get("session_id"), state.get("html_content", "")))
            state.update(updates)
            return state
        return fake

    def session_quiz(name):
        def fake(**kwargs):
            calls.append((name, kwargs["session_id"], ""))
            return make_questions()
        return fake

    def lesson_dir(state):
        return course / state["session_id"] / state["lesson_id"]

    approve = lambda *a, **k: {"status": "APPROVED", "feedback": ""}
    monkeypatch.chdir(tmp_path)
    for name, value in (
        ("handle_approval_command", lambda a: False), ("handle_xapi_ingest", lambda a: False),
        ("parse_all_sessions", lambda p: _course()), ("translate_course_titles", lambda s, c, llm=None: {}),
        ("set_cache_namespace_prefix", lambda n: None), ("stamp_course_version", lambda *a: None),
        ("write_review_dashboard", lambda *a: None), ("is_session_asset_locked", lambda *a: False),
    ):
        monkeypatch.setattr(workflow_cmd, name, value)
    for name, value in (
        ("objective_architect_agent", lambda *a: {}), ("objective_reviewer_agent", approve),
        ("scheduler_agent", lambda *a: {}), ("knowledge_base_agent", lambda *a: {}),
        ("html_writer_agent", generator("html", html_content=OLD_HTML.replace("Biến", "Mới"))),
        ("html_ux_reviewer", approve), ("sandbox_testing_agent", approve),
        ("quiz_agent", generator("quiz", quiz_json=[
            {"question": f"Mới {i}?", "options": ["a", "b", "c", "d"], "correct_option_index": 0,
             "explanation": "Vì vậy."} for i in range(5)])),
        ("knowledge_memory_agent", lambda s: s), ("lessons_learned_agent", lambda s: s),
        ("save_checkpoint", lambda *a: None),
    ):
        monkeypatch.setattr(f"core.graph.{name}", value)
    monkeypatch.setattr("agents.creator_agents.get_lesson_dir", lesson_dir)
    monkeypatch.setattr("agents.creator_agents.get_lesson_content", lambda **k: {})
    monkeypatch.setattr("agents.creator_agents.blueprint_creator_agent", lambda s: s)
    monkeypatch.setattr("agents.creator_agents.reading_questions_creator_agent",
                        generator("reading_questions", reading_questions_markdown="# Mới\n\nCâu mới?\n"))
    monkeypatch.setattr("agents.creator_agents.video_script_creator_agent", generator("video_script"))
    # `agents.knowledge_memory_agent` trùng tên hàm được tái xuất từ gói nên phải lấy module qua importlib.
    monkeypatch.setattr(importlib.import_module("agents.knowledge_memory_agent"),
                        "get_relevant_memories_for_creator", lambda **k: "")
    monkeypatch.setattr(importlib.import_module("agents.prerequisite_guard_agent"),
                        "run_prerequisite_check_for_pm", lambda **k: (True, {}))
    monkeypatch.setattr("core.persistence.load_checkpoint", lambda key: None)
    monkeypatch.setattr("core.quiz_engine.generate_entrance_quiz", session_quiz("entrance_quiz"))
    monkeypatch.setattr("core.quiz_engine.generate_exit_quiz", session_quiz("exit_quiz"))
    args = Namespace(pm=str(pm), cache_stats=False, scorm=False, obsidian=False, scaffold=False, parts=parts,
                     session="all", lesson="", domain="auto", tech_stack="python", approve_pm=True, force=force,
                     parallel=False)
    return course, calls, args


def _fill_session_quizzes(course: Path) -> None:
    for session in ("Session 01", "Session 02"):
        for kind in ("entrance_quiz", "exit_quiz"):
            _write(course / session / kind / f"{kind}.md", OLD_MD)


@pytest.mark.parametrize("parallel", [False, True])
def test_rerun_after_migration_keeps_bytes(tmp_path, monkeypatch, capsys, parallel):
    course, calls, args = _setup(tmp_path, monkeypatch, "html,quiz,video_script")
    args.parallel = parallel
    for session in ("Session 01", "Session 02"):
        _fill_lesson(course / session / "Lesson 01")
    _fill_session_quizzes(course)
    before = _snapshot(course)

    class _NeverRun:
        def run(self, state):
            raise AssertionError("workflow.run không được gọi khi mọi phần đã có")

    monkeypatch.setattr(workflow_cmd, "compile_learning_content_workflow", _NeverRun)
    workflow_cmd.execute_course_workflow(args)

    out = capsys.readouterr().out
    assert "giữ bản cũ, chưa theo KS26" in out and "ERROR" not in out
    assert calls == []  # kể cả bộ đầu giờ còn lại của buổi đầu: giữ, không xóa, không sinh
    after = _snapshot(course)
    assert {name: after[name] for name in before} == before


def test_only_missing_part_generated(tmp_path, monkeypatch, capsys):
    course, calls, args = _setup(tmp_path, monkeypatch, "html,quiz")
    lesson = course / "Session 02" / "Lesson 01"
    args.session = "session 02"
    _fill_lesson(lesson, ("html", "reading_questions"))
    _fill_session_quizzes(course)
    before = _snapshot(course)

    workflow_cmd.execute_course_workflow(args)

    assert [c[0] for c in calls] == ["quiz"]
    assert calls[0][2] == OLD_HTML  # quiz được sinh từ bài đọc đang có
    after = _snapshot(course)
    assert {name: after[name] for name in before} == before
    assert "Mới 0?" in (lesson / "lesson_quiz" / "quiz.json").read_text(encoding="utf-8")


def test_missing_reading_generated_and_old_quiz_kept(tmp_path, monkeypatch):
    course, calls, args = _setup(tmp_path, monkeypatch, "html,quiz")
    args.session = "session 02"
    lesson = course / "Session 02" / "Lesson 01"
    _fill_lesson(lesson, ("quiz",))
    _fill_session_quizzes(course)
    before = _snapshot(course)

    workflow_cmd.execute_course_workflow(args)

    assert {c[0] for c in calls} == {"html", "reading_questions"}  # bài đọc giả có thể bị sinh lại vài lượt
    after = _snapshot(course)
    assert {name: after[name] for name in before} == before


@pytest.mark.parametrize("force", [False, True])
def test_session_quiz_kept_unless_force(tmp_path, monkeypatch, force):
    course, calls, args = _setup(tmp_path, monkeypatch, "html,quiz", force=force)
    for session in ("Session 01", "Session 02"):
        _fill_lesson(course / session / "Lesson 01")
    _write(course / "Session 01" / "entrance_quiz" / "entrance_quiz.md", OLD_MD)
    _write(course / "Session 02" / "exit_quiz" / "exit_quiz.md", OLD_MD)

    workflow_cmd.execute_course_workflow(args)

    generated = {(name, session) for name, session, _ in calls if name.endswith("_quiz")}
    expected = {("exit_quiz", "Session 01"), ("entrance_quiz", "Session 02")}
    old_entrance = course / "Session 01" / "entrance_quiz" / "entrance_quiz.md"
    old_exit = course / "Session 02" / "exit_quiz" / "exit_quiz.md"
    if force:
        assert generated == expected | {("exit_quiz", "Session 02")}
        # Buổi lý thuyết đầu tiên không sinh bộ đầu giờ, nhưng bộ thật đang có thì không bị xóa.
        assert old_entrance.read_bytes() == OLD_MD.encode("utf-8")
        assert old_exit.read_bytes() != OLD_MD.encode("utf-8")
    else:
        assert generated == expected
        assert old_entrance.read_bytes() == old_exit.read_bytes() == OLD_MD.encode("utf-8")


def test_scorm_skips_placeholder_lessons(tmp_path):
    course = tmp_path / "mon"
    initialize_skeleton_structure(_course(), course, ["html", "quiz"], "all")
    _write(course / "Session 02" / "Lesson 01" / "lesson_quiz" / "quiz.json", OLD_QUIZ)
    package = tmp_path / "mon.zip"
    export_scorm_package(str(course), "Mon", str(package))
    with zipfile.ZipFile(package) as zf:
        names = zf.namelist()
        assert not any(n.startswith("course/Session 01") for n in names)
        base = "course/Session 02/Lesson 01"
        assert "Empty outline" not in zf.read(f"{base}/reading.html").decode("utf-8")
        assert f"{base}/quiz.json" in names


# ---------------------------------------------------------------- bài đọc cũ, và các dạng tệp giữ chỗ

# Sinh trước khi mẫu có neo id="section-1", hoặc được sửa tay.
UNANCHORED_HTML = "<!-- Bài đọc: bản sửa tay -->\n<html><body><h2>Biến</h2><p>Biến lưu dữ liệu.</p></body></html>\n"
# Bài đọc thật chỉ nhắc tới chữ đánh dấu trong phần thân.
QUOTING_HTML = ('<html><body><h2>Trạng thái</h2><p>Màn hình hiện "ĐANG KHỞI TẠO", tệp khung ghi Empty outline.</p>'
                + "<p>" + "Đối tượng được khởi tạo trước khi dùng. " * 40 + "</p>"
                + "<pre><code>&lt;!-- Empty outline --&gt;</code></pre></body></html>\n")


@pytest.mark.parametrize("html", [UNANCHORED_HTML, QUOTING_HTML], ids=["khong_section_1", "nhac_chu_danh_dau"])
def test_old_reading_is_kept_by_rerun(tmp_path, monkeypatch, html):
    course, calls, args = _setup(tmp_path, monkeypatch, "html")
    for session in ("Session 01", "Session 02"):
        _fill_lesson(course / session / "Lesson 01")
        _write(course / session / "Lesson 01" / "reading" / "reading.html", html)
    before = _snapshot(course)

    workflow_cmd.execute_course_workflow(args)

    assert "html" not in {c[0] for c in calls}
    after = _snapshot(course)
    assert {name: after[name] for name in before} == before


def test_quoting_reading_still_feeds_later_generation():
    """Bài đọc nhắc chữ đánh dấu vẫn là nguồn cho quiz, video và tóm tắt cấp buổi."""
    assert "Đối tượng được khởi tạo" in approved_reading_text({"html_content": QUOTING_HTML})
    assert "Trạng thái" in build_lesson_summary("Bài", {"html_content": QUOTING_HTML})


@pytest.mark.parametrize("text", [
    "",
    "  \n",
    "<!-- Empty outline for Session 01 - Lesson 01: Khai báo biến -->\n",  # cli/curriculum_parser.py, lesson
    "<!-- Empty outline for Session 01 -->\n",  # cli/curriculum_parser.py, buổi không có lesson
    "<!-- Bài đọc: Lesson 01 - Khai báo biến -->\n",  # scripts/scaffold_course_resources.py
    "<!-- Bài đọc: Lesson 01 - Khai báo biến -->",  # bản scaffold cũ
    "<!-- [ĐANG KHỞI TẠO BÀI ĐỌC...] Hệ thống đang chạy tác nhân AI cho Session 01. Vui lòng đợi... -->\n",
    "<!-- Empty outline for Session 01 - Lesson 01: Toán tử --> trong C -->\n",  # tiêu đề chứa dấu đóng chú thích
], ids=["rong", "trang", "parser_lesson", "parser_buoi", "scaffold", "scaffold_cu", "dang_khoi_tao", "tieu_de_la"])
def test_skeleton_reading_forms_stay_empty(tmp_path, text):
    _write(tmp_path / "reading" / "reading.html", text)
    assert lesson_parts_on_disk(tmp_path) == set()


def test_scaffold_script_output_is_not_content(tmp_path):
    pm = _pm(tmp_path / "PM.xlsx", [("Session 01", "Lý thuyết", "Biến", "Khai báo biến")])
    root = tmp_path / "mon"
    scaffold_course_resources(str(pm), str(root))
    session = root / "Session 01 - Biến"
    lesson = session / "Lesson 01 - Khai báo biến"
    assert (lesson / "reading" / "reading.html").is_file()
    assert lesson_parts_on_disk(lesson) == set()
    assert session_quizzes_on_disk(session) == set()


# ---------------------------------------------------------------- tiêu đề nhiều dòng, quiz.json hỏng

# Ô tiêu đề trong PM Excel ngắt dòng bằng Alt+Enter.
MULTILINE_TITLE = "Khai báo biến\ntrong Python"


def _multiline_course():
    return [{"session_id": "Session 01", "title": "Biến", "details": "", "lessons": [
        {"lesson_id": "Lesson 01", "title": MULTILINE_TITLE, "details": ""}]}]


def test_skeleton_with_multiline_title_is_not_content(tmp_path):
    initialize_skeleton_structure(_multiline_course(), tmp_path, ["html", "quiz"], "all")
    lesson = tmp_path / "Session 01" / "Lesson 01"
    assert (lesson / "lesson_quiz" / "quiz.md").read_text(encoding="utf-8") == "# Quizz lesson: Khai báo biến trong Python\n"
    assert "\n" not in (lesson / "reading" / "reading.html").read_text(encoding="utf-8").strip()
    assert lesson_parts_on_disk(lesson) == set()
    assert "quiz" in missing_parts(["html", "quiz"], "THEORY", kept_parts(lesson, None, force=False))


def test_scaffold_script_keeps_titles_on_one_line(tmp_path):
    pm = _pm(tmp_path / "PM.xlsx", [("Session 01", "Lý thuyết", "Biến\nvà kiểu", MULTILINE_TITLE)])
    root = tmp_path / "mon"
    scaffold_course_resources(str(pm), str(root))
    session = root / "Session 01 - Biến và kiểu"
    assert lesson_parts_on_disk(session / "Lesson 01 - Khai báo biến trong Python") == set()
    assert session_quizzes_on_disk(session) == set()


@pytest.mark.parametrize("markdown", [
    "# Quizz lesson: Khai báo biến\ntrong Python\n",  # khung cũ tiêu đề ngắt dòng: không đoán, giữ
    "# Quizz lesson: Khai báo biến\n- Câu lệnh gán\n- Kiểu dữ liệu\n",
    "# Quizz lesson: Biến\n**A.** int\n**B.** str\n",
    "# Quizz lesson: Biến\n1. Trình bày cách khai báo biến.\n2. Nêu các kiểu dữ liệu.\n",
    "# Quizz lesson: Biến\nCÂU 1: Chọn kiểu đúng\n",
    "# Quizz lesson: Biến\n- Python cần khai báo kiểu (Đúng/Sai)\n",
    "# Quizz lesson: Biến\nBiến là gì?\n",
    "# Ghi chú của giảng viên\nÔn lại cách khai báo\n",
], ids=["khung_hai_dong", "khung_gach_dong", "phuong_an_dam", "danh_sach_so", "cau_hoa", "dung_sai", "cau_hoi", "tieu_de_khac"])
def test_quiz_markdown_with_body_lines_is_content(tmp_path, markdown):
    _write(tmp_path / "lesson_quiz" / "quiz.md", markdown)
    _write(tmp_path / "lesson_quiz" / "quiz.json", "[]\n")
    assert lesson_parts_on_disk(tmp_path) == {"quiz"}


BROKEN_QUIZ = '[{"question":"a"},]'
OTHER_SHAPE_QUIZ = '{"cau_hoi":[{"question":"a"}]}'


@pytest.mark.parametrize("text", [BROKEN_QUIZ, '{"questions":[{"question":"a"}]}', OTHER_SHAPE_QUIZ, "null"],
                         ids=["dau_phay_thua", "questions", "khoa_la", "null"])
def test_non_empty_quiz_json_is_content(tmp_path, text):
    _write(tmp_path / "lesson_quiz" / "quiz.json", text)
    assert lesson_parts_on_disk(tmp_path) == {"quiz"}


@pytest.mark.parametrize("text", ["", " \n", "[]\n", "{}", '{"lesson_quiz": []}', '{"questions": [], "quiz": []}'])
def test_empty_quiz_json_is_not_content(tmp_path, text):
    _write(tmp_path / "lesson_quiz" / "quiz.json", text)
    assert lesson_parts_on_disk(tmp_path) == set()


@pytest.mark.parametrize("text", [BROKEN_QUIZ, OTHER_SHAPE_QUIZ])
def test_broken_quiz_kept_while_missing_parts_generated(tmp_path, monkeypatch, capsys, text):
    course, calls, args = _setup(tmp_path, monkeypatch, "html,quiz")
    args.session = "session 02"
    quiz = course / "Session 02" / "Lesson 01" / "lesson_quiz" / "quiz.json"
    _write(quiz, text)
    _fill_session_quizzes(course)

    workflow_cmd.execute_course_workflow(args)

    assert {c[0] for c in calls} == {"html", "reading_questions"}
    assert quiz.read_bytes() == text.encode("utf-8")
    assert "Error processing" not in capsys.readouterr().out


@pytest.mark.parametrize("text", [BROKEN_QUIZ, OTHER_SHAPE_QUIZ])
def test_scorm_leaves_out_unreadable_quiz_with_warning(tmp_path, capsys, text):
    course = tmp_path / "mon"
    with_reading = course / "Session 01" / "Lesson 01"
    _write(with_reading / "reading" / "reading.html", OLD_HTML)
    _write(with_reading / "lesson_quiz" / "quiz.json", text)
    _write(course / "Session 01" / "Lesson 02" / "lesson_quiz" / "quiz.json", text)
    package = tmp_path / "mon.zip"

    export_scorm_package(str(course), "Mon", str(package))

    with zipfile.ZipFile(package) as zf:
        names = zf.namelist()
        assert "course/Session 01/Lesson 01/reading.html" in names
        assert not any(n.endswith("quiz.json") or "Lesson 02" in n for n in names)
    out = capsys.readouterr().out
    assert out.count("[CẢNH BÁO] Bỏ quiz.json") == 2
