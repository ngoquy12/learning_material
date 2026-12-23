"""Cổng quiz lesson và quiz session.

Cách xlsx mã hóa đáp án đúng (đo trên tệp thật của nodejs_ai_driven/reactjs_ai_driven):
cột `isCorrect` chứa chỉ số 1-4 (1 = A ... 4 = D), có thể là số nguyên hoặc chuỗi;
các cột `right_1..right_6` của bộ lesson luôn để trống.
"""
from __future__ import annotations

import re
from pathlib import Path

import openpyxl
import pytest

from core.harness.gates import GATES
from core.harness.gates.quiz import (
    LESSON_HEADERS, SESSION_HEADERS, check_quiz_lesson, check_quiz_session, parse_quiz_md,
)
from core.harness.options import VerifyOptions

OPTS = VerifyOptions()
TAGS = ["SYNTAX", "EXECUTION_FLOW", "CODE_TRACE", "COMPARISON", "TRAP_PREDICTION"]
ANS = "ABCDA"


def lesson_md(n=5, tags=None, drop_feedback_at=None, answers=ANS) -> str:
    tags = tags or TAGS
    out = ["# Quiz - Demo", ""]
    for i in range(1, n + 1):
        out += [f"### Câu {i} ({tags[(i - 1) % len(tags)]})", f"Nội dung câu {i}?", "",
                "A. một", "B. hai", "C. ba", "D. bốn", "",
                f"**Đáp án đúng:** {answers[(i - 1) % len(answers)]}", "", "**Giải thích:** vì lý do.", ""]
        if i != drop_feedback_at:
            out += ["**Phản hồi khi chọn sai:** A sai vì.", ""]
        out += ["---", ""]
    return "\n".join(out)


def session_md(n=45) -> str:
    out = ["# Quizz cuối giờ", "", "## Nhóm: Ứng dụng thực tế (độ khó 6)", ""]
    for i in range(1, n + 1):
        out += [f"### Câu {i} (Lesson {i % 7 + 1:02d})", f"Câu hỏi {i}?", "",
                "A. một", "B. hai", "C. ba", "D. bốn", "", f"**Đáp án đúng:** {'ABCD'[i % 4]}", "",
                "- A: sai vì.", "- B: sai vì.", "- C: sai vì.", "- D: sai vì.", "", "---", ""]
    return "\n".join(out)


def lesson_xlsx(path: Path, rows=5, answers=(1, 2, 3, 4, 1), headers=None):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Template Import Quiz"
    ws.append(headers or LESSON_HEADERS)
    for i in range(rows):
        ws.append([f"<p>q{i}</p>", "SINGLE_CHOICE", 1, "a", "b", "c", "d", None, None,
                   None, None, None, None, None, None, str(answers[i % len(answers)])])
    wb.save(path)


def session_xlsx(path: Path, rows=45, headers=None, shift=0, kind="cuoi_gio"):
    """`kind` chọn ma trận độ khó/nhóm đúng chuẩn quizz_session (cuoi_gio hoặc dau_gio)."""
    from core.harness.quiz_rules import ENTRANCE_PLAN, EXIT_PLAN, plan_sequence

    plan = plan_sequence(ENTRANCE_PLAN if kind == "dau_gio" else EXIT_PLAN)
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Template Import Quiz"
    ws.append(headers or SESSION_HEADERS)
    for i in range(1, rows + 1):
        diff, cat = plan[i - 1] if i <= len(plan) else ("APPLICATION", "BAI_MOI")
        ws.append([f"q{i}", "SINGLE_CHOICE", 1, cat, diff, "a", "b", "c", "d", str((i + shift) % 4 + 1),
                   "ea", "eb", "ec", "ed"])
    wb.save(path)


def make_lesson(tmp_path, md=None, **kw) -> Path:
    d = tmp_path / "Lesson 01 - X" / "lesson_quiz"
    d.mkdir(parents=True)
    (d / "quiz.md").write_text(md if md is not None else lesson_md(), encoding="utf-8")
    lesson_xlsx(d / "lesson_quiz_s01_l01.xlsx", **kw)
    return d


