"""`init --pm`: dựng và cập nhật course_spec.yaml từ PM."""
from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from core.harness import pm_spec
from core.harness.cli import main
from core.harness.course_spec import load_spec, missing_titles
from core.harness.pm_spec import PmError, init_from_pm
from tests.harness._pm_samples import STANDARD, fill_titles, row, theory, write_pm, write_ptit_pm

TEMPLATE = Path(__file__).resolve().parents[2] / "docs/ks26/mau/PM_Template_Standard.xlsx"


def _data(course):
    return yaml.safe_load((course / "course_spec.yaml").read_text(encoding="utf-8"))


def test_template_gives_every_session_with_its_kind_and_scope(tmp_path):
    result = init_from_pm(TEMPLATE, tmp_path / "mon")
    spec = load_spec(result.path)
    assert [(s.id, s.kind) for s in spec.sessions] == [
        ("Session 01", "orientation"), ("Session 02", "theory"), ("Session 03", "practice"), ("Session 04", "theory"),
        ("Session 05", "practice"), ("Session 06", "theory"), ("Session 07", "practice"), ("Session 08", "mini_project"),
        ("Session 30", "project")]
    lesson = spec.sessions[1].lessons[0]
    assert lesson.title == "Khai báo Biến & Các kiểu dữ liệu cơ bản"
    assert "snake_case" in lesson.details and "snake_case" in lesson.expected_output
    assert lesson.forbidden == ["CẤM: if-else, Loop, List, Dict, Function, Class."]
    assert spec.sessions[1].title.startswith("Biến")  # bỏ tiền tố "Session 02 - "
    assert spec.tech_stack == "Python 3.12 (PEP 8)"
    assert spec.lesson_resources(spec.sessions[0].lessons[0]) == ["reading"]
    assert spec.sessions[1].resources == ["quiz_session"] and spec.sessions[2].resources == []
    assert [p.name for p in (tmp_path / "mon").iterdir()] == [".pm_snapshot.json", "course_spec.yaml"]


def test_ptit_layout_asks_once_for_absent_columns(tmp_path):
    result = init_from_pm(write_ptit_pm(tmp_path / "khung.xlsx"), tmp_path / "mon")
    spec = load_spec(result.path)
    assert result.sheet == "Chương trình đào tạo chi tiết"
    assert [(s.id, s.kind, [l.id for l in s.lessons]) for s in spec.sessions] == [
        ("Session 01", "theory", ["Lesson 01", "Lesson 02"]), ("Session 02", "practice", []),
        ("Session 03", "theory", ["Lesson 01"])]
    for word in ("phạm vi", "chuẩn đầu ra", "nội dung chi tiết", "công nghệ"):
        assert sum(word in q for q in result.questions) == 1, word


@pytest.mark.parametrize("rows, words", [
    ([], "buổi nào"),
    ([*theory(2, "Biến"), row("Session 2", "Lý thuyết", "Rẽ nhánh")], "Session 02"),
    ([*theory(2, "Biến"), row("Session 02", "Lý thuyết", "Tên khác")], "Session 02"),
    ([row("Session 02", "Lý thuyết", "Biến", "Lesson 01: A"), row("", "", "", "Lesson 1: B")], "Lesson 01"),
    ([row("Session 1-2", "Lý thuyết", "Gộp", "Lesson 01: A")], "Session 1-2"),
])
def test_unusable_pm_writes_nothing(tmp_path, rows, words, capsys):
    pm = write_pm(tmp_path / "pm.xlsx", rows)
    assert main(["init", "--pm", str(pm), "--course-dir", str(tmp_path / "mon")]) == 1
    assert words in capsys.readouterr().err
    assert not (tmp_path / "mon").exists()


def test_broken_file_missing_sheet_and_legacy_folders_are_reported(tmp_path):
    bad = tmp_path / "bad.xlsx"
    bad.write_text("x", encoding="utf-8")
    with pytest.raises(PmError, match="Không đọc được PM"):
        init_from_pm(bad, tmp_path / "mon")
    with pytest.raises(PmError, match="Không đọc được PM"):
        init_from_pm(tmp_path / "none.xlsx", tmp_path / "mon")
    pm = write_pm(tmp_path / "pm.xlsx")
    with pytest.raises(PmError, match="PM không có sheet 'Khác'"):
        init_from_pm(pm, tmp_path / "mon", sheet="Khác")
    (tmp_path / "mon" / "Session 02 - A" / "Lesson 01 - B" / "Bài đọc").mkdir(parents=True)
    with pytest.raises(PmError, match="migrate_course_to_ks26"):
        init_from_pm(pm, tmp_path / "mon")


def test_questions_name_the_session_and_lesson(tmp_path):
    rows = [*theory(1, "Biến"), row("Session 02", "", "Rẽ nhánh", "Lesson 01: A", "x", "y", "z"),
            row("Session 03", "Lý thuyết", "Mini project tổng hợp", "Lesson 01: A", "x", "y", "z"),
            row("Session 04", "Lý thuyết", "Không có lesson"),
            row("Session 05", "Lý thuyết", "Thiếu", "Lesson 01: A", "", "y")]
    questions = "\n".join(init_from_pm(write_pm(tmp_path / "pm.xlsx", rows), tmp_path / "mon").questions)
    assert "Session 02" in questions and "không ghi loại buổi" in questions
    assert "Mini project tổng hợp" in questions
    assert "Session 04" in questions and "chưa có lesson" in questions
    assert "Session 05 / Lesson 01" in questions
    assert "Session 01" not in questions


