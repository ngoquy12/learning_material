"""Loại ghép viết bằng dấu gạch hay chấm phẩy, và cảnh báo khi loại buổi trái với tên buổi."""
import pytest

from cli.curriculum_parser import type_title_conflict
from core.session_types import declared_session_type


@pytest.mark.parametrize("value,declared", [
    ("Lý thuyết - Thực hành", "COMBINED"), ("Lý thuyết-Thực hành", "COMBINED"), ("Thực hành – Lý thuyết", "COMBINED"),
    ("Lý thuyết — Thực hành", "COMBINED"), ("Lý thuyết; Thực hành", "COMBINED"), ("Theory - Practice", "COMBINED"),
    ("mini-project", "MINI_PROJECT"), ("Lý thuyết - nâng cao", "THEORY"), ("Thực hành - buổi 2", "PRACTICE"),
    ("Thi - thực hành", "EXAM"), ("Dự án - thực hành", "FINAL_PROJECT"), ("Lý thuyết", "THEORY"),
])
def test_declared_type_with_separators(value, declared):
    assert declared_session_type({"session_type": value}) == declared


@pytest.mark.parametrize("kind,title,used,suggested", [
    ("Lý thuyết", "Thi cuối môn", "buổi bài đọc", "bài thi"),
    ("Lý thuyết", "Hackathon cuối khóa", "buổi bài đọc", "dự án"),
    ("Thực hành", "Mini project quản lý kho", "buổi thực hành", "dự án"),
    ("Dự án", "Thi giữa kỳ", "dự án", "bài thi"),
    ("Lý thuyết", "Giới thiệu lộ trình môn học", "buổi bài đọc", "buổi định hướng"),
])
def test_conflict_names_the_session_the_type_and_the_title(kind, title, used, suggested):
    message = type_title_conflict({"session_id": "Session 07", "session_type": kind, "title": title})
    assert all(part in message for part in ("Session 07", kind, title, used, suggested)), message


@pytest.mark.parametrize("session", [
    {"session_type": "Lý thuyết", "title": "Vòng lặp for"},
    {"session_type": "Thực hành", "title": "Vòng lặp for"},          # tên buổi không gợi ý luồng nào
    {"session_type": "Thi", "title": "Tổng kết"},
    {"session_type": "Thi cuối môn", "title": "Thi cuối môn"},
    {"session_type": "Hackathon", "title": "Hackathon giữa kỳ"},
    {"session_type": "Kiểm tra", "title": "Thi giữa kỳ"},              # loại này để tên buổi quyết định
    {"session_type": "Lý thuyết - Thực hành", "title": "Thực hành vòng lặp"},
    {"session_type": "Lý thuyết", "type_missing": True, "title": "Thi cuối môn"},
])
def test_no_warning_when_type_and_title_agree(session):
    assert type_title_conflict({"session_id": "Session 01", **session}) is None