def make_session(tmp_path, md=None, **kw) -> Path:
    d = tmp_path / "exit_quiz"
    d.mkdir(parents=True)
    (d / "exit_quiz.md").write_text(md if md is not None else session_md(), encoding="utf-8")
    session_xlsx(d / "exit_quiz.xlsx", **kw)
    return d


def errs(r):
    return [f.message for f in r.findings if f.severity == "error"]


def test_registered():
    assert GATES["quiz_lesson"] is check_quiz_lesson
    assert GATES["quiz_session"] is check_quiz_session


def test_parse_quiz_md():
    qs = parse_quiz_md(lesson_md())
    assert [q.number for q in qs] == [1, 2, 3, 4, 5]
    assert qs[0].tag == "SYNTAX" and qs[0].answer == "A" and qs[1].answer == "B"
    assert list(qs[0].options) == ["A", "B", "C", "D"]
    assert qs[0].has_explanation and qs[0].has_feedback
    assert not parse_quiz_md(lesson_md(drop_feedback_at=3))[2].has_feedback


def test_lesson_ok(tmp_path):
    r = check_quiz_lesson(make_lesson(tmp_path), OPTS)
    assert r.status == "pass", errs(r)
    assert r.kind == "quiz_lesson"


def test_lesson_path_may_be_file(tmp_path):
    d = make_lesson(tmp_path)
    assert check_quiz_lesson(d / "quiz.md", OPTS).status == "pass"
    assert check_quiz_lesson(d / "lesson_quiz_s01_l01.xlsx", OPTS).status == "pass"


def test_lesson_missing_feedback(tmp_path):
    r = check_quiz_lesson(make_lesson(tmp_path, md=lesson_md(drop_feedback_at=3)), OPTS)
    assert r.status == "fail" and any("Câu 3" in m for m in errs(r))


def test_lesson_bad_tag(tmp_path):
    tags = ["SYNTAXX"] + TAGS[1:]
    r = check_quiz_lesson(make_lesson(tmp_path, md=lesson_md(tags=tags)), OPTS)
    assert any("SYNTAXX" in m for m in errs(r))


def test_lesson_wrong_question_count(tmp_path):
    r = check_quiz_lesson(make_lesson(tmp_path, md=lesson_md(n=4)), OPTS)
    assert any("5" in m and "4" in m for m in errs(r))


def test_lesson_xlsx_row_count(tmp_path):
    r = check_quiz_lesson(make_lesson(tmp_path, rows=4), OPTS)
    assert any("hàng dữ liệu" in m for m in errs(r))


def test_lesson_xlsx_answer_mismatch(tmp_path):
    r = check_quiz_lesson(make_lesson(tmp_path, answers=(1, 3, 3, 4, 1)), OPTS)
    msgs = errs(r)
    assert any("Câu 2" in m for m in msgs) and not any("Câu 3" in m for m in msgs)


def test_lesson_xlsx_header_exact(tmp_path):
    h = list(LESSON_HEADERS)
    h[5] = "answer_3 "
    r = check_quiz_lesson(make_lesson(tmp_path, headers=h), OPTS)
    assert any("tiêu đề" in m for m in errs(r))


def test_missing_xlsx_or_md(tmp_path):
    d = make_lesson(tmp_path)
    next(d.glob("*.xlsx")).unlink()
    assert any("xlsx" in m for m in errs(check_quiz_lesson(d, OPTS)))
    (d / "quiz.md").unlink()
    assert any("md" in m for m in errs(check_quiz_lesson(d, OPTS)))


def test_ambiguous_and_lock_files(tmp_path):
    d = make_lesson(tmp_path)
    (d / "~$lesson_quiz_s01_l01.xlsx").write_bytes(b"lock")
    assert check_quiz_lesson(d, OPTS).status == "pass"
    (d / "other.md").write_text("x", encoding="utf-8")
    assert any("nhiều" in m for m in errs(check_quiz_lesson(d, OPTS)))


