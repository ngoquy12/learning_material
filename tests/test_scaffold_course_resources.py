"""Scaffold môn học phải ra đúng bố cục hiện tại: 15 bài + bài 16, một lab_guide.md cấp buổi."""

import re

import openpyxl
import pytest

from core.course_migration import LegacyLayoutError
from scripts.scaffold_course_resources import scaffold_course_resources


def _pm_excel(path):
    wb = openpyxl.Workbook()
    ws = wb.active
    for r in range(1, 6):
        ws.cell(r, 1, "tiêu đề")
    row = ["Session 01", "Lý thuyết", None, "Nhập môn", "Lesson 01: Biến"]
    for c, v in enumerate(row, 1):
        ws.cell(6, c, v)
    wb.save(path)


def test_scaffold_ra_bo_cuc_hien_tai(tmp_path):
    excel = tmp_path / "PM_X.xlsx"
    _pm_excel(excel)
    root = tmp_path / "khoa"
    scaffold_course_resources(str(excel), str(root))

    session = next(p for p in root.iterdir() if p.is_dir())
    names = sorted(p.name for p in (session / "Bài tập").iterdir() if p.is_dir())
    assert len(names) == 16
    assert not any("van_dung" in n for n in names)
    numbers = sorted(int(re.match(r"(\d+)_", n).group(1)) for n in names)
    assert numbers == list(range(1, 17))
    assert any(n.startswith("1_co_ban_1") for n in names)
    assert any(n.startswith("16_tong_hop") for n in names)
    assert not any(n.startswith("17") for n in names)
    assert (session / "Bài thực hành" / "lab_guide.md").is_file()
    lesson = next(p for p in session.iterdir() if p.name.startswith("Lesson"))
    assert not (lesson / "Bài thực hành").exists()


def test_scaffold_uses_the_numbered_folders_already_there(tmp_path):
    excel = tmp_path / "PM_X.xlsx"
    _pm_excel(excel)
    root = tmp_path / "khoa"
    lesson = root / "Session 01 - Getting Started" / "Lesson 1 - Variables"
    (lesson / "reading").mkdir(parents=True)
    (lesson / "reading" / "reading.html").write_text("<p>bài đã sinh</p>", encoding="utf-8")
    scaffold_course_resources(str(excel), str(root))

    assert [p.name for p in root.iterdir() if p.is_dir()] == ["Session 01 - Getting Started"]
    assert [p.name for p in lesson.parent.iterdir() if p.name.startswith("Lesson")] == ["Lesson 1 - Variables"]
    assert (lesson / "reading" / "reading.html").read_text(encoding="utf-8") == "<p>bài đã sinh</p>"
    assert (lesson / "lesson_quiz" / "quiz.json").is_file()


def test_scaffold_refuses_the_old_layout(tmp_path):
    excel = tmp_path / "PM_X.xlsx"
    _pm_excel(excel)
    old = tmp_path / "khoa" / "Session 01 - Nhập môn" / "Lesson 01 - Biến" / "Bài đọc"
    old.mkdir(parents=True)
    with pytest.raises(LegacyLayoutError, match="migrate_course_to_ks26"):
        scaffold_course_resources(str(excel), str(tmp_path / "khoa"))
    assert [p.name for p in old.parent.iterdir()] == ["Bài đọc"]
