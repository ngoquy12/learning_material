"""Các lỗi mà lượt soát độc lập tìm ra ở quy trình từ PM."""
from __future__ import annotations

import openpyxl
import pytest
import yaml

from core.harness import state as st
from core.harness.cli import main
from core.harness.course_spec import load_spec
from core.harness.planner import PlanError, build_tasks
from core.harness.pm_spec import PmError, init_from_pm
from tests.harness._pm_samples import HEADERS, fill_titles, row, theory, write_pm, write_ptit_pm
from tests.harness.test_pm_next import _state_root, approve, course, put, ready  # noqa: F401 - fixture dùng chung

READING = "s02/l01/reading"


def init(tmp_path, rows, **kw):
    return init_from_pm(write_pm(tmp_path / "pm.xlsx", rows), tmp_path / "mon", **kw)


def load(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def save(path, data):
    path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")


# ---------------------------------------------------------------- mã việc
def test_session_zero_does_not_hide_session_one(tmp_path):
    path = init(tmp_path, [*theory(0, "Mở đầu", 1), *theory(1, "Biến", 1)]).path
    fill_titles(path)
    ids = [t.id for t in build_tasks(load_spec(path), path.parent)]
    assert len(ids) == len(set(ids)) and {"s00/l01/reading", "s01/l01/reading"} <= set(ids)


def test_folder_only_session_keeps_its_own_number(tmp_path):
    path = init(tmp_path, [*theory(1, "A", 1), *theory(4, "D", 1)]).path
    data = fill_titles(path)
    data["sessions"].insert(1, {"folder": "Session 09 - E", "lessons": [{"folder": "Lesson 03 - X"}]})
    save(path, data)
    assert "s09/l03/reading" in {t.id for t in build_tasks(load_spec(path), path.parent)}


def test_duplicate_task_ids_are_refused(tmp_path):
    path = init(tmp_path, [*theory(1, "A", 1), *theory(2, "B", 1)]).path
    data = fill_titles(path)
    data["sessions"][1]["id"] = "Session 01"
    save(path, data)
    with pytest.raises(PlanError, match="s01"):
        build_tasks(load_spec(path), path.parent)


# ---------------------------------------------------------------- đọc PM
def test_unknown_column_is_never_read_as_scope(tmp_path):
    wb = openpyxl.Workbook()
    wb.active.append([*HEADERS[:2], *HEADERS[3:7], "Tech stack", "Ghi chú"])
    wb.active.append(["Session 01", "Lý thuyết", "Biến", "Lesson 01: Khai báo", "ct", "kq", "Python", "Mang tai nghe"])
    wb.save(tmp_path / "pm.xlsx")
    result = init_from_pm(tmp_path / "pm.xlsx", tmp_path / "mon")
    assert "Mang tai nghe" not in result.path.read_text(encoding="utf-8")
    assert load(result.path)["tech_stack"] == "Python"
    assert any("phạm vi" in q for q in result.questions)


def test_lowercase_ids_and_dash_titles_are_read(tmp_path):
    path = init(tmp_path, [
        row("Session 01", "Lý thuyết", "Lặp", "Lesson 01 - Vòng lặp for: cú pháp và range()"),
        row("session 02", "Lý thuyết", "Hàm", "lesson 05: Khai báo hàm")]).path
    first, second = load(path)["sessions"]
    assert first["lessons"][0]["title"] == "Vòng lặp for: cú pháp và range()"
    assert (second["id"], second["title"], second["lessons"][0]["id"]) == ("Session 02", "Hàm", "Lesson 05")


@pytest.mark.parametrize("cell", ["Session 3 & 4", "Session 1, 2", "Session 01+02", "Session 01/02", "Session 1.5", "Buổi 5", "7"])
def test_unreadable_session_cells_are_refused(tmp_path, cell):
    with pytest.raises(PmError, match="Session"):
        init(tmp_path, [*theory(9, "A", 1), row(cell, "Lý thuyết", "Lạ", "Lesson 01: X")])
    assert not (tmp_path / "mon" / "course_spec.yaml").exists()


@pytest.mark.parametrize("cell", ["Bài 3: List", "Lesson 1.2: List"])
def test_unreadable_lesson_cells_are_refused(tmp_path, cell):
    with pytest.raises(PmError, match="(?i)lesson"):
        init(tmp_path, [*theory(1, "A", 1), row("", "", "", cell)])


@pytest.mark.parametrize("cell, ids", [("Session 27, 28, 29", [27, 28, 29]), ("Session 3-5", [3, 4, 5]), ("Session 03 & 04", [3, 4])])
def test_joined_sessions_without_lessons_become_one_session_each(tmp_path, cell, ids):
    result = init(tmp_path, [*theory(1, "A", 1), row(cell, "Project", "Dự án nhóm")])
    assert [s["id"] for s in result.sessions[1:]] == [f"Session {n:02d}" for n in ids]
    assert any(cell in w for w in result.warnings)


def test_two_sessions_with_the_same_title_are_not_a_move(tmp_path):
    rows = [*theory(1, "Tối ưu", 1), *theory(2, "Tối ưu", 1)]
    init(tmp_path, rows)
    assert init(tmp_path, rows).changes == []


def test_session_name_repeated_in_the_lesson_column_is_fine(tmp_path):
    assert init(tmp_path, [*theory(1, "A", 1), row("Session 02", "Thực hành", "Luyện 5 bài", "Luyện 5 bài")]).warnings == []


def test_other_skipped_rows_are_reported(tmp_path):
    result = init(tmp_path, [*theory(1, "A", 1), row("Tổng cộng", "", "")])
    assert any("Tổng cộng" in w for w in result.warnings)


def test_session_row_scope_reaches_every_lesson(tmp_path, capsys):
    rows = [row("Session 02", "Lý thuyết", "Biến", details="Cả buổi dùng một kho hàng", forbidden="class, function", allowed="biến"),
            row("", "", "", "Lesson 01: Khai báo", "ct", "kq")]
    path = init(tmp_path, rows).path
    fill_titles(path)
    assert not any("phạm vi" in q for q in init(tmp_path, rows).questions)
    block = ready(path, capsys)[0]
    assert "class, function" in block["forbidden"]
    assert main(["next", str(path)]) == 0
    out = capsys.readouterr().out
    assert "class, function" in out and "một kho hàng" in out
    approve(path, READING)
    data = load(path)
    data["sessions"][0]["forbidden"] = ["class"]
    save(path, data)
    assert st.compute_status(path, verify=st.verify_path).tasks[READING].status == "needs_review"


def test_ptit_notes_are_kept(tmp_path):
    pm = write_ptit_pm(tmp_path / "pm.xlsx")
    wb = openpyxl.load_workbook(pm)
    wb["Chương trình đào tạo chi tiết"].cell(row=4, column=8).value = "Bao gồm cả null"
    wb.save(pm)
    lessons = load(init_from_pm(pm, tmp_path / "mon").path)["sessions"][0]["lessons"]
    assert "Bao gồm cả null" in lessons[0]["details"] and "details" not in lessons[1]


# ---------------------------------------------------------------- cập nhật
def test_linking_a_folder_draft_adds_the_missing_resources(tmp_path):
    mon = tmp_path / "mon"
    reading = mon / "Session 02 - Var" / "Lesson 01 - Intro" / "reading"
    reading.mkdir(parents=True)
    (reading / "reading.html").write_text("<p>x</p>", encoding="utf-8")
    (mon / "Session 08 - Extra" / "Lesson 01 - E").mkdir(parents=True)
    assert main(["init", str(mon)]) == 0
    result = init(tmp_path, theory(2, "Biến", 1), update=True)
    ids = {t.id for t in build_tasks(load_spec(result.path), mon)}
    assert {READING, "s02/l01/quiz_lesson", "s02/l01/reading_questions", "s02/exit_quiz"} <= ids
    assert any("tài nguyên" in c for c in result.changes)


def test_update_keeps_answers_and_hand_edits(tmp_path):
    rows = [*theory(1, "A", 1, tech="Python 3.12"), *theory(2, "B", 1, tech="Java 21")]
    path = init(tmp_path, rows).path
    data = fill_titles(path)
    data["tech_stack"], data["sessions"][0]["kind"] = "Java 21", "practice"
    data["sessions"][1]["lessons"][0]["forbidden"] = ["Tự thêm"]
    save(path, data)
    same = init(tmp_path, rows, update=True)
    assert same.changes == [] and not any("công nghệ khác nhau" in q for q in same.questions)
    rows[1][5] = "Chi tiết mới"
    init(tmp_path, rows, update=True)
    after = load(path)
    lesson = after["sessions"][1]["lessons"][0]
    assert (after["tech_stack"], after["sessions"][0]["kind"]) == ("Java 21", "practice")
    assert (lesson["details"], lesson["forbidden"]) == ("Chi tiết mới", ["Tự thêm"])


def test_cleared_pm_cell_is_reported_and_applied(tmp_path):
    path = init(tmp_path, theory(1, "A", 1)).path
    result = init(tmp_path, theory(1, "A", 1, forbidden=""), update=True)
    assert any("phạm vi cấm" in c for c in result.changes)
    assert "forbidden" not in load(path)["sessions"][0]["lessons"][0]


def test_chosen_sheet_is_remembered(tmp_path):
    pm = write_pm(tmp_path / "pm.xlsx", theory(1, "Python A", 1))
    wb = openpyxl.load_workbook(pm)
    ws = wb.create_sheet("JAVA")
    for r in [HEADERS, *theory(1, "Java A", 1, tech="Java 21")]:
        ws.append(r)
    wb.save(pm)
    assert any("--sheet" in w for w in init_from_pm(pm, tmp_path / "khac").warnings)
    path = init_from_pm(pm, tmp_path / "mon", sheet="JAVA").path
    again = init_from_pm(pm, tmp_path / "mon", update=True)
    assert (again.sheet, again.changes, load(path)["tech_stack"]) == ("JAVA", [], "Java 21")


def test_inserted_lesson_warns_about_names_and_moves(tmp_path):
    rows = [row("Session 01", "Lý thuyết", "A", "Lesson 01: Biến"), row("", "", "", "Lesson 02: Vòng lặp")]
    fill_titles(init(tmp_path, rows).path)
    rows[1:] = [row("", "", "", "Lesson 02: Rẽ nhánh"), row("", "", "", "Lesson 03: Vòng lặp")]
    text = "\n".join(init(tmp_path, rows).changes)
    assert "title_en" in text and "từ Lesson 02 sang Lesson 03" in text


# ---------------------------------------------------------------- soát
def test_changed_technology_or_learned_lessons_expire_reviews(tmp_path):
    path = init(tmp_path, theory(2, "A", forbidden="", allowed="")).path
    fill_titles(path)
    approve(path, READING, "s02/l02/reading")

    def statuses():
        tasks = st.compute_status(path, verify=st.verify_path).tasks
        return tasks[READING].status, tasks["s02/l02/reading"].status

    data = load(path)
    data["sessions"][0]["lessons"][0]["title"] = "Tên khác"
    save(path, data)
    assert statuses() == ("needs_review", "needs_review")
    approve(path, READING, "s02/l02/reading")
    data["tech_stack"] = "Java 21"
    save(path, data)
    assert statuses() == ("needs_review", "needs_review")


def test_reopen_returns_a_task_to_the_loop(course, capsys):
    put(course, READING)
    base = ["review", str(course), READING, "--by", "người dùng", "--note", "viết lại phần 2", "--result"]
    assert main([*base, "needs-person"]) == 0
    assert main([*base, "reopen"]) == 0
    block = next(b for b in ready(course, capsys) if b["id"] == READING)
    assert block["action"] == "fix" and "viết lại phần 2" in block["first_error"]
    put(course, READING, "Bản mới")
    assert st.compute_status(course, verify=st.verify_path).tasks[READING].status == "needs_review"


def test_combined_session_is_never_reported_complete(tmp_path):
    path = init(tmp_path, [row("Session 01", "Lý thuyết + Thực hành", "A", "Lesson 01: X", "ct", "kq", "c", "h")]).path
    fill_titles(path)
    approve(path, "s01/l01/reading", "s01/l01/reading_questions", "s01/l01/quiz_lesson")
    snap = st.compute_status(path, verify=st.verify_path)
    assert any("thực hành" in u for u in snap.unsupported) and st.status_exit_code(snap) == 4