def test_session_ok(tmp_path):
    r = check_quiz_session(make_session(tmp_path), OPTS)
    assert r.status == "pass", errs(r)
    assert r.kind == "quiz_session"


def test_session_44_questions(tmp_path):
    r = check_quiz_session(make_session(tmp_path, md=session_md(44)), OPTS)
    assert any("45" in m for m in errs(r))


def test_session_xlsx_rows_and_mismatch(tmp_path):
    assert any("hàng dữ liệu" in m for m in errs(check_quiz_session(make_session(tmp_path, rows=44), OPTS)))
    r = check_quiz_session(make_session(tmp_path / "b", shift=1), OPTS)
    assert any("Câu 1" in m for m in errs(r))


def test_session_header_exact(tmp_path):
    h = list(SESSION_HEADERS)
    h[10] = "explanation"
    r = check_quiz_session(make_session(tmp_path, headers=h), OPTS)
    assert any("tiêu đề" in m for m in errs(r))


def test_session_does_not_require_explanation_block(tmp_path):
    assert "Giải thích" not in session_md()
    assert check_quiz_session(make_session(tmp_path), OPTS).status == "pass"


def _two_sets(tmp_path, extra=None) -> Path:
    d = tmp_path / "bo_hai_tap"
    d.mkdir(parents=True)
    for tok in ("dau_gio", "cuoi_gio"):
        (d / f"quizz_{tok}.md").write_text(session_md(), encoding="utf-8")
        session_xlsx(d / f"Session01._Quizz_{tok.title()}_X.xlsx", kind=tok)
    for name, content in (extra or {}).items():
        (d / name).write_text(content, encoding="utf-8")
    return d


def test_session_two_sets_pass_and_json_ignored(tmp_path):
    d = _two_sets(tmp_path, {"quizz_dau_gio.json": "{}", "quizz_cuoi_gio.json": "{}"})
    r = check_quiz_session(d, OPTS)
    assert r.status == "pass", errs(r)
    assert set(r.detail["questions"]) == {"dau_gio", "cuoi_gio"}


def test_session_unpaired_md(tmp_path):
    d = _two_sets(tmp_path)
    next(d.glob("*Dau_Gio*.xlsx")).unlink()
    msgs = errs(check_quiz_session(d, OPTS))
    assert any("thiếu tệp xlsx" in m and "dau_gio" in m for m in msgs)


def test_session_two_md_same_token(tmp_path):
    d = _two_sets(tmp_path, {"quizz_cuoi_gio_v2.md": session_md()})
    assert any("nhiều tệp md" in m and "cuoi_gio" in m for m in errs(check_quiz_session(d, OPTS)))


def test_session_error_names_set(tmp_path):
    d = _two_sets(tmp_path)
    (d / "quizz_dau_gio.md").write_text(session_md(44), encoding="utf-8")
    assert any(m.startswith("[bộ dau_gio]") and "45" in m for m in errs(check_quiz_session(d, OPTS)))


def test_md_numbering_not_sequential(tmp_path):
    md = lesson_md().replace("### Câu 3 ", "### Câu 7 ")
    assert any("liên tục" in m for m in errs(check_quiz_lesson(make_lesson(tmp_path, md=md), OPTS)))


def test_lesson_missing_explanation(tmp_path):
    md = lesson_md().replace("**Giải thích:** vì lý do.", "", 1)
    assert any("Câu 1" in m and "Giải thích" in m for m in errs(check_quiz_lesson(make_lesson(tmp_path, md=md), OPTS)))


def test_fewer_than_four_options(tmp_path):
    md = lesson_md().replace("D. bốn", "", 1)
    assert any("Câu 1" in m and "4 phương án" in m for m in errs(check_quiz_lesson(make_lesson(tmp_path, md=md), OPTS)))


def test_missing_answer(tmp_path):
    md = lesson_md().replace("**Đáp án đúng:** A", "", 1)
    assert any("Câu 1" in m and "Đáp án" in m for m in errs(check_quiz_lesson(make_lesson(tmp_path, md=md), OPTS)))


