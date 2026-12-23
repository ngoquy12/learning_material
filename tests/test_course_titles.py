"""Tên thư mục Session, Lesson tiếng Anh: một lượt dịch cho cả môn, không đổi tên thư mục đã có."""

from __future__ import annotations

import json
from argparse import Namespace

import pytest

from agents.creators import common_utils
from cli.curriculum_parser import initialize_skeleton_structure
from core.course_layout import lesson_path, session_path
from core.course_titles import apply_english_titles, clean_english_title, translate_course_titles


def _lesson(lid, title):
    return {"lesson_id": lid, "title": title, "details": title}


def _course():
    def sess(sid, title, lessons):
        return {"session_id": sid, "session_type": "Lý thuyết", "title": title, "lessons": lessons}

    return [
        sess("Session 01", "Biến", [_lesson("Lesson 01", "Khai báo biến"), _lesson("Lesson 02", "Kiểu dữ liệu")]),
        sess("Session 02", "Danh sách liên kết", [_lesson("Lesson 01", "Nút"), _lesson("Lesson 02", "Duyệt")]),
        sess("Session 03", "Hàm", [_lesson("Lesson 01", "Tham số")]),
    ]


_ANSWERS = {
    ("Session 01", ""): "Variables",
    ("Session 01", "Lesson 01"): "Declaring Variables",
    ("Session 01", "Lesson 02"): "Data Types",
    ("Session 02", ""): "Linked Lists",
    ("Session 02", "Lesson 01"): "Nodes",
    ("Session 02", "Lesson 02"): "Traversal",
    ("Session 03", ""): "Functions",
    ("Session 03", "Lesson 01"): "Parameters",
}


class FakeLLM:
    def __init__(self, answers=_ANSWERS, raw=None):
        self.calls = []
        self.raw = raw if raw is not None else json.dumps({"titles": [
            {"session_id": s, "lesson_id": l, "title_en": t} for (s, l), t in answers.items()]})

    def __call__(self, system_prompt, user_prompt):
        self.calls.append((system_prompt, user_prompt))
        return self.raw


def _make_all_folders(course):
    for s in _course():
        for l in s["lessons"]:
            (course / s["session_id"] / l["lesson_id"]).mkdir(parents=True, exist_ok=True)


def test_one_call_for_whole_course(tmp_path):
    llm = FakeLLM()
    titles = translate_course_titles(_course(), tmp_path, llm)
    assert len(llm.calls) == 1
    assert titles == _ANSWERS
    assert list(tmp_path.iterdir()) == []


def test_no_call_when_all_folders_exist(tmp_path):
    _make_all_folders(tmp_path)
    llm = FakeLLM()
    assert translate_course_titles(_course(), tmp_path, llm) == {}
    assert llm.calls == []


def test_one_missing_lesson_folder_triggers_the_call(tmp_path):
    _make_all_folders(tmp_path)
    (tmp_path / "Session 03" / "Lesson 01").rmdir()
    llm = FakeLLM()
    translate_course_titles(_course(), tmp_path, llm)
    assert len(llm.calls) == 1


@pytest.mark.parametrize("title", ["Thực hành", "Mini project", "Thi cuối môn"])
def test_sessions_without_lesson_folders_do_not_trigger_the_call(tmp_path, title):
    sessions = [{"session_id": "Session 01", "title": title, "lessons": [_lesson("Lesson 01", "Đề")]}]
    (tmp_path / "Session 01").mkdir()
    llm = FakeLLM()
    assert translate_course_titles(sessions, tmp_path, llm) == {}
    assert llm.calls == []


def test_llm_error_gives_bare_names(tmp_path, capsys):
    def boom(system_prompt, user_prompt):
        raise RuntimeError("proxy tắt")

    assert translate_course_titles(_course(), tmp_path, boom) == {}
    assert "CẢNH BÁO" in capsys.readouterr().out


@pytest.mark.parametrize("raw", [None, "", "không phải JSON", '{"titles": "x"}', "[1, 2]"])
def test_unreadable_answer_gives_bare_names(tmp_path, capsys, raw):
    assert translate_course_titles(_course(), tmp_path, lambda s, u: raw) == {}
    assert "CẢNH BÁO" in capsys.readouterr().out


def test_partial_and_dirty_answers(tmp_path, capsys):
    answers = dict(_ANSWERS)
    del answers[("Session 02", "")]
    answers[("Session 03", "")] = "Danh sách liên kết"
    answers[("Session 01", "")] = 'Session 01 - I/O: "Files"?'
    titles = translate_course_titles(_course(), tmp_path, FakeLLM(answers))
    assert ("Session 02", "") not in titles and ("Session 03", "") not in titles
    assert titles[("Session 01", "")] == "I O Files"
    assert titles[("Session 02", "Lesson 01")] == "Nodes"
    out = capsys.readouterr().out
    assert out.count("CẢNH BÁO") == 2
    assert "Session 02" in out and "Session 03" in out


