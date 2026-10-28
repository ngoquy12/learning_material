"""Cờ --lesson: chạy thử một hay vài lesson thay vì cả session."""
import pytest

from cli.curriculum_parser import lesson_matches, parse_lesson_filter


def test_khong_loc_thi_lesson_nao_cung_khop():
    assert lesson_matches("Lesson 01", parse_lesson_filter(None))
    assert lesson_matches("Lesson 07", parse_lesson_filter(""))


@pytest.mark.parametrize("raw,lesson,expected", [
    ("1", "Lesson 01", True),
    ("1", "Lesson 02", False),
    ("1,3", "Lesson 03", True),
    ("Lesson 02", "Lesson 02", True),
    ("lesson 2, 4", "Lesson 04", True),
    ("2", "Lesson 12", False),
])
def test_khop_theo_so_lesson(raw, lesson, expected):
    assert lesson_matches(lesson, parse_lesson_filter(raw)) is expected


def test_gia_tri_khong_phai_so_bi_tu_choi():
    with pytest.raises(ValueError):
        parse_lesson_filter("abc")


def test_co_lesson_trong_parser_cli():
    import cli.args as a
    import inspect
    src = inspect.getsource(a)
    assert '"--lesson"' in src


def test_chay_thu_lesson_khong_sinh_tai_nguyen_cap_session():
    from cli.curriculum_parser import run_session_level_assets
    assert run_session_level_assets(parse_lesson_filter("1")) is False
    assert run_session_level_assets(parse_lesson_filter("2,3")) is False
    assert run_session_level_assets(parse_lesson_filter("")) is True
    assert run_session_level_assets(set()) is True