def test_second_run_only_reports_differences(tmp_path, capsys):
    pm, course = write_pm(tmp_path / "pm.xlsx"), tmp_path / "mon"
    init_from_pm(pm, course)
    fill_titles(course / "course_spec.yaml")
    before = (course / "course_spec.yaml").read_bytes()
    args = ["init", "--pm", str(pm), "--course-dir", str(course)]
    assert main(args) == 0
    write_pm(pm, [STANDARD[0], *theory(2, "Biến và kiểu"), *STANDARD[3:]])
    capsys.readouterr()
    assert main(args) == 1
    out = capsys.readouterr().out
    assert "Biến và kiểu" in out and "--update" in out
    assert (course / "course_spec.yaml").read_bytes() == before


def test_update_keeps_what_people_added(tmp_path):
    pm, course = write_pm(tmp_path / "pm.xlsx", [*theory(2, "Biến"), row("Session 04", "", "Ôn"), *theory(6, "Lặp")]), tmp_path / "mon"
    init_from_pm(pm, course)
    path = course / "course_spec.yaml"
    data = fill_titles(path)
    data["notes"] = "ghi_chu.md"
    data["sessions"][0]["resources"].append("slide_html")
    data["sessions"][1].update(kind="practice", resources=["lab"], depends_on_sessions=[0])
    data["sessions"][0]["lessons"][0]["details"] = "Người sửa"
    path.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    # Chèn Session 01, bỏ Session 06, PM để trống chi tiết của Session 02.
    write_pm(pm, [*theory(1, "Mở đầu"), *theory(2, "Biến", details=""), row("Session 04", "", "Ôn")])
    result = init_from_pm(pm, course, update=True)
    new = _data(course)
    assert [s["id"] for s in new["sessions"]] == ["Session 01", "Session 02", "Session 04", "Session 06"]
    s02, s04 = new["sessions"][1], new["sessions"][2]
    assert new["notes"] == "ghi_chu.md" and s02["title_en"] == "Topic 02"
    assert s02["resources"] == ["quiz_session", "slide_html"] and s02["lessons"][0]["details"] == "Người sửa"
    assert s04["kind"] == "practice" and s04["resources"] == ["lab"] and s04["depends_on_sessions"] == [1]
    assert any("Session 06" in r for r in result.removed)
    assert not any("Session 04" in q and "loại buổi" in q for q in result.questions)
    assert (course / "course_spec.yaml.bak").is_file()


def test_update_attaches_pm_to_a_spec_drafted_from_folders(tmp_path):
    course = tmp_path / "mon"
    (course / "Session 02 - Bien" / "Lesson 01 - A" / "reading").mkdir(parents=True)
    assert main(["init", str(course)]) == 0
    init_from_pm(write_pm(tmp_path / "pm.xlsx"), course, update=True)
    spec = load_spec(course / "course_spec.yaml")
    s02 = next(s for s in spec.sessions if s.id == "Session 02")
    assert s02.folder == "Session 02 - Bien" and [l.folder for l in s02.lessons][0] == "Lesson 01 - A"
    assert "Session 02" not in missing_titles(spec, course)


def test_folders_come_from_disk_then_from_the_english_title(tmp_path):
    course = tmp_path / "mon"
    (course / "Session 02 - Old Name").mkdir(parents=True)
    path = init_from_pm(write_pm(tmp_path / "pm.xlsx"), course).path
    assert "Session 02" not in missing_titles(load_spec(path), course)
    assert "Session 04 / Lesson 02" in missing_titles(load_spec(path), course)
    fill_titles(path)
    spec = load_spec(path)
    assert [s.folder for s in spec.sessions][:3] == ["Session 01 - Topic 01", "Session 02 - Old Name", "Session 03 - Topic 03"]
    assert spec.sessions[1].lessons[0].folder == "Lesson 01 - Part 01"
    assert missing_titles(spec, course) == []


def test_vietnamese_title_en_is_refused(tmp_path, capsys):
    path = init_from_pm(write_pm(tmp_path / "pm.xlsx"), tmp_path / "mon").path
    data = fill_titles(path)
    data["sessions"][1]["title_en"] = "Biến"
    path.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    assert main(["plan", str(path)]) == 1
    assert "title_en" in capsys.readouterr().err


def test_default_course_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(pm_spec, "PMS_DIR", tmp_path / "pms")
    outside = write_pm(tmp_path / "PM_IT108.xlsx")
    assert init_from_pm(outside).path == tmp_path / "pms" / "PM_IT108" / "course_spec.yaml"
    inside = write_pm(tmp_path / "pms" / "mon_a" / "PM.xlsx")
    assert init_from_pm(inside).path == tmp_path / "pms" / "mon_a" / "course_spec.yaml"


def test_init_needs_exactly_one_source(tmp_path, capsys):
    assert main(["init"]) == 1
    assert "--pm" in capsys.readouterr().err
    pm = write_pm(tmp_path / "pm.xlsx")
    assert main(["init", "--pm", str(pm), "--course-dir", str(tmp_path / "m"), "--force"]) == 1
    assert "--update" in capsys.readouterr().err


def test_combined_and_exam_kinds(tmp_path):
    rows = [row("Session 01", "Lý thuyết + Thực hành", "Biến", "Lesson 01: A", "d", "o", "f"),
            row("Session 02", "Thi cuối kỳ", "Thi"), row("Session 03", "Hackathon", "Hackathon"),
            row("Session 04", "Kiểm tra", "Đánh giá")]
    spec = load_spec(init_from_pm(write_pm(tmp_path / "pm.xlsx", rows), tmp_path / "mon").path)
    assert [s.kind for s in spec.sessions] == ["combined", "exam", "hackathon", "test"]
    assert spec.sessions[0].resources == []
