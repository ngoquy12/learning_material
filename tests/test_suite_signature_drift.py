"""Hai nhóm bài sinh song song cùng tên hàm khác chữ ký: đổi tên tất định ở nhóm sau, bài có số nhỏ nhất giữ chữ ký."""
from agents.creators.exercise_package_creator import ExercisePackage
from agents.creators.homework_creator import resolve_signature_drift, suite_signature_issues


def pkg(idx, code):
    test = "from habit import points\n\n\ndef test_points():\n    assert points(1) is not None\n"
    return ExercisePackage(idx=idx, level_name="", pdf_level="co_ban", title=f"Bài {idx}",
                           brief_md=f"Hiện thực `points` cho bài {idx}.", criteria_md="Hàm `points` đúng.",
                           starter_files={"habit.py": code, "tests/test_habit.py": test},
                           solution_files={"habit.py": code, "tests/test_habit.py": test}, guide_md="Gọi points(...)")


def test_doi_ten_nhom_sau_va_het_lech():
    packages = {4: pkg(4, "def points(step):\n    return step\n"),
                10: pkg(10, "def points(days, interval):\n    return days // interval\n"),
                11: pkg(11, "def points(days, interval):\n    return days\n")}
    assert suite_signature_issues(packages, "python")
    notes = resolve_signature_drift(packages, "python")
    assert len(notes) == 1 and "points_by_days" in notes[0]
    assert "def points(step)" in packages[4].solution_files["habit.py"]
    assert "def points_by_days(days, interval)" in packages[10].solution_files["habit.py"]
    assert "points_by_days(1)" in packages[11].solution_files["tests/test_habit.py"]
    assert "`points_by_days`" in packages[10].brief_md and "points_by_days" in packages[11].guide_md
    assert suite_signature_issues(packages, "python") == {}


def test_khong_lech_thi_khong_doi():
    packages = {1: pkg(1, "def points(step):\n    return step\n"), 2: pkg(2, "def points(step):\n    return 1\n")}
    assert resolve_signature_drift(packages, "python") == []


def test_dung_lai_bang_tieu_chi_tong_hop_tu_tung_bai(tmp_path):
    from agents.creators.homework_creator import rebuild_rubric_summary

    for n, title in ((2, "Bài hai"), (1, "Bài một"), (10, "Bài mười")):
        d = tmp_path / f"{n}_co_ban_{n}_x"
        d.mkdir()
        (d / "de_bai_bai_tap.md").write_text(f"## <center>[Cơ bản {n}] {title}</center>\n", encoding="utf-8")
        (d / "tieu_chi_cham_diem_ai.md").write_text(f"Tiêu chí của {title}", encoding="utf-8")
    out = rebuild_rubric_summary(tmp_path, "Session 03 - Đệ quy").read_text(encoding="utf-8")
    assert out.startswith("# BẢNG TIÊU CHÍ ĐÁNH GIÁ TỔNG HỢP (100đ) - Session 03 - Đệ quy")
    assert out.index("Bài một") < out.index("Bài hai") < out.index("Bài mười")
    assert "## [Cơ bản 1] Bài một\n\nTiêu chí của Bài một" in out
