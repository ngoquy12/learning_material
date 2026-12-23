import copy
import shutil

import pytest

from core.harness.course_spec import load_spec
from core.harness.planner import PlanError, build_tasks, resolve_target
from tests.harness._course_spec_samples import VALID, make_course_tree, write_yaml


def _spec(tmp_path, data):
    course = make_course_tree(tmp_path, data)
    return load_spec(write_yaml(course, data)), course


def _by_id(tasks):
    return {t.id: t for t in tasks}


def _theory_only(exercises=2):
    data = copy.deepcopy(VALID)
    data["sessions"] = data["sessions"][:1]
    data["sessions"][0]["exercises"] = exercises
    return data


def test_ids_and_waves(tmp_path):
    spec, course = _spec(tmp_path, _theory_only())
    tasks = _by_id(build_tasks(spec, course))
    assert set(tasks) == {
        "s01/l01/reading", "s01/l02/reading",
        "s01/l01/reading_questions", "s01/l02/reading_questions",
        "s01/l01/quiz_lesson", "s01/l02/quiz_lesson",
        "s01/exit_quiz", "s01/exercise_1", "s01/exercise_2", "s01/slide_html",
    }
    for tid, task in tasks.items():
        assert task.wave == (1 if tid.endswith("/reading") else 2)
    assert tasks["s01/exit_quiz"].depends_on == ["s01/l01/reading", "s01/l02/reading"]
    assert tasks["s01/exit_quiz"].skill == "quizz_session"
    assert tasks["s01/l01/reading_questions"].gate == "reading_questions"
    assert tasks["s01/l01/reading"].gate == "reading"
    built = build_tasks(spec, course)
    assert built == sorted(built, key=lambda t: (t.wave, t.id))


def test_practice_depends_on_previous_theory(tmp_path):
    data = copy.deepcopy(VALID)
    data["sessions"][1]["resources"] = ["lab"]
    data["sessions"][1]["exercises"] = 0
    spec, course = _spec(tmp_path, data)
    lab = _by_id(build_tasks(spec, course))["s02/lab"]
    assert lab.depends_on == ["s01/l01/reading", "s01/l02/reading"]
    assert lab.wave == 2


def test_practice_exercises_depend_on_dep_sessions(tmp_path):
    spec, course = _spec(tmp_path, copy.deepcopy(VALID))
    ex = _by_id(build_tasks(spec, course))["s02/exercise_1"]
    assert ex.depends_on == ["s01/l01/reading", "s01/l02/reading"]


def test_resolve_ks26_folders(tmp_path):
    spec, course = _spec(tmp_path, copy.deepcopy(VALID))
    d = course / "Session 01 - Ly thuyet" / "Lesson 01 - Tong quan" / "reading"
    d.mkdir()
    (d / "reading.html").write_text("x", encoding="utf-8")
    t = _by_id(build_tasks(spec, course))["s01/l01/reading"]
    assert t.target == (d / "reading.html").resolve()


def test_missing_session_on_disk(tmp_path):
    data = copy.deepcopy(VALID)
    data["sessions"].append({"folder": "Session 09 - Y", "lessons": [{"folder": "Lesson 01 - Z"}]})
    spec, course = _spec(tmp_path, data)
    shutil.rmtree(course / "Session 09 - Y")
    t = _by_id(build_tasks(spec, course))["s03/l01/reading"]
    assert t.target is None
    assert t.target_hint == "Session 09 - Y/Lesson 01 - Z/reading/reading.html"


def test_exercise_folder_match(tmp_path):
    spec, course = _spec(tmp_path, _theory_only(exercises=3))
    base = course / "Session 01 - Ly thuyet" / "Bai tap"
    for n in ("1_a", "2_b", "tai_lieu_giang_vien"):
        (base / n).mkdir(parents=True)
    tasks = _by_id(build_tasks(spec, course))
    assert tasks["s01/exercise_1"].target == (base / "1_a").resolve()
    assert tasks["s01/exercise_3"].target is None
    assert tasks["s01/exercise_3"].target_hint == "Session 01 - Ly thuyet/Bai tap/3_..."


def test_pptx_first_file(tmp_path):
    d = tmp_path / "Slide bai giang"
    d.mkdir()
    for n in ("b.pptx", "a.pptx", "~$a.pptx"):
        (d / n).write_text("x")
    assert resolve_target(tmp_path, ["Slide bai giang"], "*.pptx") == d / "a.pptx"