def test_int_iscorrect_accepted_and_non_numeric_rejected(tmp_path):
    d = make_lesson(tmp_path)
    x = next(d.glob("*.xlsx"))
    wb = openpyxl.load_workbook(x)
    ws = wb.active
    ws.cell(2, 16).value = 1  # int, đúng
    ws.cell(3, 16).value = "B?"  # không phải số
    wb.save(x)
    msgs = errs(check_quiz_lesson(d, OPTS))
    assert len(msgs) == 1 and "Câu 2" in msgs[0] and "không hợp lệ" in msgs[0]


def test_blank_row_in_middle_flagged(tmp_path):
    d = make_lesson(tmp_path)
    x = next(d.glob("*.xlsx"))
    wb = openpyxl.load_workbook(x)
    wb.active.insert_rows(4)
    wb.save(x)
    assert any("hàng trống" in m for m in errs(check_quiz_lesson(d, OPTS)))


def test_session_heading_without_tag_accepted(tmp_path):
    md = re.sub(r"^(### Câu \d+) \(Lesson \d+\)$", r"\1", session_md(), flags=re.M)
    assert "(Lesson" not in md
    r = check_quiz_session(make_session(tmp_path, md=md), OPTS)
    assert r.status == "pass", errs(r)


def test_lesson_heading_without_tag_still_fails(tmp_path):
    md = re.sub(r"^(### Câu \d+) \(\w+\)$", r"\1", lesson_md(), flags=re.M)
    r = check_quiz_lesson(make_lesson(tmp_path, md=md), OPTS)
    assert any("nhãn" in m for m in errs(r))


def test_no_question_heading_clear_error(tmp_path):
    md = session_md().replace("### Câu", "#### Cau")
    r = check_quiz_session(make_session(tmp_path, md=md), OPTS)
    assert any("không nhận ra tiêu đề câu hỏi dạng '### Câu N'" in m for m in errs(r)), errs(r)


NON_CODE_TAGS = ["CONCEPT", "PROCESS_FLOW", "SPEC_OR_DIAGRAM_TRACE", "COMPARISON", "ANTI_PATTERN_DETECTION"]


def test_lesson_nhan_mon_khong_ma_dat(tmp_path):
    r = check_quiz_lesson(make_lesson(tmp_path, md=lesson_md(tags=NON_CODE_TAGS)), OPTS)
    assert r.status == "pass", errs(r)


def test_lesson_nhan_tron_hai_bo_hoac_sai_thu_tu_la_loi(tmp_path):
    mixed = ["CONCEPT", "EXECUTION_FLOW", "CODE_TRACE", "COMPARISON", "TRAP_PREDICTION"]
    assert any("thứ tự" in m for m in errs(check_quiz_lesson(make_lesson(tmp_path / "a", md=lesson_md(tags=mixed)), OPTS)))
    swapped = [NON_CODE_TAGS[1], NON_CODE_TAGS[0], *NON_CODE_TAGS[2:]]
    assert any("thứ tự" in m for m in errs(check_quiz_lesson(make_lesson(tmp_path / "b", md=lesson_md(tags=swapped)), OPTS)))


def test_lesson_de_mo_dau_bang_cau_n_la_loi(tmp_path):
    md = lesson_md().replace("Nội dung câu 2?", "Câu 2: Nội dung câu 2?")
    assert any("Câu 2" in m and "mở đầu" in m for m in errs(check_quiz_lesson(make_lesson(tmp_path, md=md), OPTS)))


def test_lesson_xlsx_bat_cot_sai_mau(tmp_path):
    d = make_lesson(tmp_path)
    x = next(d.glob("*.xlsx"))
    wb = openpyxl.load_workbook(x)
    ws = wb["Template Import Quiz"]
    ws["B2"] = "MULTIPLE_CHOICE"
    ws["C3"] = 2
    ws["E4"] = None
    ws["H4"] = "thừa"
    ws["J5"] = "x"
    wb.save(x)
    m = errs(check_quiz_lesson(d, OPTS))
    assert any("Câu 1" in s and "SINGLE_CHOICE" in s for s in m), m
    assert any("Câu 2" in s and "points" in s for s in m), m
    assert any("Câu 3" in s and "answer_5" in s for s in m), m
    assert any("Câu 4" in s and "answer_5" in s for s in m), m


