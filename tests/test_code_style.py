"""Chuan trinh bay ma nguon: dinh danh tieng Anh, fence dung ngon ngu, thut le dung chuan."""
from core.code_style import (
    code_style_prompt_block,
    find_non_english_identifiers,
    fence_language,
    indent_width,
    normalize_code_fences,
)


def test_fence_language_theo_tech_stack():
    assert fence_language("python/core") == "python"
    assert fence_language("JavaScript / Web") == "javascript"
    assert fence_language("java/core") == "java"
    assert fence_language("c++") == "cpp"
    assert fence_language("mysql") == "sql"
    assert fence_language("git") == ""
    assert fence_language("") == ""


def test_indent_width_theo_ngon_ngu():
    assert indent_width("python") == 4
    assert indent_width("java") == 4
    assert indent_width("javascript") == 2
    assert indent_width("typescript") == 2


def test_prompt_block_noi_ro_tieng_anh_va_thut_le():
    block = code_style_prompt_block("python/core")
    assert "tiếng Anh" in block and "snake_case" in block
    assert "4 khoảng trắng" in block and "```python" in block
    js = code_style_prompt_block("javascript/web")
    assert "camelCase" in js and "2 khoảng trắng" in js and "```javascript" in js


def test_prompt_block_rong_voi_mon_khong_phai_lap_trinh():
    assert code_style_prompt_block("git") == ""
    assert code_style_prompt_block("") == ""


def test_phat_hien_ten_tieng_viet_khong_dau():
    code = "def tinh_tong_diem(danh_sach):\n    tong = 0\n    for diem in danh_sach:\n        tong += diem\n    return tong\n"
    found = find_non_english_identifiers(code)
    assert {"tinh_tong_diem", "danh_sach", "tong", "diem"} <= set(found)


def test_ten_tieng_anh_khong_bi_bao():
    code = "def find_card(cards, target):\n    for index, card in enumerate(cards):\n        if card == target:\n            return index\n    return -1\n"
    assert find_non_english_identifiers(code) == []


def test_camel_case_tieng_viet_cung_bi_bao():
    assert find_non_english_identifiers("function tinhTongDiem(danhSach) { return 0; }") == ["tinhTongDiem", "danhSach"]


def test_chuoi_va_chu_thich_tieng_viet_khong_bi_tinh_la_dinh_danh():
    code = 'total = 0  # Tổng điểm của danh sách\nprint("Tong diem cua lop:", total)\n'
    assert find_non_english_identifiers(code) == []


def test_chuan_hoa_fence_khong_nhan_va_text_thanh_python():
    md = "```text\ndef f(n):\n    return n\n```\n\n```\ndef g():\n    pass\n```\n"
    out = normalize_code_fences(md, "python")
    assert out.count("```python") == 2
    assert "```text" not in out


def test_giu_nguyen_fence_ket_qua_in_ra_va_mermaid():
    md = "```\nTong diem: 12\n```\n\n```mermaid\ngraph TD\n```\n\n```bash\npip install x\n```\n"
    assert normalize_code_fences(md, "python") == md


def test_chuan_hoa_ten_nhan_viet_hoa_va_thut_le_tab():
    md = "```Python\ndef f():\n\treturn 1\n```\n"
    out = normalize_code_fences(md, "python")
    assert out == "```python\ndef f():\n    return 1\n```\n"


def test_fence_long_trong_danh_sach_van_duoc_chuan_hoa():
    md = "- Mã nguồn:\n  ```\n  def f():\n      return 1\n  ```\n"
    out = normalize_code_fences(md, "python")
    assert "  ```python\n  def f():" in out


def test_khong_lam_gi_khi_khong_biet_ngon_ngu():
    md = "```text\ndef f():\n    pass\n```\n"
    assert normalize_code_fences(md, "") == md


def test_prompt_sinh_code_duoc_gan_chuan_ma_nguon_theo_tech_stack():
    from core.prompts import render_prompt

    for name in ("reading_master_prompt.j2", "homework_creator.j2", "practical_lab_creator.j2", "quiz_creator.j2", "reading_questions_system.j2"):
        with_code = render_prompt(name, {"tech_stack": "python/core"})
        assert "CHUẨN MÃ NGUỒN" in with_code and "```python" in with_code, name
        assert "CHUẨN MÃ NGUỒN" not in render_prompt(name, {"tech_stack": "git"}), name


