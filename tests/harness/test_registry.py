import pytest

from core.harness.registry import detect_kind, discover, normalize_name
from tests.harness.conftest import write_tree


def test_normalize():
    assert normalize_name("Slide bài giảng") == "slide bai giang"
    assert normalize_name("Bài Đọc") == "bai doc"


def test_discover(course_tree):
    found, unknown = discover(course_tree)
    kinds = sorted(k for k, _ in found)
    assert kinds == ["exercise", "lab", "quiz_lesson", "quiz_session", "reading", "reading_questions", "slide_html", "slide_pptx"]
    assert not any("node_modules" in str(p) or "tai_lieu_giang_vien" in str(p) for _, p in found)
    assert any(p.name == "README.md" for p in unknown)


def test_discover_targets_and_unknown_details(course_tree):
    found, unknown = discover(course_tree)
    by_kind = dict(found)
    assert by_kind["quiz_lesson"].is_dir() and by_kind["quiz_lesson"].name == "lesson_quiz"
    assert by_kind["quiz_session"].is_dir()
    assert by_kind["exercise"].is_dir() and by_kind["exercise"].name.startswith("1_")
    assert by_kind["slide_pptx"].name == "deck.pptx"
    names = {p.name for p in unknown}
    assert {"README.md", "HOP_DONG_CHUNG.md"} <= names
    assert "reading_questions.md" not in names
    assert "reading.md" not in names
    assert all(p.is_file() for p in unknown)
    inside = ("starter", "quiz.md", "exit_quiz.md", "node_modules", "tai_lieu_giang_vien", ".xlsx")
    assert not any(any(s in str(p) for s in inside) for p in unknown)


def test_detect_kind_on_single_file(course_tree):
    html = next(course_tree.rglob("reading.html"))
    assert detect_kind(html) == "reading"


def test_detect_kind_quiz_folder_and_files(course_tree):
    qdir = next(course_tree.rglob("lesson_quiz"))
    assert detect_kind(qdir) == "quiz_lesson"
    assert detect_kind(qdir / "quiz.md") == "quiz_lesson"
    assert detect_kind(next(qdir.glob("*.xlsx"))) == "quiz_lesson"
    sdir = next(course_tree.rglob("exit_quiz"))
    assert detect_kind(sdir) == "quiz_session"
    assert detect_kind(sdir / "exit_quiz.md") == "quiz_session"


def test_detect_kind_none_cases(course_tree):
    assert detect_kind(course_tree / "README.md") is None
    assert detect_kind(next(course_tree.rglob("reading_questions.md"))) == "reading_questions"
    assert detect_kind(next(course_tree.rglob("package.json"))) is None
    assert detect_kind(next(course_tree.rglob("HOP_DONG_CHUNG.md"))) is None


def test_sim_fragment_is_not_a_reading(course_tree):
    html = next(course_tree.rglob("reading.html"))
    sim = html.parent / "sim.html"
    sim.write_text('<div class="sim">mảnh mô phỏng</div>', encoding="utf-8")
    assert detect_kind(sim) is None
    found, unknown = discover(course_tree)
    assert sim not in [p for _, p in found]
    assert sim not in unknown
    assert html in [p for k, p in found if k == "reading"]


def test_legacy_dir_ignored(tmp_path):
    course = write_tree(tmp_path / "course", {
        "Session 01 - A/legacy/Bài tập/1_co_ban_1_x/de_bai_bai_tap.md": "x",
        "Session 01 - A/legacy/Quizz session/quizz.md": "x",
        "Session 01 - A/Lesson 01 - B/legacy/reading/reading.html": "x",
    })
    assert discover(course) == ([], [])


def test_stage_2_and_3_names_still_found(tmp_path):
    s1 = write_tree(tmp_path / "Session 01 - A", {
        "Bài tập/1_co_ban_1_x/de_bai_bai_tap.md": "x",
        "homework/2_co_ban_2_y/exercise_brief.md": "x",
        "Bài thực hành/lab_guide.md": "x",
        "Slide bài giảng/deck.pptx": "x",
        "Bài giảng trên lớp/slides.html": "x",
    })
    assert detect_kind(s1 / "Bài tập/1_co_ban_1_x") == "exercise"
    assert detect_kind(s1 / "homework/2_co_ban_2_y") == "exercise"
    assert detect_kind(s1 / "Bài thực hành/lab_guide.md") == "lab"
    assert detect_kind(s1 / "Slide bài giảng/deck.pptx") == "slide_pptx"
    assert detect_kind(s1 / "Bài giảng trên lớp/slides.html") == "slide_html"


@pytest.mark.parametrize("path", [
    "Bài đọc/reading.html", "Câu hỏi bài đọc/reading_questions.md",
    "Quizz lesson/quiz.md", "Quizz session/quizz_cuoi_gio.md",
])
def test_retired_names_are_not_recognised(tmp_path, path):
    lesson = write_tree(tmp_path / "Lesson 01 - A", {path: "x"})
    assert detect_kind(lesson / path) is None
    assert detect_kind((lesson / path).parent) is None


def test_empty_reading_questions_folder_is_reported_in_a_generated_course(tmp_path):
    from core.harness.verify import VerifyOptions, verify_path

    def notes(**opts):
        results = verify_path(tmp_path, VerifyOptions(**opts)).results
        return [(f.severity, r.path) for r in results for f in r.findings if "reading_questions/ rỗng" in f.message]

    first, second = (tmp_path / "Session 01 - A" / f"Lesson 0{i} - B" / "reading_questions" for i in (1, 2))
    first.mkdir(parents=True)
    second.mkdir(parents=True)
    assert notes() == []  # mới dựng khung, chưa sinh gì
    (first / "reading_questions.md").write_text("x", encoding="utf-8")
    assert notes() == [("warning", str(second))]
    assert notes(kind="reading") == []