def test_clean_title():
    assert clean_english_title("Session 01 - I/O: Files?") == "I O Files"
    assert clean_english_title("Lesson 2: Loops & Lists") == "Loops and Lists"
    assert clean_english_title("C# Basics.") == "C Sharp Basics"
    assert clean_english_title("Biến và kiểu") == ""
    assert clean_english_title("Đa hinh") == ""
    assert clean_english_title(" ?? ") == ""
    assert len(clean_english_title("word " * 40)) <= 60
    assert clean_english_title("word " * 40).endswith("word")
    assert len(clean_english_title("a" * 100)) == 60


def test_default_llm_asks_for_json_without_vietnamese_contract(tmp_path, monkeypatch):
    seen = {}

    def fake_call_llm(system_prompt, user_prompt, **kwargs):
        seen.update(kwargs, system_prompt=system_prompt)
        return FakeLLM().raw

    monkeypatch.setattr("core.llm.call_llm", fake_call_llm)
    assert translate_course_titles(_course(), tmp_path) == _ANSWERS
    assert seen["json_mode"] is True
    # call_llm chèn chỉ thị "đầu ra tiếng Việt" khi system prompt không nhắc tới hợp đồng này.
    assert "UNIVERSAL AGENT CONTRACT" in seen["system_prompt"]


def test_apply_titles_keeps_pm_title():
    sessions = _course()
    apply_english_titles(sessions, {("Session 01", ""): "Variables", ("Session 01", "Lesson 02"): "Data Types"})
    assert (sessions[0]["title"], sessions[0]["title_en"]) == ("Biến", "Variables")
    assert sessions[0]["lessons"][1]["title_en"] == "Data Types"
    assert sessions[0]["lessons"][0]["title_en"] == "" and sessions[1]["title_en"] == ""


@pytest.fixture
def fake_repo(tmp_path, monkeypatch):
    monkeypatch.setattr(common_utils, "__file__", str(tmp_path / "agents" / "creators" / "common_utils.py"))
    return tmp_path / "output" / "pms" / "Mon"


def _state(curriculum, sid, lid, **extra):
    return {"course_dir_name": "pms/Mon", "session_id": sid, "lesson_id": lid,
            "full_curriculum": json.dumps(curriculum, ensure_ascii=False), **extra}


def test_lesson_dir_same_for_state_and_cli(fake_repo):
    sessions = _course()
    apply_english_titles(sessions, _ANSWERS)
    expected = lesson_path(session_path(fake_repo, "Session 01", "Variables"), "Lesson 02", "Data Types")
    assert expected.name == "Lesson 02 - Data Types"
    assert common_utils.get_lesson_dir(_state(sessions, "Session 01", "Lesson 02")) == expected
    # Trường trong state đủ để tính đường dẫn khi full_curriculum không mang tên tiếng Anh.
    state = _state(_course(), "Session 01", "Lesson 02",
                   session_title_en="Variables", lesson_title_en="Data Types")
    assert common_utils.get_lesson_dir(state) == expected


def test_lesson_dir_of_session_without_lessons_is_session_dir(fake_repo):
    state = _state([], "Session 04", "", session_title_en="Review")
    assert common_utils.get_lesson_dir(state) == fake_repo / "Session 04 - Review"


def test_lesson_dir_uses_existing_folder(fake_repo):
    existing = fake_repo / "Session 01 - Tên cũ" / "Lesson 01"
    existing.mkdir(parents=True)
    state = _state(_course(), "Session 01", "Lesson 01", session_title_en="Variables", lesson_title_en="X")
    assert common_utils.get_lesson_dir(state) == existing


def test_skeleton_uses_english_names(tmp_path):
    sessions = _course()[:1]
    apply_english_titles(sessions, _ANSWERS)
    initialize_skeleton_structure(sessions, tmp_path, ["quiz"], "all")
    assert [p.name for p in tmp_path.iterdir()] == ["Session 01 - Variables"]
    assert sorted(p.name for p in (tmp_path / "Session 01 - Variables").iterdir()) == [
        "Lesson 01 - Declaring Variables", "Lesson 02 - Data Types"]


def test_pm_title_change_does_not_rename(tmp_path):
    old = tmp_path / "Session 01 - Tên cũ" / "Lesson 01 - Bài cũ"
    old.mkdir(parents=True)
    sessions = _course()[:1]
    apply_english_titles(sessions, _ANSWERS)
    initialize_skeleton_structure(sessions, tmp_path, ["quiz"], "all")
    assert [p.name for p in tmp_path.iterdir()] == ["Session 01 - Tên cũ"]
    assert (old / "Quizz lesson" / "quiz.json").is_file()


class _Stop(Exception):
    pass


