"""Thư mục Session, Lesson đang có mà đường dẫn vượt 260 ký tự (giới hạn MAX_PATH của Windows)."""
from __future__ import annotations

import os
import shutil
from pathlib import Path

import pytest

from agents.creators import common_utils
from cli.curriculum_parser import lesson_dir_for, session_dir_for
from core.course_layout import find_numbered_dir, lesson_path, session_path, to_long_path
from core.course_titles import translate_course_titles

SESSION = "Session 01 - " + "x" * 100
LESSON = "Lesson 01 - " + "y" * 100
SESSIONS = [{"session_id": "Session 01", "title": "Buổi một",
             "lessons": [{"lesson_id": "Lesson 01", "title": "Bài một"}]}]


@pytest.fixture
def course(tmp_path):
    """Môn dài khoảng 190 ký tự (còn dưới giới hạn), thư mục buổi và lesson bên trong thì vượt."""
    course_dir = tmp_path / ("c" * max(1, 190 - len(str(tmp_path))))
    to_long_path(course_dir / SESSION / LESSON).mkdir(parents=True)
    assert len(str(course_dir / SESSION)) > 260
    yield course_dir
    # Tự dọn: pytest không chắc xóa được cây đường dẫn dài.
    shutil.rmtree(to_long_path(course_dir), ignore_errors=True)


def test_long_session_folder_is_kept(course):
    assert find_numbered_dir(course, "Session 01") == course / SESSION
    assert session_path(course, "Session 01", "New") == course / SESSION


def test_lesson_inside_long_session_is_kept(course):
    assert lesson_path(course / SESSION, "Lesson 01", "New") == course / SESSION / LESSON


def test_caller_path_form_is_preserved(course, monkeypatch):
    long_course = to_long_path(course)
    assert find_numbered_dir(long_course, "Session 01") == long_course / SESSION
    monkeypatch.chdir(course.parent)
    assert find_numbered_dir(Path(course.name), "Session 01") == Path(course.name) / SESSION


def test_cli_dirs_reuse_long_folders(course):
    session_dir = session_dir_for(course, {"session_id": "Session 01", "title_en": "New"})
    assert session_dir == to_long_path(course / SESSION)
    lesson_dir = lesson_dir_for(session_dir, {"lesson_id": "Lesson 01", "title_en": "New"})
    assert lesson_dir == to_long_path(course / SESSION / LESSON)


def test_state_lesson_dir_reuses_long_folders(course, monkeypatch):
    # get_lesson_dir dựng đường dẫn từ vị trí của common_utils, nên trỏ nó vào cây tạm.
    repo = course.parent
    monkeypatch.setattr(common_utils, "__file__", str(repo / "agents" / "creators" / "common_utils.py"))
    name = "m" * len(course.name)
    course_dir = repo.resolve() / "output" / "pms" / name
    to_long_path(course_dir / SESSION / LESSON).mkdir(parents=True)
    try:
        state = {"course_dir_name": name, "session_id": "Session 01", "lesson_id": "Lesson 01"}
        assert common_utils.get_lesson_dir(state) == course_dir / SESSION / LESSON
    finally:
        shutil.rmtree(to_long_path(repo / "output"), ignore_errors=True)


def test_no_llm_call_when_long_folders_exist(course):
    def llm(system_prompt, user_prompt):
        pytest.fail("không được gọi LLM khi thư mục đã có")

    assert translate_course_titles(SESSIONS, course, llm=llm) == {}


@pytest.mark.skipif(os.name != "nt", reason="tiền tố \\\\?\\ chỉ có trên Windows")
def test_long_form_of_unc_path():
    assert str(to_long_path(Path(r"\\server\share\mon"))) == r"\\?\UNC\server\share\mon"
