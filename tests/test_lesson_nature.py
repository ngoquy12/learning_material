"""Loại trang và tính chất "không có mã" của một lesson: quyết định một lần trong workflow, mọi nơi đọc cùng kết quả."""
from pathlib import Path

import pytest
from bs4 import BeautifulSoup

from core.course_nature import lesson_is_non_code, non_code_of_state
from core.harness.gates.reading import check_reading, page_kind
from core.harness.options import VerifyOptions
from core.renderers.reading_renderer import assemble_reading_html
from core.validators.reading_validator import validate_reading_material

FIXTURE = Path(__file__).parent / "fixtures" / "harness" / "reading_ok.html"


@pytest.mark.parametrize("stack,course,lesson,non_code", [
    ("python", "IT-301 Phân tích thiết kế giải thuật", "Độ phức tạp", False),
    ("python/core", "IT-301 Phan tich thiet ke giai thuat", "UML", False),
    ("java/oop", "IT202 Java OOP", "Sơ đồ lớp UML và quan hệ giữa các lớp", False),
    ("c++", "Lập trình hướng đối tượng", "Class diagram", False),
    ("web/frontend", "PM IT103 UI UX", "Bố cục", True),
    ("python", "PM IT103 UI UX", "Bố cục", True),
    ("java", "Phân tích thiết kế hệ thống", "Bài mở đầu", True),
    ("system_analysis/uml", "KS26", "Ký hiệu", True),
    ("agile_scrum", "KS26", "Vai trò", True),
    ("database/sql", "Cơ sở dữ liệu", "Truy vấn", False),
])
def test_nature_of_a_lesson(stack, course, lesson, non_code):
    assert lesson_is_non_code(stack, course, lesson) is non_code


def test_course_name_comes_from_the_folder_and_the_pm_file():
    state = {"technology_stack": "python", "course_dir_name": "pms/KS26", "core_ssot": {"session_title": "Mảng"}}
    assert non_code_of_state({**state, "course_key": "PM_IT103_UI_UX"}) is True
    assert non_code_of_state({**state, "course_dir_name": "pms/PM_IT103_UI_UX"}) is True
    assert non_code_of_state(state) is False
    assert non_code_of_state({**state, "is_non_code": True}) is True  # quyết định đã ghi thắng việc đoán lại


# ---------------------------------------------------------------- mọi nơi soạn học liệu đọc quyết định trong state

class _Stop(Exception):
    pass


def _prompt_of(monkeypatch, module, agent, state) -> str:
    seen = []

    def capture(system_prompt, user_prompt, *args, **kwargs):
        seen.append(system_prompt + "\n" + user_prompt)
        raise _Stop

    monkeypatch.setattr(module, "call_llm", capture)
    try:
        agent(state)
    except Exception:  # agent có thể bọc _Stop trong lỗi của nó
        pass
    assert seen, f"{module.__name__} không gọi LLM"
    return seen[0]


def _state(non_code: bool) -> dict:
    reading = ('<section id="section-2"><h3>2.1. Khai báo</h3><p>Biến lưu giá trị của đơn hàng.</p>'
               '<pre><code class="language-python">total = 1\nprint(total)</code></pre></section>') * 5
    return {"session_id": "Session 02", "lesson_id": "Lesson 01", "technology_stack": "python/core", "session_kind": "THEORY",
            "course_dir_name": "pms/KS26", "core_ssot": {"session_title": "Biến", "lesson_details": "Khai báo biến"},
            "html_content": reading, "reading_material": reading, "artifacts_status": {"html": "APPROVED"},
            "review_logs": [], "is_non_code": non_code, "lesson_blueprint": {}}