def test_hint_uses_folder_on_disk(tmp_path):
    spec, course = _spec(tmp_path, copy.deepcopy(VALID))
    (course / "Session 01 - Ly thuyet" / "Lesson 01 - Tong quan" / "Reading").mkdir()
    t = _by_id(build_tasks(spec, course))["s01/l01/reading"]
    assert t.target is None
    assert t.target_hint == "Session 01 - Ly thuyet/Lesson 01 - Tong quan/Reading/reading.html"


def _ks26(tmp_path):
    data = copy.deepcopy(VALID)
    data["sessions"].append({"folder": "Session 03 - Theory", "resources": ["quiz_session", "slide_pptx"]})
    return _spec(tmp_path, data)


def test_hints_use_table_names(tmp_path):
    """Đợt 1 dùng tên KS26; loại của đợt 2 và 3 còn giữ tên cũ."""
    spec, course = _ks26(tmp_path)
    tasks = _by_id(build_tasks(spec, course))
    lesson = "Session 01 - Ly thuyet/Lesson 01 - Tong quan"
    assert tasks["s01/l01/reading"].target_hint == f"{lesson}/reading/reading.html"
    assert tasks["s01/l01/reading_questions"].target_hint == f"{lesson}/reading_questions/reading_questions.md"
    assert tasks["s01/l01/quiz_lesson"].target_hint == f"{lesson}/lesson_quiz"
    assert tasks["s01/exit_quiz"].target_hint == "Session 01 - Ly thuyet/exit_quiz"
    assert tasks["s01/exercise_1"].target_hint == "Session 01 - Ly thuyet/Bài tập/1_..."
    assert tasks["s01/slide_html"].target_hint == "Session 01 - Ly thuyet/Bài giảng trên lớp/slides.html"
    assert tasks["s02/lab"].target_hint == "Session 02 - Thuc hanh/Bài thực hành/lab_guide.md"


def test_program_field_has_no_effect(tmp_path):
    course = make_course_tree(tmp_path, VALID)

    def tasks_of(program):
        data = copy.deepcopy(VALID)
        data["program"] = program
        return build_tasks(load_spec(write_yaml(course, data)), course)

    assert tasks_of("") == tasks_of("KS26")
    assert load_spec(write_yaml(course, VALID)).program == "KS26"


def _quiz_names(tasks, sid):
    return sorted(t.id.split("/")[1] for t in tasks if t.kind == "quiz_session" and t.id.startswith(f"{sid}/"))


def test_planner_quiz_sets_first_theory_only_exit(tmp_path):
    data = copy.deepcopy(VALID)
    data["sessions"] = [
        {"folder": "Session 01 - A", "resources": ["quiz_session"]},
        {"folder": "Session 02 - B", "resources": ["quiz_session"]},
        {"folder": "Session 03 - C", "kind": "practice", "resources": ["quiz_session"]},
    ]
    spec, course = _spec(tmp_path, data)
    tasks = build_tasks(spec, course)
    assert _quiz_names(tasks, "s01") == ["exit_quiz"]
    assert _quiz_names(tasks, "s02") == ["entrance_quiz", "exit_quiz"]
    assert _quiz_names(tasks, "s03") == []  # quiz buổi chỉ cho buổi lý thuyết


def test_planner_keeps_quiz_set_already_on_disk(tmp_path):
    spec, course = _spec(tmp_path, copy.deepcopy(VALID))
    (course / "Session 01 - Ly thuyet" / "entrance_quiz").mkdir()
    assert _quiz_names(build_tasks(spec, course), "s01") == ["entrance_quiz", "exit_quiz"]


def test_stage_2_and_3_folders_resolve_by_both_names(tmp_path):
    spec, course = _spec(tmp_path, copy.deepcopy(VALID))
    session = course / "Session 01 - Ly thuyet"
    (session / "homework" / "1_basic_1_a").mkdir(parents=True)
    (session / "Bài tập" / "2_b").mkdir(parents=True)
    tasks = _by_id(build_tasks(spec, course))
    assert tasks["s01/exercise_1"].target == (session / "homework" / "1_basic_1_a").resolve()
    assert tasks["s01/exercise_2"].target == (session / "Bài tập" / "2_b").resolve()


def test_retired_folder_stops_planning(tmp_path):
    spec, course = _spec(tmp_path, copy.deepcopy(VALID))
    (course / "Session 01 - Ly thuyet" / "Lesson 01 - Tong quan" / "Bai doc").mkdir()
    with pytest.raises(PlanError, match="migrate_course_to_ks26.py"):
        build_tasks(spec, course)