def test_prompt_khac_khong_bi_them_khoi_chuan_ma_nguon():
    from core.prompts import render_prompt

    assert "CHUẨN MÃ NGUỒN" not in render_prompt("pm_reviewer.j2", {"tech_stack": "python/core"})


def _reading_html(code: str) -> str:
    return f"<html><body><main><section id='section-2'><h2>Mục 2</h2><pre><code class='language-python'>{code}</code></pre></section></main></body></html>"


def test_validator_bai_doc_bao_loi_dinh_danh_tieng_viet_khi_bat_co():
    from core.validators.reading_validator import validate_reading_material

    meta = {"tech_stack": "python/core", "enforce_code_style": True, "lesson_title": "Đếm số bước"}
    _, errors = validate_reading_material(_reading_html("def tinh_tong(danh_sach):\n    return 0"), meta)
    joined = "\n".join(errors)
    assert "tiếng Việt" in joined and "tinh_tong" in joined and "danh_sach" in joined


def test_validator_khong_bao_khi_ten_tieng_anh_hoac_khong_bat_co():
    from core.validators.reading_validator import validate_reading_material

    meta = {"tech_stack": "python/core", "enforce_code_style": True, "lesson_title": "Đếm số bước"}
    _, errors = validate_reading_material(_reading_html("def calculate_total(items):\n    return 0"), meta)
    assert not any("định danh" in e for e in errors)
    _, errors = validate_reading_material(
        _reading_html("def tinh_tong(danh_sach):\n    return 0"), {**meta, "enforce_code_style": False}
    )
    assert not any("định danh" in e for e in errors)


def test_loi_van_xuoi_co_dau_trong_pre_va_css_khong_bi_nham_la_ma():
    from core.code_style import find_non_english_identifiers_in_html

    page = "<style>/* hay dung <pre> */ pre { overflow: auto; } /* kiem tra */</style><pre>Kiểm tra trong giao diện Sinh viên\nresult = 1</pre>"
    assert find_non_english_identifiers_in_html(page) == []
    assert find_non_english_identifiers_in_html('<pre><code class="language-python">total = tinh_tong(danh_sach)</code></pre>') == ["tinh_tong", "danh_sach"]


def test_chuan_hoa_ca_cay_thu_muc_markdown(tmp_path):
    from core.code_style import normalize_markdown_tree

    (tmp_path / "Bài thực hành").mkdir()
    lab = tmp_path / "Bài thực hành" / "practical_lab.md"
    lab.write_text("```text\ndef f():\n\treturn 1\n```\n", encoding="utf-8")
    ok = tmp_path / "ok.md"
    ok.write_text("```python\ndef g():\n    return 2\n```\n", encoding="utf-8")
    other = tmp_path / "data.json"
    other.write_text("```text\ndef f(): pass\n```", encoding="utf-8")

    changed = normalize_markdown_tree(tmp_path, "python/core")

    assert changed == [lab]
    assert lab.read_text(encoding="utf-8") == "```python\ndef f():\n    return 1\n```\n"
    assert other.read_text(encoding="utf-8").startswith("```text")
    assert normalize_markdown_tree(tmp_path, "python/core") == []
    assert normalize_markdown_tree(tmp_path, "git") == []


def test_van_ban_markdown_bao_dinh_danh_tieng_viet_va_fence_sai_nhan():
    from core.code_style import find_code_style_issues

    md = (
        "```python\ndef tinh_tong(danh_sach):\n    return 0\n```\n\n"
        "```python\ndef ok(items):\n    return items\n```\n\n"
        "```text\ndef g():\n    pass\n```\n"
    )
    issues = find_code_style_issues(md)
    assert any("tiếng Việt" in m and "tinh_tong" in m and "danh_sach" in m for m in issues)
    assert any("```text" in m for m in issues)


def test_van_ban_markdown_sach_khong_co_van_de():
    from core.code_style import find_code_style_issues

    md = "Giải thích bằng tiếng Việt.\n\n```python\ndef find_card(cards, target):\n    return -1\n```\n\n```\nKết quả: 3\n```\n"
    assert find_code_style_issues(md) == []