@pytest.mark.parametrize("non_code", [False, True], ids=["co-ma", "khong-ma"])
def test_every_creator_follows_the_decision_in_the_state(monkeypatch, tmp_path, non_code):
    import agents.creators.blueprint_creator as blueprint
    import agents.creators.quiz_creator as quiz
    import agents.creators.reading_creator as reading
    import agents.creators.reading_questions_creator as questions

    monkeypatch.setattr("agents.creators.common_utils.get_lesson_dir", lambda state: tmp_path)
    monkeypatch.setattr(quiz, "get_lesson_content", lambda *args, **kwargs: {})
    markers = [
        (blueprint, blueprint.blueprint_creator_agent, "CRITICAL NON-CODE"),
        (quiz, quiz.quiz_agent, "CRITICAL NON-CODE"),
        (reading, reading.html_writer_agent, "SECTION 3 (NON-CODE)"),
        (questions, questions.reading_questions_creator_agent, "một bước quy trình"),
    ]
    found = {module.__name__: marker in _prompt_of(monkeypatch, module, agent, _state(non_code))
             for module, agent, marker in markers}
    assert set(found.values()) == {non_code}, found


def test_non_code_lesson_gets_no_course_profile(monkeypatch):
    import agents.creators.reading_creator as reading

    state = {**_state(True), "course_key": "PM_IT301_Thuat_toan"}
    assert "Hồ sơ" not in _prompt_of(monkeypatch, reading, reading.html_writer_agent, state)


def test_validator_follows_the_decision_of_the_caller():
    soup = BeautifulSoup(FIXTURE.read_text(encoding="utf-8"), "html.parser")
    for pre in soup.find(id="section-4").find_all("pre"):
        pre.decompose()
    needs_code = {flag: any("Mã sai" in e for e in validate_reading_material(
        str(soup), {"tech_stack": "python", "is_non_code": flag, "enforce_word_budget": True})[1]) for flag in (True, False)}
    assert needs_code == {True: False, False: True}


# ---------------------------------------------------------------- loại trang trong thẻ meta

@pytest.mark.parametrize("metadata,kind", [
    ({}, ("normal", False)),
    ({"is_first_lesson": True}, ("first-lesson", False)),
    ({"is_orientation": True}, ("orientation", False)),
    ({"is_non_code": True}, ("normal", True)),
])
def test_renderer_writes_the_page_kind(metadata, kind):
    page = assemble_reading_html({"problem_html": "<p>x</p>"}, {"tech_stack": "python", "lesson_title": "Biến", **metadata})
    assert page_kind(page) == kind


def test_page_without_the_meta_is_a_normal_reading():
    assert page_kind("<html><body></body></html>") == ("normal", None)
    assert page_kind('<section id="course-orientation"></section>') == ("first-lesson", None)


def _errors(tmp_path, lesson: str, html: str) -> list[str]:
    path = tmp_path / "Course" / "Session 02 - Sensors" / lesson / "reading" / "reading.html"
    path.parent.mkdir(parents=True)
    path.write_text(html, encoding="utf-8")
    return [f.message for f in check_reading(path, VerifyOptions()).findings if f.severity == "error"]


@pytest.mark.parametrize("lesson", [
    "Lesson 04 - Device Orientation API", "Lesson 05 - Customer Onboarding Flow", "Lesson 07 - Course Introduction"])
def test_gate_never_decides_orientation_from_the_folder_name(tmp_path, lesson):
    good = FIXTURE.read_text(encoding="utf-8")
    assert _errors(tmp_path / "good", lesson, good) == _errors(tmp_path / "plain", "Lesson 02 - Sensors", good)
    soup = BeautifulSoup(good, "html.parser")
    for tag in soup.select("#learn-with-ai, .selftest-question"):
        tag.decompose()
    bad = _errors(tmp_path / "bad", lesson, str(soup))
    assert bad and bad == _errors(tmp_path / "bad_plain", "Lesson 02 - Sensors", str(soup))


def test_mistake_form_of_the_prompt_bans_every_pre_in_the_overview_parts():
    from core.prompts import render_prompt

    for non_code in (True, False):
        text = render_prompt("prompts/reading_master_prompt.j2", {"tech_stack": "uml", "is_non_code_subject": non_code})
        line = next(l for l in text.splitlines() if "4.1 and 4.2 contain" in l)
        assert all(word in line for word in ("no `<pre>` at all", "Mermaid", "Gherkin"))
