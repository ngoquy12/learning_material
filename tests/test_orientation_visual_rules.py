"""Bài đọc định hướng không bị đòi sandbox, Section 2.4 hay mục lục 2 cấp của bài lập trình, nhưng vẫn bị giới hạn số từ."""
from core.validators.reading_validator import validate_reading_material
from core.validators.visual_linter import validate_html_visual_layout

# Trang có section-2 nhưng không có sandbox, không có 2.4, mục lục chỉ một cấp.
_PAGE = (
    '<html><body><nav><a class="toc-link" href="#section-1">1</a></nav>'
    '<section id="section-1"><h2>Tổng quan</h2><p>Nội dung tổng quan môn học.</p></section>'
    '<section id="section-2"><h2>Lộ trình</h2><p>Các mốc học tập.</p></section>'
    "</body></html>"
)


def _errs(meta):
    return validate_html_visual_layout(_PAGE, meta)[1]


def test_bai_lap_trinh_van_bi_dong_sandbox_va_muc_2_4():
    errs = _errs({"tech_stack": "python"})
    assert any("Live Pyodide Sandboxes" in e for e in errs)
    assert any("Section 2.4" in e for e in errs)


def test_bai_dinh_huong_khong_bi_dong_sandbox_2_4_va_muc_luc_hai_cap():
    errs = _errs({"tech_stack": "python", "is_orientation": True})
    assert not any("Live Pyodide Sandboxes" in e for e in errs)
    assert not any("Section 2.4" in e for e in errs)
    assert not any("Mục lục Sidebar" in e for e in errs)


def test_validator_truyen_dinh_huong_xuong_visual_linter():
    ok, errs = validate_reading_material(
        _PAGE + "<p>" + "từ " * 300 + "</p>",
        {"tech_stack": "python", "is_orientation": True},
    )
    assert not any("Live Pyodide Sandboxes" in e for e in errs)


def test_bai_dinh_huong_van_bi_gioi_han_so_tu():
    page = "<html><body><section id=\"section-1\"><p>" + "từ " * 3200 + "</p></section></body></html>"
    ok, errs = validate_reading_material(
        page, {"tech_stack": "python", "is_orientation": True, "enforce_word_budget": True})
    assert any(e.startswith("Bài đọc quá dài") for e in errs)