def _args(pm, **kwargs):
    base = dict(pm=str(pm), cache_stats=False, scorm=False, obsidian=False, scaffold=False, parts="all",
                session="Session 03", lesson="", domain="auto", tech_stack="python", approve_pm=True, force=False)
    base.update(kwargs)
    return Namespace(**base)


def _run_until_skeleton(tmp_path, monkeypatch, **kwargs):
    from cli.commands import workflow_cmd

    seen = {"translate": []}
    pm = tmp_path / "Mon.xlsx"
    pm.write_bytes(b"")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(workflow_cmd, "handle_approval_command", lambda a: False)
    monkeypatch.setattr(workflow_cmd, "handle_xapi_ingest", lambda a: False)
    monkeypatch.setattr(workflow_cmd, "parse_all_sessions", lambda p: _course())

    def fake_translate(sessions, course_dir, llm=None):
        seen["translate"].append([s["session_id"] for s in sessions])
        return dict(_ANSWERS)

    def stop(sessions, *a, **k):
        seen["title_en"] = [s.get("title_en") for s in sessions]
        raise _Stop

    monkeypatch.setattr(workflow_cmd, "translate_course_titles", fake_translate)
    monkeypatch.setattr(workflow_cmd, "initialize_skeleton_structure", stop)
    with pytest.raises(_Stop):
        workflow_cmd.execute_course_workflow(_args(pm, **kwargs))
    return seen


def test_workflow_translates_once_over_all_sessions(tmp_path, monkeypatch):
    seen = _run_until_skeleton(tmp_path, monkeypatch)
    assert seen["translate"] == [["Session 01", "Session 02", "Session 03"]]
    assert seen["title_en"] == ["Variables", "Linked Lists", "Functions"]


def test_resume_takes_english_titles_of_this_run():
    from core.resume import merge_resume_state

    merged = merge_resume_state({"session_title_en": "Old", "lesson_title_en": "Old"},
                                {"session_title_en": "", "lesson_title_en": "New"})
    assert (merged["session_title_en"], merged["lesson_title_en"]) == ("", "New")


@pytest.mark.parametrize("parallel", [False, True])
def test_workflow_writes_into_the_folders_state_resolves_to(fake_repo, monkeypatch, parallel):
    """Cả hai nhánh tuần tự, song song: state mang tên tiếng Anh và trỏ đúng thư mục CLI đã tạo."""
    from cli.commands import workflow_cmd

    tmp_path = fake_repo.parents[2]
    states = []

    class FakeWorkflow:
        def run(self, state):
            states.append(state)
            return state

    pm = tmp_path / "Mon.xlsx"
    pm.write_bytes(b"")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(workflow_cmd, "handle_approval_command", lambda a: False)
    monkeypatch.setattr(workflow_cmd, "handle_xapi_ingest", lambda a: False)
    monkeypatch.setattr(workflow_cmd, "parse_all_sessions", lambda p: _course())
    monkeypatch.setattr(workflow_cmd, "translate_course_titles", lambda s, c, llm=None: dict(_ANSWERS))
    monkeypatch.setattr(workflow_cmd, "compile_learning_content_workflow", FakeWorkflow)
    monkeypatch.setattr(workflow_cmd, "set_cache_namespace_prefix", lambda name: None)
    monkeypatch.setattr(workflow_cmd, "stamp_course_version", lambda *a: None)
    monkeypatch.setattr(workflow_cmd, "write_review_dashboard", lambda *a: None)
    monkeypatch.setattr("core.persistence.load_checkpoint", lambda key: None)

    workflow_cmd.execute_course_workflow(_args(pm, session="all", parts="html", parallel=parallel))

    assert len(states) == 5
    for state in states:
        lesson_dir = common_utils.get_lesson_dir(state)
        key = (state["session_id"], state["lesson_id"])
        assert lesson_dir.name == f"{key[1]} - {_ANSWERS[key]}"
        assert lesson_dir.parent.name == f"{key[0]} - {_ANSWERS[(key[0], '')]}"
        assert (state["session_title_en"], state["lesson_title_en"]) == (_ANSWERS[(key[0], "")], _ANSWERS[key])
        assert state["lesson_title"] != state["lesson_title_en"]
        assert lesson_dir.is_dir()


def test_previous_lesson_check_and_structure_review_read_english_folders(tmp_path):
    from cli.curriculum_parser import project_structure_reviewer_agent, verify_previous_lessons_completed

    sessions = _course()[:1]
    apply_english_titles(sessions, _ANSWERS)
    initialize_skeleton_structure(sessions, tmp_path, ["html"], "all")
    project_structure_reviewer_agent(sessions, tmp_path, ["html"], "all")
    with pytest.raises(ValueError, match="Session 01 -> Lesson 01"):
        verify_previous_lessons_completed(sessions, "Session 01", "Lesson 02", tmp_path, ["html"])
    assert [p.name for p in tmp_path.iterdir() if p.is_dir()] == ["Session 01 - Variables"]
