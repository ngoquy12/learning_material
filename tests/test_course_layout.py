import unicodedata

import pytest

from core.course_layout import (
    ACTIVE_STAGE, FOLDERS, LayoutError, file_name, find_numbered_dir, folder_name,
    is_retired_name, kind_of_folder, lesson_path, normalize_name, session_path,
)


def test_folder_table():
    assert ACTIVE_STAGE == 1
    assert {k: (f.new, f.old, f.stage) for k, f in FOLDERS.items()} == {
        "reading": ("reading", ("Bài đọc",), 1),
        "reading_questions": ("reading_questions", ("Câu hỏi bài đọc",), 1),
        "lesson_quiz": ("lesson_quiz", ("Quizz lesson",), 1),
        "entrance_quiz": ("entrance_quiz", ("Quizz session",), 1),
        "exit_quiz": ("exit_quiz", ("Quizz session",), 1),
        "homework": ("homework", ("Bài tập",), 2),
        "practice_exercises": ("legacy", ("Bài tập",), 2),
        "lab_guide": ("lab_guide", ("Bài thực hành",), 2),
        "practice_quiz": ("legacy", ("Câu hỏi Quizz",), 2),
        "slide_pptx": ("slides", ("Slide bài giảng",), 3),
        "slide_html": ("slides", ("Bài giảng trên lớp",), 3),
        "video": ("video", ("Video",), 3),
        "mini_project": ("mini_project", ("Mini project",), 3),
        "exam_practical": ("legacy", ("Đề thi thực hành",), 3),
        "exam_mcq": ("legacy", ("Đề thi trắc nghiệm",), 3),
        "exam_oral": ("legacy", ("Câu hỏi vấn đáp",), 3),
        "entrance_test": ("legacy", ("Bài kiểm tra đầu giờ",), 3),
        "srs": ("legacy", ("Tài liệu đặc tả SRS",), 3),
    }
    assert all(kind == folder.kind for kind, folder in FOLDERS.items())


def test_folder_name_follows_active_stage():
    assert folder_name("reading") == "reading"
    assert folder_name("homework") == "Bài tập"
    assert is_retired_name("Bai doc") and is_retired_name("Quizz session")
    assert not is_retired_name("Bài tập") and not is_retired_name("reading")


def test_retired_names_accept_decomposed_accents():
    assert is_retired_name(unicodedata.normalize("NFD", "Câu hỏi bài đọc"))
    assert not is_retired_name("Slide bài giảng") and not is_retired_name("legacy")


@pytest.mark.parametrize("name, kind", [
    ("reading", "reading"), ("Bài đọc", "reading"), ("bai doc", "reading"),
    ("Cau hoi bai doc", "reading_questions"), ("exit_quiz", "exit_quiz"),
    ("slides", "slide_pptx"), ("Bai giang tren lop", "slide_html"),
    ("Bài tập", "homework"), ("Đề thi trắc nghiệm", "exam_mcq"), ("De thi trac nghiem", "exam_mcq"),
    ("legacy", None), ("Quizz session", None), ("Thư mục khác", None),
])
def test_kind_of_folder(name, kind):
    assert kind_of_folder(name) == kind


def test_file_names():
    assert file_name("reading", "html") == "reading.html"
    assert file_name("lesson_quiz", "xlsx", "Session 01", "Lesson 01") == "lesson_quiz_s01_l01.xlsx"
    assert file_name("lesson_quiz", "json") == "quiz.json"
    assert file_name("lesson_quiz", "md") == "quiz.md"
    assert file_name("exit_quiz", "xlsx") == "exit_quiz.xlsx"
    assert file_name("slide_html", "html") == "slides.html"


def test_lesson_quiz_excel_needs_numbers():
    with pytest.raises(LayoutError):
        file_name("lesson_quiz", "xlsx", "Session 01")


def test_existing_folder_kept_as_is(tmp_path):
    (tmp_path / "Session 01 - Tên cũ").mkdir()
    (tmp_path / "Session 010").mkdir()
    assert session_path(tmp_path, "Session 01", "New Title").name == "Session 01 - Tên cũ"
    assert session_path(tmp_path, "Session 02", "Lists").name == "Session 02 - Lists"
    assert session_path(tmp_path, "Session 03").name == "Session 03"
    assert not (tmp_path / "Session 02 - Lists").exists()


def test_lesson_folder_found_by_number(tmp_path):
    (tmp_path / "lesson 2 - Cũ").mkdir()
    (tmp_path / "Lesson 03.md").write_text("", encoding="utf-8")
    assert lesson_path(tmp_path, "Lesson 02", "New").name == "lesson 2 - Cũ"
    assert lesson_path(tmp_path, "Lesson 03", "Loops").name == "Lesson 03 - Loops"
    assert find_numbered_dir(tmp_path / "không có", "Lesson 01") is None


def test_id_without_number_matches_by_name(tmp_path):
    (tmp_path / "Ôn tập - Cũ").mkdir()
    assert session_path(tmp_path, "Ôn tập", "Review").name == "Ôn tập - Cũ"
    assert find_numbered_dir(tmp_path, "Ôn") is None


def test_duplicate_number_stops(tmp_path):
    (tmp_path / "Session 01 - A").mkdir(); (tmp_path / "Session 1 - B").mkdir()
    with pytest.raises(LayoutError, match="Session 01 - A.*Session 1 - B"):
        find_numbered_dir(tmp_path, "Session 01")


def test_registry_shares_normalize_name():
    from core.harness import registry

    assert registry.normalize_name is normalize_name
