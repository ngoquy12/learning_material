"""Hồ sơ nhóm môn: chọn theo mã môn hoặc tên môn, không mượn hồ sơ của nhóm khác."""
import pytest

from core.course_profiles import PROFILES_DIR, resolve_profile


def name_of(tech_stack, course_name):
    profile = resolve_profile(tech_stack, course_name)
    return profile and profile.name


def test_profile_never_borrowed():
    assert resolve_profile("Python", "IT-301 CTDL GT").name == "thuat_toan_python"
    assert resolve_profile("Python", "Lập trình Python cơ bản") is None
    assert resolve_profile("JavaScript", "Cấu trúc dữ liệu với JavaScript") is None


@pytest.mark.parametrize("tech_stack, course_name, expected", [
    ("python/core", "IT-401 Thuật toán nâng cao", "thuat_toan_python"),
    ("python", "Cấu trúc dữ liệu và giải thuật I", "thuat_toan_python"),
    ("python", "PM_IT301_CTDL_GT_I", "thuat_toan_python"),
    ("python", "Cau_truc_du_lieu_va_giai_thuat", "thuat_toan_python"),
    ("Java", "IT-301 Cấu trúc dữ liệu", None),
    ("python, numpy", "IT-302 Toán ứng dụng", "toan_du_lieu"),
    ("Docker", "IT-404 DevOps", "ha_tang_devops"),
    ("Docker", "Docker cơ bản", None),
    ("python", "IT-3010 Môn khác", None),
    ("python", "", None),
    ("", "Thuật toán", None),
    *(("python", f"IT-{code} Môn", "ung_dung_ai_llm") for code in (303, 304, 402, 403, 501, 502)),
])
def test_chon_ho_so_theo_ma_hoac_ten_mon(tech_stack, course_name, expected):
    assert name_of(tech_stack, course_name) == expected


def test_ho_so_mang_muc_1_den_4_va_6():
    text = resolve_profile("python", "IT-301").prompt_text
    for heading in ("## 1. ", "## 2. ", "## 3. ", "## 4. ", "## 6. "):
        assert heading in text
    for heading in ("## 5. ", "## 7. ", "## 7A. ", "## 8. ", "## Ví dụ đã duyệt", "Trạng thái:"):
        assert heading not in text
    assert "pop(0)" in text and "ArrayTrace" not in text


def test_trang_thai_kiem_chung_lay_tu_ho_so():
    assert resolve_profile("python", "IT-301").verified is True
    assert resolve_profile("python", "IT-302").verified is False


def test_moi_ho_so_trong_thu_muc_deu_chon_duoc():
    chosen = {name_of("python", f"IT-{code}") for code in (301, 302, 303, 404)}
    assert chosen == {p.stem for p in PROFILES_DIR.glob("*.md")} - {"README"}


def test_missing_profile_is_announced(capsys):
    resolve_profile("Python", "Lập trình Python cơ bản")
    assert "chưa có hồ sơ nhóm môn" in capsys.readouterr().out


def test_ho_so_ban_nhap_duoc_bao(capsys):
    resolve_profile("python", "IT-302")
    assert "bản nháp" in capsys.readouterr().out
    resolve_profile("python", "IT-301")
    assert capsys.readouterr().out == ""