def test_quiz_validator_bao_dinh_danh_tieng_viet_trong_cau_hoi():
    from core.validators.quiz_validator import validate_quiz_json

    quiz = [{
        "question": "Xét hàm:\n\n```python\ndef nhan_he_so_diem(danh_sach):\n    return danh_sach\n```\n\nKết quả là gì?",
        "options": ["A", "B", "C", "D"], "explanation": "x", "instant_feedback": "y",
    }]
    ok, errors = validate_quiz_json(quiz)
    assert not ok and any("Câu 1" in e and "tiếng Việt" in e for e in errors)


def test_cong_harness_lab_va_quiz_bao_dinh_danh_tieng_viet(tmp_path):
    from core.harness.gates.lab import check_lab
    from core.harness.options import VerifyOptions

    lab = tmp_path / "practical_lab.md"
    lab.write_text("## Lab 1 - Dem buoc (10 phút)\n\n```text\ndef tinh_tong(danh_sach):\n    return 0\n```\n\n**Kết quả mong đợi:** 0\n", encoding="utf-8")
    messages = [f.message for f in check_lab(lab, VerifyOptions()).findings]
    assert not any("tinh_tong" in m for m in messages)  # fence `text` không phải ngôn ngữ nên chưa đủ căn cứ

    lab.write_text("## Lab 1 - Dem buoc (10 phút)\n\n```python\ndef tinh_tong(danh_sach):\n    return 0\n```\n\n**Kết quả mong đợi:** 0\n", encoding="utf-8")
    messages = [f.message for f in check_lab(lab, VerifyOptions()).findings]
    assert any("tiếng Việt" in m and "tinh_tong" in m for m in messages)


def test_quiz_validator_bat_ma_nam_cuoi_cau_hoi():
    from core.validators.quiz_validator import validate_quiz_json

    quiz = [{"question": "Xét hàm:\n```python\ndef dem_buoc_chia_doi(n):\n    return n\n```", "options": ["A", "B", "C", "D"], "explanation": "x", "instant_feedback": "y"}]
    ok, errors = validate_quiz_json(quiz)
    assert not ok and any("dem_buoc_chia_doi" in e for e in errors)


def test_the_dong_fence_gan_nhan_bi_bao_va_van_doc_duoc_ma():
    from core.code_style import find_code_style_issues

    md = "Xét:\n\n```python\ndef nhan_he_so_diem(danh_sach):\n    return danh_sach\n```python\nKết quả?"
    issues = find_code_style_issues(md)
    assert any("thẻ đóng" in m.lower() for m in issues)
    assert any("nhan_he_so_diem" in m for m in issues)


def test_html_slide_doc_pre_khong_nhan_ngon_ngu_khi_bat_any_pre():
    from core.code_style import find_non_english_identifiers_in_html

    page = '<div class="codecard"><pre>def tinh_tong(danh_sach):\n    return 0</pre></div>'
    assert find_non_english_identifiers_in_html(page) == []
    assert find_non_english_identifiers_in_html(page, any_pre=True) == ["tinh_tong", "danh_sach"]


def test_cong_slide_html_bao_dinh_danh_tieng_viet(tmp_path):
    from core.harness.gates.slide_html import static_html_findings

    page = '<section class="slide"><div class="codecard"><pre>def tinh_tong(danh_sach):\n    return 0</pre></div></section>'
    messages = [f.message for f in static_html_findings(page)]
    assert any("tiếng Việt" in m and "tinh_tong" in m for m in messages)
    ok = '<section class="slide"><div class="codecard"><pre>def total(items):\n    return 0</pre></div></section>'
    assert not any("tiếng Việt" in f.message for f in static_html_findings(ok))


def test_chu_thich_tieng_viet_khong_dau_bi_bat():
    from core.code_style import find_unaccented_vietnamese_comments

    code = (
        "def total(items):\n"
        "    # Truong hop co so: danh sach rong\n"
        "    if not items:\n"
        "        return 0  # tra ve tong bang 0\n"
        "    # Trường hợp cơ sở đã xử lý ở trên\n"
        "    # TODO: refactor later\n"
        "    return items[0] + total(items[1:])\n"
    )
    assert find_unaccented_vietnamese_comments(code) == ["Truong hop co so: danh sach rong", "tra ve tong bang 0"]
