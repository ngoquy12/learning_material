"""Scaffold môn học phải ra đúng bố cục hiện tại: 15 bài + bài 16, một lab_guide.md cấp buổi."""

import re

import openpyxl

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
