"""Dữ liệu cấp môn (lộ trình, buổi liền kề, kiểm tra tiên quyết, công nghệ) phải lấy từ toàn bộ PM, kể cả khi chạy một buổi."""
from __future__ import annotations

import importlib
import json

import pytest

from agents.reviewer_agents import sandbox_testing_agent
from cli.commands import workflow_cmd
from cli.curriculum_parser import detect_tech_stack_from_curriculum
from core import graph, paths
from tests.test_existing_content import _setup

TITLES = ("Biến và kiểu dữ liệu", "Toán tử so sánh", "Câu lệnh điều kiện if else", "Vòng lặp for", "Hàm", "Danh sách và từ điển")
LESSON_PARAMS = [False, True]


@pytest.fixture(autouse=True)
def own_storage(tmp_path, monkeypatch):
    """Lượt chạy CLI ghi cơ sở dữ liệu của hệ thống: không để rơi vào storage/ của kho mã."""
    monkeypatch.setenv("STORAGE_DIR", str(tmp_path / "storage"))
    paths.reset_path_cache()
    yield
    paths.reset_path_cache()


def _pm():
    return [{"session_id": f"Session {n:02d}", "session_type": "Lý thuyết", "title": title, "details": "", "lessons": [
        {"lesson_id": "Lesson 01", "title": title, "details": title}]} for n, title in enumerate(TITLES, 1)]


@pytest.mark.parametrize("parallel", LESSON_PARAMS)
def test_single_session_run_gets_the_whole_course_context(tmp_path, monkeypatch, parallel):
    _, _, args = _setup(tmp_path, monkeypatch, "html")
    monkeypatch.setattr(workflow_cmd, "parse_all_sessions", lambda p: _pm())
    states, checked = [], []

    class _Capture:
        def run(self, state):
            states.append(dict(state))
            return state

    monkeypatch.setattr(workflow_cmd, "compile_learning_content_workflow", _Capture)
    monkeypatch.setattr("core.graph.compile_learning_content_workflow", _Capture)
    args.session, args.parallel = "session 05", parallel
    workflow_cmd.execute_course_workflow(args)

    assert len(states) == 1
    assert states[0]["course_roadmap"].count("\n") == len(TITLES) - 1
    assert [s["session_id"] for s in json.loads(states[0]["full_curriculum"])] == ["Session 04", "Session 05", "Session 06"]
    assert len(json.loads(states[0]["course_curriculum"])) == len(TITLES)


def _guard_state(session_no: int) -> dict:
    window = _pm()[session_no - 2:session_no + 1]
    return {"session_id": f"Session {session_no:02d}", "lesson_id": "Lesson 01", "technology_stack": "python/core",
            "course_dir_name": "pms/Mon", "full_curriculum": json.dumps(window), "course_curriculum": json.dumps(_pm())}


def test_prerequisite_taught_outside_the_window_is_not_missing(tmp_path, monkeypatch):
    """Buổi 5 (Hàm) cần vòng lặp, vòng lặp cần điều kiện dạy ở buổi 3: cửa sổ ba buổi (4-6) không thấy buổi 3 nên từng chặn nhầm."""
    guard = importlib.import_module("agents.prerequisite_guard_agent")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(guard, "_extract_concept_registry", lambda sessions, stack: {})
    graph.reset_prerequisite_cache()
    state = graph.node_prerequisite_check(_guard_state(5))
    assert state["prerequisite_checked"] is True


def test_prerequisite_check_runs_once_per_course(tmp_path, monkeypatch):
    """Kiểm cả môn cho từng lesson thì số lời gọi LLM nhân theo số lesson; kết quả của cùng một PM được dùng lại."""
    guard = importlib.import_module("agents.prerequisite_guard_agent")
    calls = []
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(guard, "run_prerequisite_check_for_pm",
                        lambda **k: calls.append(len(k["sessions"])) or (False, {"stats": {"blocker_count": 2}}))
    graph.reset_prerequisite_cache()
    for number in (3, 5):
        with pytest.raises(ValueError, match="2 vi phạm BLOCKER"):
            graph.node_prerequisite_check(_guard_state(number))
    assert calls == [len(TITLES)]


def _outline(*titles):
    return [{"session_id": f"Session {n:02d}", "session_type": "Lý thuyết", "title": title, "details": "", "lessons": [
        {"lesson_id": "Lesson 01", "title": title, "details": ""}]} for n, title in enumerate(titles, 1)]


def _check(sessions, session_id, tech="python/core"):
    return graph.node_prerequisite_check({
        "session_id": session_id, "lesson_id": "Lesson 01", "technology_stack": tech, "course_dir_name": "pms/Mon",
        "full_curriculum": json.dumps(sessions), "course_curriculum": json.dumps(sessions)})


