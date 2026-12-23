"""core/draft_guard.py: nhận ra bản đã có người sửa và cất bản nháp cũ của pipeline."""
from __future__ import annotations

import openpyxl
import pytest

from core.draft_guard import edited_files, edited_quiz_questions, replacing_draft, snapshot

STACK = "python/core"


@pytest.fixture
def lesson(tmp_path):
    folder = tmp_path / "reading"
    folder.mkdir()
    (folder / "reading.html").write_text("<p>bản 1</p>", encoding="utf-8")
    (folder / "reading.md").write_text("bản 1\n\n```\ndef f():\n\treturn 1\n```\n", encoding="utf-8")
    return tmp_path


def test_untouched_files_are_not_edited_even_after_the_pipeline_normalises_them(lesson):
    recorded = snapshot(lesson, "html", STACK)
    from core.code_style import normalize_markdown_tree

    assert normalize_markdown_tree(lesson, STACK)  # bước cuối lượt chạy sửa nhãn khối mã trong tệp .md
    page = lesson / "reading" / "reading.html"
    page.write_bytes(page.read_bytes().replace(b"\n", b"\r\n"))
    assert edited_files(lesson, "html", recorded, STACK) == []


def test_any_changed_file_or_unknown_origin_counts_as_edited(lesson):
    recorded = snapshot(lesson, "html", STACK)
    (lesson / "reading" / "reading.md").write_text("sửa tay", encoding="utf-8")
    assert edited_files(lesson, "html", recorded, STACK) == ["reading/reading.md"]
    assert edited_files(lesson, "html", None, STACK) == ["reading/reading.html", "reading/reading.md"]


def test_saving_a_workbook_again_is_not_an_edit_but_a_comment_is(tmp_path):
    folder = tmp_path / "lesson_quiz"
    folder.mkdir()
    path = folder / "lesson_quiz_s01_l01.xlsx"
    workbook = openpyxl.Workbook()
    workbook.active.append(["question_content", "answer_1"])
    workbook.active.append(["Câu 1", "a"])
    workbook.save(path)
    recorded = snapshot(tmp_path, "quiz", STACK)
    openpyxl.load_workbook(path).save(path)
    assert edited_files(tmp_path, "quiz", recorded, STACK) == []
    workbook = openpyxl.load_workbook(path)
    workbook.active["A2"].comment = openpyxl.comments.Comment("xem lại", "GV")
    workbook.save(path)
    assert edited_files(tmp_path, "quiz", recorded, STACK) == ["lesson_quiz/lesson_quiz_s01_l01.xlsx"]
    assert edited_quiz_questions(tmp_path, ["lesson_quiz/lesson_quiz_s01_l01.xlsx"]) == [{"question_content": "Câu 1", "answer_1": "a"}]


def _replace(lesson, content, recorded):
    with replacing_draft(lesson, "html", recorded, STACK):
        (lesson / "reading" / "reading.html").write_text(content, encoding="utf-8")


def test_replaced_drafts_never_overwrite_each_other(lesson):
    for n in (2, 3):
        _replace(lesson, f"<p>bản {n}</p>", snapshot(lesson, "html", STACK))
    legacy = lesson / "legacy" / "reading"
    assert {p.name: p.read_text(encoding="utf-8")[:12] for p in legacy.glob("*.html")} == {
        "reading.html": "<p>bản 1</p>", "reading_2.html": "<p>bản 2</p>"}


def test_nothing_is_archived_when_the_write_fails_or_changes_nothing(lesson):
    recorded = snapshot(lesson, "html", STACK)
    _replace(lesson, "<p>bản 1</p>", recorded)
    with pytest.raises(OSError):
        with replacing_draft(lesson, "html", recorded, STACK):
            raise OSError("tệp đang mở")
    assert not (lesson / "legacy").exists()
    _replace(lesson, "<p>bản 2</p>", None)  # --force: không cất
    assert not (lesson / "legacy").exists()


def test_a_branch_writes_only_its_own_part(tmp_path, monkeypatch):
    """Nhánh câu hỏi bài đọc mang bộ quiz cũ trong state; ghi cả state thì đè lên bộ mà nhánh quiz vừa sinh."""
    import core.graph as graph

    monkeypatch.setattr("agents.creator_agents.get_lesson_dir", lambda state: tmp_path)
    state = {"session_id": "Session 01", "lesson_id": "Lesson 01", "technology_stack": STACK, "requested_parts": ["html", "quiz"],
             "html_content": "<p>cũ</p>", "reading_questions_markdown": "# Câu hỏi", "quiz_json": [{"question": "cũ", "options": ["a", "b"]}]}
    graph._write_part(state, "reading_questions")
    assert {p.name for p in tmp_path.rglob("*") if p.is_file()} == {"reading_questions.md"}
    assert set(state["written_hashes"]) == {"reading_questions"}