def test_lesson_xlsx_bat_de_dai_va_dap_an_dai_nhat(tmp_path):
    d = make_lesson(tmp_path)
    x = next(d.glob("*.xlsx"))
    wb = openpyxl.load_workbook(x)
    ws = wb["Template Import Quiz"]
    ws["A2"] = "x" * 230
    for r in (3, 4, 5):  # 3/5 câu: đáp án đúng là phương án dài nhất duy nhất
        correct = int(ws.cell(row=r, column=16).value)
        ws.cell(row=r, column=3 + correct, value="đáp án đúng dài hơn hẳn")
    wb.save(x)
    m = errs(check_quiz_lesson(d, OPTS))
    assert any("Câu 1" in s and "đề dài 230" in s for s in m), m
    assert any("phương án dài nhất ở 3/5" in s for s in m), m


def _lesson_points(tmp_path, values):
    d = make_lesson(tmp_path)
    x = next(d.glob("*.xlsx"))
    wb = openpyxl.load_workbook(x)
    ws = wb["Template Import Quiz"]
    for i, v in enumerate(values, 2):
        ws.cell(row=i, column=3, value=v)
    wb.save(x)
    return d


def test_lesson_diem_20_moi_cau_dat(tmp_path):
    r = check_quiz_lesson(_lesson_points(tmp_path, [20] * 5), OPTS)
    assert r.status == "pass", errs(r)


def test_lesson_diem_tron_1_va_20_la_loi(tmp_path):
    m = errs(check_quiz_lesson(_lesson_points(tmp_path, [1, 20, 20, 20, 20]), OPTS))
    assert any("cùng một giá trị" in s for s in m), m


def _make_multi_session(tmp_path, row_type="MULTIPLE_CHOICE"):
    d = make_session(tmp_path)
    md = d / "exit_quiz.md"
    md.write_text(md.read_text(encoding="utf-8").replace("**Đáp án đúng:** B", "**Đáp án đúng:** D, B", 1), encoding="utf-8")
    x = d / "exit_quiz.xlsx"
    wb = openpyxl.load_workbook(x)
    ws = wb["Template Import Quiz"]
    ws.cell(row=2, column=2, value=row_type)
    ws.cell(row=2, column=10, value="2,4")
    wb.save(x)
    return d


def test_session_nhieu_dap_an_dat(tmp_path):
    r = check_quiz_session(_make_multi_session(tmp_path), OPTS)
    assert r.status == "pass", errs(r)


def test_session_nhieu_dap_an_sai_type(tmp_path):
    r = check_quiz_session(_make_multi_session(tmp_path, row_type="SINGLE_CHOICE"), OPTS)
    assert any("MULTIPLE_CHOICE" in m for m in errs(r))


def test_letter_nhieu_dap_an():
    from core.harness.gates.quiz import _letter
    assert _letter("1,3") == "A,C" and _letter("2") == "B" and _letter(3) == "C"
    assert _letter("5") == "" and _letter("1,x") == "" and _letter(None) == ""


@pytest.mark.parametrize("name,kind", [("entrance_quiz", "dau_gio"), ("exit_quiz", "cuoi_gio")])
def test_set_kind_from_ks26_file_name(tmp_path, name, kind):
    d = tmp_path / name
    d.mkdir()
    (d / f"{name}.md").write_text(session_md(), encoding="utf-8")
    other = "cuoi_gio" if kind == "dau_gio" else "dau_gio"
    session_xlsx(d / f"{name}.xlsx", kind=other)
    assert any("Ma trận" in m for m in errs(check_quiz_session(d, OPTS)))
    session_xlsx(d / f"{name}.xlsx", kind=kind)
    assert check_quiz_session(d, OPTS).status == "pass"