@pytest.mark.parametrize("tech, titles", [
    ("python/core", ("Làm quen với hàm print", "Biến và kiểu dữ liệu", "Toán tử so sánh")),
    ("sql", ("Giới thiệu khóa ngoại", "Câu lệnh SELECT", "Lọc dữ liệu với WHERE")),
])
def test_blocker_stops_only_the_session_that_holds_it(tmp_path, monkeypatch, capsys, tech, titles):
    """Một từ khóa dùng sớm ở buổi 1 từng chặn mọi lesson của cả môn, kể cả khi chỉ chạy buổi 3."""
    guard = importlib.import_module("agents.prerequisite_guard_agent")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(guard, "_extract_concept_registry", lambda sessions, stack: {})
    graph.reset_prerequisite_cache()
    sessions = _outline(*titles)
    assert _check(sessions, "Session 03", tech)["prerequisite_checked"] is True
    assert _check(sessions, "Session 02", tech)["prerequisite_checked"] is True
    state = {"session_id": "Session 01", "technology_stack": tech, "course_dir_name": "pms/Mon", "course_curriculum": json.dumps(sessions)}
    with pytest.raises(ValueError, match="Session 01.*BLOCKER"):
        graph.node_prerequisite_check(state)
    assert not state.get("prerequisite_checked")  # điểm lưu của lesson bị chặn không được ghi là đã kiểm

    lines = [line for line in capsys.readouterr().out.splitlines() if "[Tiên quyết]" in line]
    assert len(lines) == 1 and "Session 01" in lines[0] and "prerequisite_report.md" in lines[0]
    assert "Session 02" not in lines[0] and "Session 03" not in lines[0]
    report = (tmp_path / "output" / "pms" / "Mon" / "prerequisite_report.md").read_text(encoding="utf-8")
    assert "[BLOCKER] Session 01" in report


def test_course_without_blocker_prints_no_line(tmp_path, monkeypatch, capsys):
    guard = importlib.import_module("agents.prerequisite_guard_agent")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(guard, "_extract_concept_registry", lambda sessions, stack: {})
    graph.reset_prerequisite_cache()
    for session in _pm():
        assert _check(_pm(), session["session_id"])["prerequisite_checked"] is True
    assert "[Tiên quyết]" not in capsys.readouterr().out


def test_blocked_sessions_come_from_the_guard(monkeypatch):
    """Chu trình phụ thuộc thuộc về mọi buổi trong vòng; vi phạm không gắn được với buổi nào thì cả môn dừng."""
    guard = importlib.import_module("agents.prerequisite_guard_agent")
    monkeypatch.setattr(guard, "_extract_concept_registry", lambda sessions, stack: {})
    monkeypatch.setattr(guard, "detect_cycles", lambda edges: [["Session 01", "Session 02", "Session 01"]])
    result = guard.prerequisite_guard_agent(_pm(), "python/core")
    assert result["blocked_sessions"] == ["Session 01", "Session 02"] and result["unassigned_blockers"] == 0
    monkeypatch.setattr(guard, "detect_cycles", lambda edges: [["Buổi lạ"]])
    result = guard.prerequisite_guard_agent(_pm(), "python/core")
    assert result["blocked_sessions"] == [] and result["unassigned_blockers"] == 1

    graph.reset_prerequisite_cache()
    monkeypatch.setattr(guard, "run_prerequisite_check_for_pm", lambda **k: (False, result))
    with pytest.raises(ValueError, match="1 vi phạm BLOCKER"):
        _check(_pm(), "Session 03")


def test_tech_stack_is_detected_by_the_llm(monkeypatch):
    seen = []

    def fake(system_prompt, user_prompt, json_mode=False, agent_name="", session_id="", lesson_id="", response_schema=None):
        seen.append((agent_name, user_prompt))
        return "`Database/SQL`\n"

    monkeypatch.setattr("core.llm.call_llm", fake)
    assert detect_tech_stack_from_curriculum(_pm(), "Co_so_du_lieu.xlsx") == "database/sql"
    assert len(seen) == 1 and "Co so du lieu" in seen[0][1]


def test_orientation_block_does_not_reject_the_quiz_of_the_first_lesson(monkeypatch):
    """Khối định hướng nêu chủ đề các buổi sau theo thiết kế; html_ux_reviewer đã bỏ qua khối này, sandbox_testing_agent thì chưa."""
    monkeypatch.setenv("GEMINI_API_KEY", "khoa-gia")
    monkeypatch.setattr("agents.reviewer_agents.call_llm", lambda *a, **k: '{"status": "APPROVED", "feedback": ""}', raising=False)
    monkeypatch.setattr("core.llm.call_llm", lambda *a, **k: '{"status": "APPROVED", "feedback": ""}')

    def review(first, body=""):
        page = f'<section id="course-orientation"><p>Chặng 3: từ điển</p></section><section id="section-1"><p>Vòng lặp {body}</p></section>'
        return sandbox_testing_agent({"session_id": "Session 01", "lesson_id": "Lesson 01", "technology_stack": "python", "html_content": page,
                                      "quiz_json": [], "forbidden_scope": ["từ điển"], "is_first_lesson": first, "review_logs": []})["status"]

    assert review(first=True) == "APPROVED"
    assert review(first=True, body="từ điển") == "REJECTED"
    assert review(first=False) == "REJECTED"


def test_lesson_title_stays_as_in_the_pm(monkeypatch):
    """Tên lesson đi qua ba lượt LLM (chuẩn đầu ra, lịch, SSOT); model viết lại thì tên trong bài đọc từng lệch với PM."""
    monkeypatch.setattr(graph, "knowledge_base_agent", lambda *a: {"session_title": "Tên do model đặt", "concepts": {"a": "b"}})
    monkeypatch.setattr(graph, "save_state_checkpoint", lambda state: None)
    state = {"technology_stack": "python", "program_structure": {}, "core_ssot": {"session_title": "Vòng lặp for", "lesson_details": "x"}}
    ssot = graph.node_lock_ssot(state)["core_ssot"]
    assert (ssot["session_title"], ssot["concepts"], ssot["lesson_details"]) == ("Vòng lặp for", {"a": "b"}, "x")
