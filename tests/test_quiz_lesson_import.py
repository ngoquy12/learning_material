"""Quiz lesson xuất đúng chuẩn import LMS: xlsx 16 cột (sheet `Template Import Quiz`) và quiz.md đọc được bởi gate."""
import json
from pathlib import Path

import openpyxl

from core.harness.gates.quiz import LESSON_HEADERS, LESSON_SHEET, check_quiz_lesson, parse_quiz_md
from core.harness.options import VerifyOptions
from core.lms_html import to_lms_html
from core.quiz_excel import export_lesson_quiz_to_excel, write_lesson_quiz_markdown

FIXTURE = Path(__file__).parent / "fixtures" / "quiz_lesson_sample.json"


def _questions():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def _rows(path):
    wb = openpyxl.load_workbook(path)
    try:
        assert wb.sheetnames == [LESSON_SHEET]
        ws = wb[LESSON_SHEET]
        return ws, [list(r) for r in ws.iter_rows(values_only=True)]
    finally:
        wb.close()


def test_xlsx_dung_sheet_16_cot_va_kieu_o(tmp_path):
    qs = _questions()
    out = tmp_path / "q.xlsx"
    export_lesson_quiz_to_excel(qs, str(out))
    ws, rows = _rows(out)
    assert tuple(rows[0]) == LESSON_HEADERS
    assert len(rows) == 1 + len(qs)
    # LMS hiển thị ô Excel dạng HTML: mã trong dấu ` phải thành <code>, không còn dấu ` thô.
    assert any("<code>RikkeiClass21/library-app</code>" in row[0] for row in rows[1:])
    assert not any("`" in str(cell) for row in rows[1:] for cell in row)
    for q, row in zip(qs, rows[1:]):
        assert row[0] == to_lms_html(q["question"])
        assert row[1] == "SINGLE_CHOICE"
        assert row[2] == 1 and isinstance(row[2], int)
        assert row[3:7] == [to_lms_html(o) for o in q["options"]]
        assert row[7:15] == [None] * 8
        assert row[15] == str(q["correct_option_index"] + 1)
        assert isinstance(row[15], str)
    assert ws.column_dimensions["A"].width == 45
    assert ws["A1"].font.b


def test_xlsx_cau_hon_4_phuong_an_va_nhieu_dap_an(tmp_path):
    qs = [
        {"question": "Sáu lựa chọn?", "options": ["a", "b", "c", "d", "e", "f"], "correct_option_index": 5},
        {"question": "Nhiều đáp án?", "options": ["a", "b", "c", "d"], "correct_option_index": [0, 2]},
    ]
    out = tmp_path / "q.xlsx"
    export_lesson_quiz_to_excel(qs, str(out))
    _, rows = _rows(out)
    assert rows[1][3:9] == ["a", "b", "c", "d", "e", "f"]
    assert rows[1][1] == "SINGLE_CHOICE" and rows[1][15] == "6"
    assert rows[2][1] == "MULTIPLE_CHOICE" and rows[2][15] == "1,3"
    assert rows[2][7:9] == [None, None]


def test_md_dung_dinh_dang(tmp_path):
    qs = _questions()
    md = tmp_path / "quiz.md"
    write_lesson_quiz_markdown(qs, str(md), "Bài học mẫu")
    text = md.read_text(encoding="utf-8")
    assert text.startswith("# Quizz lesson: Bài học mẫu\n")
    assert "### Câu 1 (SYNTAX)" in text
    assert "**Đáp án đúng:** C" in text  # correct_option_index 2 của câu 1
    assert text.count("**Giải thích:**") == 5
    assert text.count("**Phản hồi khi chọn sai:**") == 5
    assert text.count("\n---\n") == 5
    # Dấu '---' dính ở cuối instant_feedback trong quiz.json không được lặp thành hai vạch.
    assert " ---" not in text
    parsed = parse_quiz_md(text)
    assert [q.answer for q in parsed] == ["C", "D", "D", "B", "A"]
    assert all(list(q.options) == ["A", "B", "C", "D"] for q in parsed)


def test_md_va_xlsx_qua_cong_harness(tmp_path):
    qs = _questions()
    folder = tmp_path / "Quizz lesson"
    write_lesson_quiz_markdown(qs, str(folder / "quiz.md"), "Bài học mẫu")
    export_lesson_quiz_to_excel(qs, str(folder / "Quizz_Session01_Lesson01.xlsx"))
    (folder / "quiz.json").write_text(json.dumps(qs, ensure_ascii=False), encoding="utf-8")
    result = check_quiz_lesson(folder, VerifyOptions())
    errors = [f for f in result.findings if f.severity == "error"]
    assert errors == [], [f.message for f in errors]
    assert result.detail["questions"] == {"-": 5}


def test_artifact_writer_ghi_quiz_md_canh_quiz_json(tmp_path):
    from core.artifact_writer import write_state_artifacts_to_disk

    curriculum = [{"session_id": "Session 01", "title": "S",
                   "lessons": [{"lesson_id": "Lesson 01", "title": "Bài học mẫu"}]}]
    state = {
        "session_id": "Session 01", "lesson_id": "Lesson 01", "requested_parts": ["quiz"],
        "quiz_json": _questions(), "full_curriculum": json.dumps(curriculum, ensure_ascii=False),
    }
    lesson_dir = tmp_path / "Lesson 01 - Bai hoc mau"
    write_state_artifacts_to_disk(state, lesson_dir)
    folder = lesson_dir / "Quizz lesson"
    md = (folder / "quiz.md").read_text(encoding="utf-8")
    assert md.startswith("# Quizz lesson: Bài học mẫu")
    assert (folder / "quiz.json").exists()
    result = check_quiz_lesson(folder, VerifyOptions())
    assert [f.message for f in result.findings if f.severity == "error"] == []


def test_xlsx_cau_nhieu_dap_an_2_diem_cau_mot_dap_an_1_diem(tmp_path):
    # Tệp mẫu LMS (quiz_import_template.xlsx) dùng points=2 cho MULTIPLE_CHOICE.
    qs = [
        {"question": "Một đáp án?", "options": ["a", "b", "c", "d"], "correct_option_index": 1},
        {"question": "Nhiều đáp án?", "options": ["a", "b", "c", "d"], "correct_option_index": [0, 2]},
    ]
    out = tmp_path / "q.xlsx"
    export_lesson_quiz_to_excel(qs, str(out))
    _, rows = _rows(out)
    assert rows[1][1] == "SINGLE_CHOICE" and rows[1][2] == 1
    assert rows[2][1] == "MULTIPLE_CHOICE" and rows[2][2] == 2 and isinstance(rows[2][2], int)
