"""Quy tắc KS26 của bài đọc: bộ kiểm, cổng harness và script của skill."""
from __future__ import annotations

import pytest

from core.harness.gates.reading import check_reading
from core.harness.options import VerifyOptions
from core.reading_budget import count_simulators, measure_html
from core.validators.reading_validator import ks26_structure_errors, validate_reading_material

KINDS = ["python", "javascript", "agile"]
ORIENTATION = (
    '<section id="course-orientation"><h2>Định hướng môn học</h2>'
    "<h3>Môn học này học gì</h3><p>Các chặng của môn.</p>"
    "<h3>Học xong bạn làm được gì</h3><p>Sản phẩm cuối môn.</p>"
    "<h3>Lợi ích cho bạn</h3><p>Nền cho các môn sau.</p></section>"
)
LEARN_WITH_AI = (
    '<div id="learn-with-ai"><p>Học cùng AI (mức AI-1).</p><ul>'
    "<li>Hãy hỏi tôi ba câu về bài này, không giải hộ.</li>"
    "<li>Kiểm chứng: chạy lại đoạn mã rồi so với câu trả lời.</li></ul></div>"
)
QUESTION = '<div class="selftest-question"><p>Câu {n}. Kết quả là gì?</p></div>'
MISTAKE = (
    '<h3 id="sec-4-{n}">4.{n}. Lỗi thường gặp số {n}</h3>'
    "<p><strong>Tình huống:</strong> nhân viên tra một mã đơn.</p>{bad}"
    "<p><strong>Chạy thử:</strong> nhập mã cuối, biến đếm tăng tới ba rồi dừng sai.</p>"
    "<p><strong>Vì sao:</strong> vòng lặp dừng sớm so với ý ở mục 2.1.</p>"
    "<p><strong>Cách sửa:</strong> dùng mã ở mục 2.1 rồi chạy lại.</p>"
)


def page(kind: str = "python", words: int = 1100, first: bool = False) -> str:
    """Trang đạt cho một lesson của môn Python, JavaScript hoặc môn không có mã."""
    code = kind != "agile"
    lang = f"language-{kind}"
    block = f'<pre><code class="{lang}">total = 1</code></pre>' if code else "<table><tr><td>Bước</td></tr></table>"
    wrap = block if code else f'<div class="overflow-x-auto">{block}</div>'
    sandbox = ""
    if kind == "python":
        sandbox = ('<pre><code id="code-sb-1" class="language-python">print(1)</code></pre>'
                   '<button type="button" onclick="runPythonCode()">Chạy</button>')
    examples = "".join(
        f'<h3 id="sec-3-{n}">3.{n}. Ví dụ số {n}</h3><p>Áp dụng mục 2.{n}: tra đơn hàng.</p>'
        f"<p>Yêu cầu bài toán: tìm đúng mã.</p>{wrap}"
        for n in (1, 2, 3)
    )
    bad = '<pre><code class="%s">total = 0</code></pre>' % lang if code else ""
    body = (
        (ORIENTATION if first else "")
        + '<section id="section-1"><h2>1. Vấn đề</h2><p>Cửa hàng cần tra đơn.</p>@@FILLER@@</section>'
        + '<section id="section-2"><h2>2. Cơ chế</h2><h3 id="sec-2-1">2.1. Duyệt</h3><p>Ý một.</p>'
        + ('<h3 id="sec-2-4">2.4. Mô phỏng cơ chế vận hành từng bước</h3><div data-simulator="1">'
           '<p id="viz-line-1">Dòng một.</p><button type="button">Tiếp</button></div>' if code else "")
        + "</section>"
        + f'<section id="section-3"><h2>3. Ví dụ</h2>{examples}{sandbox}</section>'
        + '<section id="section-4"><h2>4. Lỗi thường gặp</h2>'
        + MISTAKE.format(n=1, bad=bad) + MISTAKE.format(n=2, bad=bad) + "</section>"
        + '<section id="section-5"><h2>5. Tự kiểm tra</h2><a href="https://example.org/doc">Tài liệu</a>'
        + LEARN_WITH_AI
        + '<div id="selftest-section">' + QUESTION.format(n=1) + QUESTION.format(n=2) + "</div></section>"
    )
    # Trang thật kèm CSS và JS của mẫu nên lớn hơn ngưỡng dung lượng tối thiểu; chèn style cho tương đương.
    style = "<style>" + "a{}" * 7000 + "</style>"
    html = f"<!doctype html><html><head>{style}</head><body><h1>Tra đơn hàng</h1>{body}</body></html>"
    missing = words - measure_html(html.replace("@@FILLER@@", "")).words
    return html.replace("@@FILLER@@", "<p>" + "chữ " * missing + "</p>")


def meta(kind: str, **extra) -> dict:
    return {"tech_stack": kind, "lesson_title": "Tra đơn hàng", "lesson_type": "THEORY",
            "enforce_word_budget": True, "enforce_code_style": True, **extra}


def errors_of(html: str, kind: str = "python", **extra) -> list:
    return validate_reading_material(html, meta(kind, **extra))[1]


def gate(tmp_path, html: str, course: str = "IT201"):
    # Cổng suy ra môn không có mã từ tên thư mục môn.
    target = tmp_path / course / "Session 02" / "Lesson 02 - Lookup" / "reading" / "reading.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(html, encoding="utf-8")
    return check_reading(target, VerifyOptions())


@pytest.mark.parametrize("first", [False, True])
@pytest.mark.parametrize("kind", KINDS)
def test_trang_mau_dat(kind, first, tmp_path):
    html = page(kind, first=first)
    assert errors_of(html, kind, is_first_lesson=first) == []
    result = gate(tmp_path, html, "Agile Scrum" if kind == "agile" else "IT201")
    assert [f.message for f in result.findings if f.severity == "error"] == []


def _drop_first(html: str, old: str, new: str = "") -> str:
    assert old in html
    return html.replace(old, new, 1)


BREAKS = {
    "mot_cau_hoi": (QUESTION.format(n=2), "", "Tự kiểm tra"),
    "ba_cau_hoi": (QUESTION.format(n=2), QUESTION.format(n=2) + QUESTION.format(n=3), "Tự kiểm tra"),
    "khong_hoc_cung_ai": (LEARN_WITH_AI, "", "Học cùng AI"),
    "hai_khoi_ai": (LEARN_WITH_AI, LEARN_WITH_AI * 2, "Học cùng AI"),
    "khoi_ai_ngoai_muc_5": (LEARN_WITH_AI, "", "Học cùng AI"),
    "khoi_ai_ba_y": ("</ul></div>", "<li>Ý ba.</li></ul></div>", "Học cùng AI"),
    "khoi_ai_qua_dai": ("không giải hộ.", "không giải hộ" + " chữ" * 80 + ".", "Học cùng AI"),
    "khoi_dinh_huong_o_bai_khac": ('<section id="section-1">', ORIENTATION + '<section id="section-1">', "Định hướng"),
    "vi_du_thieu_ap_dung": ("Áp dụng mục 2.2: ", "", "Mục 3"),
    "thieu_tinh_huong": ("<strong>Tình huống:</strong>", "", "Tình huống"),
    "thieu_chay_thu": ("<strong>Chạy thử:</strong>", "", "Chạy thử"),
    "thieu_vi_sao": ("<strong>Vì sao:</strong>", "", "Vì sao"),
    "thieu_cach_sua": ("<strong>Cách sửa:</strong>", "", "Cách sửa"),
    "thieu_ma_sai": ('<pre><code class="language-python">total = 0</code></pre>', "", "Mã sai"),
    "hai_mo_phong": ('<section id="section-4">', '<section id="section-4"><div class="sim">Mô phỏng.</div>', "Mô phỏng"),
}


@pytest.mark.parametrize("name", BREAKS)
def test_pha_mot_diem_thi_dung_mot_loi(name):
    old, new, point = BREAKS[name]
    html = _drop_first(page(), old, new)
    if name == "khoi_ai_ngoai_muc_5":
        html = _drop_first(html, '<section id="section-5">', LEARN_WITH_AI + '<section id="section-5">')
    errors = errors_of(html)
    assert len(errors) == 1 and point in errors[0], errors


def test_khoi_ai_sau_phan_tu_kiem_tra_bi_loi():
    html = _drop_first(page(), LEARN_WITH_AI).replace("</div></section></body>", "</div>" + LEARN_WITH_AI + "</section></body>")
    errors = errors_of(html)
    assert len(errors) == 1 and "#selftest-section" in errors[0], errors


FIRST_BREAKS = {
    "thieu_khoi": (ORIENTATION, ""),
    "hai_phan": ("<h3>Lợi ích cho bạn</h3>", ""),
    "co_ma": ("<p>Các chặng của môn.</p>", "<p>Gọi <code>print</code> trong môn.</p>"),
    "sau_muc_1": (ORIENTATION, ""),
}


@pytest.mark.parametrize("name", FIRST_BREAKS)
def test_khoi_dinh_huong_cua_lesson_dau(name):
    old, new = FIRST_BREAKS[name]
    html = _drop_first(page(first=True), old, new)
    if name == "sau_muc_1":
        html = _drop_first(html, '<section id="section-2">', ORIENTATION + '<section id="section-2">')
    errors = errors_of(html, is_first_lesson=True)
    assert len(errors) == 1 and "Định hướng" in errors[0], errors


def test_mon_khong_ma_khong_bi_doi_ma_sai():
    assert "Mã sai" not in " ".join(errors_of(page("agile"), "agile"))


def test_muc_4_tong_ket_va_bang_khong_phai_loi_thuong_gap():
    extra = ('<h3>4.3. Kiến thức trọng tâm</h3><ul><li>Ý chính.</li></ul>'
             '<h3>4.4. Bảng quyết định</h3><p>Chọn cách duyệt.</p>')
    html = _drop_first(page(), '<h3 id="sec-4-1">', extra + '<h3 id="sec-4-1">')
    assert errors_of(html) == []


def test_muc_4_tieu_de_nhom_va_muc_khong_co_loi_nao():
    html = _drop_first(page(), '<h3 id="sec-4-1">', "<h3>4.0. Các lỗi</h3><h4>Lỗi một</h4>")
    html = html.replace("<h3 id=\"sec-4-2\">", "<h4>").replace("số 2</h3>", "số 2</h4>")
    html = html.replace("<h4>Lỗi một</h4>4.1. Lỗi thường gặp số 1</h3>", "<h4>Lỗi một</h4>")
    assert errors_of(html) == []

    empty = page()
    start, end = empty.index('<h3 id="sec-4-1">'), empty.index('<section id="section-5">')
    errors = errors_of(empty[:start] + "<p>Tóm lại.</p></section>" + empty[end:])
    assert len(errors) == 1 and "không có lỗi thường gặp" in errors[0], errors


def test_cau_ap_dung_tren_the_mo_hop_thoai_cung_tinh():
    cards = "".join(
        f"<button type=\"button\" class=\"ks-card\" onclick=\"openModal('m{n}')\">Áp dụng mục 2.{n}: tra đơn.</button>"
        for n in (1, 2, 3))
    dialogs = "".join(f'<dialog id="m{n}"><h3>3.{n}. Ví dụ</h3><p>Nội dung.</p></dialog>' for n in (1, 2, 3))
    html = f'<section id="section-3">{cards}{dialogs}</section>'

    def section3(source):
        return [e for e in ks26_structure_errors(source, first_lesson=False, is_orientation=False, is_non_code=False)
                if e.startswith("Mục 3")]

    assert section3(html) == []
    broken = section3(html.replace("Áp dụng mục 2.2", "Xem"))
    assert len(broken) == 1 and "1/3" in broken[0] and "3.2" in broken[0]


def test_dau_hieu_mo_phong_long_nhau_tinh_mot():
    one = ('<section id="section-2"><div class="sim" data-simulator="1"><div id="viz-a"><p id="viz-b">x</p></div>'
           "</div></section>")
    assert count_simulators(one) == 1
    # mô phỏng dựng tay không có khối bọc: các id viz- trong một mục là một mô phỏng
    bare = '<section id="section-2"><p id="viz-a">x</p><p id="viz-b">y</p></section>'
    assert count_simulators(bare) == 1
    assert count_simulators(one + bare.replace("section-2", "section-3")) == 2


def test_buoi_dinh_huong_khai_bao_chi_ap_ngan_sach():
    html = "<html><body><section id='section-1'><p>" + "chữ " * 1500 + "</p></section></body></html>"
    assert ks26_structure_errors(html, first_lesson=False, is_orientation=True, is_non_code=False) == []
    errors = errors_of(html, lesson_type="ORIENTATION")
    assert any(e.startswith("Bài đọc quá dài") for e in errors)
    assert not any("Tự kiểm tra" in e or "Học cùng AI" in e for e in errors), errors


def test_tu_khoa_dinh_huong_khong_che_quy_tac_lesson_dau():
    title = "Giới thiệu môn học và vai trò của thuật toán"
    assert errors_of(page(first=True), lesson_title=title, is_first_lesson=True) == []
    errors = errors_of(page(), lesson_title=title, is_first_lesson=True)
    assert len(errors) == 1 and "#course-orientation" in errors[0], errors


@pytest.mark.parametrize("words,first", [(1401, False), (1701, True)])
def test_qua_tran_bi_ca_bo_kiem_va_cong_tu_choi(words, first, tmp_path):
    html = page(words=words, first=first)
    assert measure_html(html).words == words
    errors = errors_of(html, is_first_lesson=first)
    assert len(errors) == 1 and errors[0].startswith("Bài đọc quá dài"), errors
    assert f"đang {words} từ" in errors[0] and f"<= {words - 1} từ" in errors[0]
    result = gate(tmp_path, html)
    assert [f.message for f in result.findings if f.severity == "error"] == errors


@pytest.mark.parametrize("words,first", [(1400, False), (1700, True)])
def test_dung_tran_thi_qua(words, first):
    assert errors_of(page(words=words, first=first), is_first_lesson=first) == []


def test_900_tu_qua_kem_canh_bao(tmp_path):
    html = page(words=900)
    assert errors_of(html) == []
    result = gate(tmp_path, html)
    assert result.status != "fail"
    assert any("900 từ, dưới mục tiêu" in f.message and f.severity == "warning" for f in result.findings)
    assert result.detail["word_count"] == 900


def test_duoi_600_tu_la_loi():
    errors = errors_of(page(words=599))
    assert len(errors) == 1 and errors[0].startswith("Bài đọc quá ngắn"), errors


def test_python_mot_khung_chay_khong_bi_doi_them():
    html = page("python")
    assert measure_html(html).sandboxes == 1
    assert not any("sandbox" in e.lower() or "khung chạy" in e for e in errors_of(html))


def test_script_cua_skill_dung_cung_quy_tac(tmp_path, capsys, monkeypatch):
    from core.harness.gates._skill_loader import load_skill_script

    script = load_skill_script("reading_generator", "check_reading")
    target = tmp_path / "reading.html"

    def run(html, *flags):
        target.write_text(html, encoding="utf-8")
        monkeypatch.setattr("sys.argv", ["check_reading.py", str(target), "--tech-stack", "python", *flags])
        return script.main(), capsys.readouterr().out

    assert run(page(first=True))[0] == 0
    code, out = run(page(), "--first-lesson")
    assert code == 1 and "#course-orientation" in out
    code, out = run(page(words=1500), "--no-budget")
    assert code == 0, out
    code, out = run(_drop_first(page(), LEARN_WITH_AI), "--no-budget")
    assert code == 1 and "Học cùng AI" in out


# ── Mục 4: nhận diện lỗi theo nội dung ───────────────────────────────────────


def _before_mistakes(extra: str) -> str:
    return _drop_first(page(), '<h3 id="sec-4-1">', extra + '<h3 id="sec-4-1">')


@pytest.mark.parametrize("title", [
    "Khi nào dùng for, khi nào dùng while", "So sánh hai cách duyệt", "Ma trận quyết định",
    "Lựa chọn cách làm phù hợp", "Quy tắc cần nhớ", "Tổng hợp kiến thức",
])
def test_muc_4_tieu_de_thuong_khong_bi_coi_la_loi(title):
    assert errors_of(_before_mistakes(f"<h3>4.3. {title}</h3><p>Nội dung tóm lại.</p>")) == []


@pytest.mark.parametrize("extra", [
    "<h3>4.3. Lỗi quên tăng biến đếm</h3><p>Mô tả.</p>",
    "<h3>Sai lầm khi chia cho không</h3><p>Mô tả.</p>",
    "<h3>4.3. Các lỗi thường gặp</h3><h4>Quên tăng biến đếm</h4><p>Mô tả.</p>",
    "<h3>4.3. Những sai lầm thường gặp</h3><h4>Quên tăng biến đếm</h4><p>Mô tả.</p>",
    '<h3>4.3. Bảng băm bị trùng khóa</h3><pre><code class="language-python">x = 1</code></pre>',
])
def test_muc_4_nhan_ra_loi_theo_noi_dung(extra):
    errors = errors_of(_before_mistakes(extra))
    assert len(errors) == 1 and "thiếu Tình huống" in errors[0], errors


def test_muc_4_khong_co_loi_thi_noi_cach_nhan_ra():
    html = page()
    start, end = html.index('<h3 id="sec-4-1">'), html.index('<section id="section-5">')
    errors = errors_of(html[:start] + "<h3>4.1. Tổng hợp</h3><p>Ý.</p></section>" + html[end:])
    assert len(errors) == 1 and "không có lỗi thường gặp" in errors[0], errors
    assert 'bắt đầu bằng "Lỗi" hoặc "Sai lầm"' in errors[0] and "khối mã" in errors[0]


# ── Mục 4: các dạng nhãn ─────────────────────────────────────────────────────


def _replace_label(label: str, new: str) -> str:
    html = page()
    start = html.index(f"<p><strong>{label}:</strong>")
    end = html.index("</p>", start) + len("</p>")
    return html[:start] + new + html[end:]


@pytest.mark.parametrize("label,form", [
    ("Vì sao", "<p><strong>Vì sao sai:</strong> vòng lặp dừng sớm.</p>"),
    ("Vì sao", "<p>Vì sao lỗi xảy ra: vòng lặp dừng sớm.</p>"),
    ("Cách sửa", "<p>Cách sửa lỗi: dùng mã ở mục 2.1.</p>"),
    ("Chạy thử", "<p>Chạy thử với n = 3: biến đếm dừng ở hai.</p>"),
    ("Tình huống", "<p>1. Tình huống: tra một mã đơn.</p>"),
    ("Tình huống", "<p>Tình huống – tra một mã đơn.</p>"),
    ("Vì sao", "<div>Vì sao: vòng lặp dừng sớm.</div>"),
    ("Vì sao", "<div><span>Vì sao:</span> vòng lặp dừng sớm.</div>"),
    ("Vì sao", "<dl><dt>Vì sao</dt><dd>Dừng sớm.</dd></dl>"),
    ("Vì sao", "<h4>Vì sao cụ thể</h4><p>Vòng lặp dừng sớm.</p>"),
    ("Cách sửa", "<p><em>Ghi chú.</em><br><strong>Cách sửa</strong> dùng mã ở mục 2.1.</p>"),
])
def test_muc_4_nhan_dang_viet_khac(label, form):
    assert errors_of(_replace_label(label, form)) == []


def test_muc_4_nhan_la_tieu_de_con_thuoc_loi_bao_no():
    html = page()
    for label in ("Tình huống", "Chạy thử", "Vì sao", "Cách sửa"):
        html = html.replace(f"<p><strong>{label}:</strong>", f"<h4>{label} cụ thể</h4><p>")
    assert errors_of(html) == []


def test_muc_4_khung_div_boc_hai_loi_khong_bao_thieu_nham():
    wrapped = page()
    start, end = wrapped.index("<p><strong>Tình huống:</strong>"), wrapped.index('<h3 id="sec-4-2">')
    second = wrapped[end:wrapped.index('<section id="section-5">') - len("</section>")]
    body = second[second.index("<p>"):]
    wrapped = wrapped[:start] + "<div>" + wrapped[start:end] + body + "</div></section>" + wrapped[wrapped.index('<section id="section-5">'):]
    assert errors_of(wrapped) == []


@pytest.mark.parametrize("label,sentence", [
    ("Vì sao", "<p>Vì sao danh sách chậm thì xem hình bên dưới.</p>"),
    ("Cách sửa", "<p>Cách sửa này rất đơn giản.</p>"),
    ("Vì sao", "<p>Hãy đọc kỹ <strong>vì sao</strong> nó chậm.</p>"),
    ("Chạy thử", "<p>Chạy thử nghiệm xong thì ghi lại kết quả vào sổ: đó là thói quen tốt.</p>"),
])
def test_muc_4_cau_van_thuong_khong_phai_nhan(label, sentence):
    errors = errors_of(_replace_label(label, sentence))
    assert len(errors) == 1 and f"thiếu {label}" in errors[0], errors
    assert f'mở đầu đoạn bằng "{label}:"' in errors[0]


# ── Reviewer và cổng cùng quyết định môn không mã ────────────────────────────

DESIGN_COURSE_DIR = "PM_IT105_Phân_tích_và_thiết_kế_hệ_thống"


def _review_state(html: str, course_dir: str, tech_stack: str) -> dict:
    return {"session_id": "Session 02", "lesson_id": "Lesson 01", "tech_stack": tech_stack,
            "session_kind": "THEORY", "course_dir_name": f"pms/{course_dir}", "html_content": html,
            "core_ssot": {"session_title": "Tra đơn hàng"}}


def _review_errors(monkeypatch, html: str, course_dir: str) -> str:
    """Lỗi của bộ kiểm khi chạy qua html_ux_reviewer; dừng trước bước gọi mô hình."""
    from agents import reviewer_agents

    real, seen = reviewer_agents.validate_resource, []

    def spy(*args):
        seen.extend(real(*args)[1])
        return False, ["dừng ở đây"]

    monkeypatch.setattr(reviewer_agents, "validate_resource", spy)
    reviewer_agents.html_ux_reviewer(_review_state(html, course_dir, "sql"))
    monkeypatch.setattr(reviewer_agents, "validate_resource", real)
    return " ".join(seen)


def test_reviewer_va_cong_cung_bo_ma_sai_cho_mon_khong_ma(tmp_path, monkeypatch):
    html = page("sql").replace('<pre><code class="language-sql">total = 0</code></pre>', "")
    assert "Mã sai" not in " ".join(f.message for f in gate(tmp_path, html, DESIGN_COURSE_DIR).findings)
    assert "Mã sai" not in _review_errors(monkeypatch, html, DESIGN_COURSE_DIR)
    assert "Mã sai" in _review_errors(monkeypatch, html, "PM_IT201_Co_so_du_lieu")


def test_reviewer_cam_ma_python_theo_ten_mon(monkeypatch):
    from agents import reviewer_agents

    monkeypatch.setattr(reviewer_agents, "validate_resource", lambda *a: (True, []))
    for name in ("check_structural_completeness", "check_unaccented_vietnamese", "check_forbidden_emojis",
                 "check_knowledge_scope_violations", "check_forbidden_keywords"):
        monkeypatch.setattr(reviewer_agents, name, lambda *a, **k: "")
    state = _review_state("<p>def total(items): pass</p>", DESIGN_COURSE_DIR, "python")
    feedback = reviewer_agents.html_ux_reviewer(state).get("feedback", "")
    assert "mã" in feedback.lower(), feedback


# ── Số khung chạy của môn Python ─────────────────────────────────────────────

SANDBOX = '<pre><code id="code-sb-sb-{n}" class="language-python">print(1)</code></pre>'
SHARED_SCRIPT = "<script>function runPythonCode(id) {{ return 'code-sb-'; }}</script>"


@pytest.mark.parametrize("sandboxes,script,flagged", [(0, "", True), (1, "", False), (0, SHARED_SCRIPT, True)])
def test_mon_python_dem_khung_chay_that(sandboxes, script, flagged):
    from core.validators.visual_linter import validate_html_visual_layout

    body = "".join(SANDBOX.format(n=n) for n in range(sandboxes))
    html = f'<section id="section-3">{body}</section>{script.format()}'
    errors = validate_html_visual_layout(html, {"tech_stack": "python", "skip_size_check": True})[1]
    assert any("khung chạy" in e for e in errors) is flagged, errors


# ── Mục 4: bảng và tiêu đề nhóm ──────────────────────────────────────────────


def _snippet_decision_table() -> str:
    """Bảng quyết định mẫu trong html_snippets.md của skill (có cột "Tình huống")."""
    from pathlib import Path

    path = (Path(__file__).resolve().parents[1]
            / "goi_ky_nang_hoc_lieu/skills/reading_generator/reference/html_snippets.md")
    block = path.read_text(encoding="utf-8").split("## 7. Decision table", 1)[1].split("```html", 1)[1].split("```", 1)[0]
    assert "Tình huống" in block
    return block.replace("{...}", "Tra theo mã")


def _table(rows: str) -> str:
    return f'<div class="overflow-x-auto"><table>{rows}</table></div>'


BODY_ROW = "<tr><td>Tra theo mã</td><td>Từ điển</td></tr>"
HEADER_TABLES = {
    "snippet": _snippet_decision_table(),
    "th_nen_dung": _table("<tr><th>Tình huống</th><th>Nên dùng</th></tr>" + BODY_ROW),
    "th_su_dung": _table("<tr><th>Tình huống sử dụng</th><th>Cấu trúc</th></tr>" + BODY_ROW),
    "loi_cach_sua": _table("<tr><th>Lỗi</th><th>Cách sửa</th></tr>" + BODY_ROW),
    "td_thead": _table("<thead><tr><td>Tình huống</td><td>Cách chọn</td></tr></thead><tbody>" + BODY_ROW + "</tbody>"),
    "td_strong_thead": _table("<thead><tr><td><strong>Tình huống</strong></td><td><strong>Cách chọn</strong></td></tr>"
                              "</thead><tbody>" + BODY_ROW + "</tbody>"),
    "td_dong_dau": _table("<tr><td>Tình huống</td><td>Cách chọn</td></tr>" + BODY_ROW),
    "td_strong_dong_dau": _table("<tr><td><strong>Tình huống</strong></td><td><strong>Cách chọn</strong></td></tr>"
                                 + BODY_ROW),
}


@pytest.mark.parametrize("name", HEADER_TABLES)
def test_muc_4_tieu_de_cot_khong_phai_nhan(name):
    table = HEADER_TABLES[name]
    assert errors_of(_before_mistakes("<h3>4.3. Ma trận quyết định</h3>" + table)) == []
    # Bảng đặt sau lỗi cuối, không có tiêu đề riêng: không được tính vào lỗi đó.
    html = _drop_first(page(), '</section><section id="section-5">', table + '</section><section id="section-5">')
    assert errors_of(html) == []


def test_muc_4_bang_theo_doi_trong_chay_thu():
    trace = _table("<tr><th>Bước</th><th>Tình huống</th></tr><tr><td>1</td><td>chưa thấy mã: range(3)</td></tr>")
    html = _drop_first(page(), "rồi dừng sai.</p>", "rồi dừng sai.</p>" + trace)
    assert errors_of(html) == []


@pytest.mark.parametrize("cell", ["th", "td"])
def test_muc_4_bon_phan_chi_nam_trong_bang_bi_bao_thieu(cell):
    html = page()
    start, end = html.index("<p><strong>Tình huống:</strong>"), html.index('<h3 id="sec-4-2">')
    mistake = html[start:end]
    rows = "".join(f"<tr><{cell}><strong>{label}:</strong></{cell}><td>Mô tả.</td></tr>"
                   for label in ("Tình huống", "Chạy thử", "Vì sao", "Cách sửa"))
    code = mistake[mistake.index("<pre>"):mistake.index("</pre>") + len("</pre>")]
    errors = errors_of(html[:start] + _table(rows) + code + html[end:])
    assert len(errors) == 1 and "thiếu Tình huống, Chạy thử, Vì sao, Cách sửa" in errors[0], errors
    assert 'mở đầu đoạn bằng "Vì sao:"' in errors[0] and "nhãn đặt ngoài bảng" in errors[0]


@pytest.mark.parametrize("first_cell", [
    "Tra mã: nhanh", "Tra theo mã (dict)", "Tra mã - nhanh", "Duyệt range(10)", "Đếm len() của danh sách",
])
@pytest.mark.parametrize("header", ["<th>Tình huống</th><th>Nên dùng</th>", "<th>Tình huống</th><th>Cách chọn</th>",
                                    "<td>Tình huống</td><td>Cách chọn</td>"])
def test_muc_4_khung_cuon_boc_bang_khong_phai_nhan(header, first_cell):
    table = _table(f"<thead><tr>{header}</tr></thead><tbody><tr><td>{first_cell}</td><td>Từ điển</td></tr></tbody>")
    assert errors_of(_before_mistakes("<h3>4.3. Ma trận quyết định</h3>" + table)) == []
    html = _drop_first(page(), '</section><section id="section-5">', table + '</section><section id="section-5">')
    assert errors_of(html) == []


@pytest.mark.parametrize("wrapper", [
    "<div><p>Vì sao: xem bảng.</p></div>", "<div><ul><li>Ý một: hai.</li></ul></div>",
])
def test_muc_4_khoi_boc_phan_tu_khoi_khong_phai_nhan(wrapper):
    wrapper = wrapper.replace("<div>", "<div>Tình huống sử dụng: ", 1)
    errors = errors_of(_replace_label("Tình huống", wrapper.replace("Vì sao: ", "")))
    assert len(errors) == 1 and "thiếu Tình huống" in errors[0], errors


def test_muc_4_khung_boc_ca_mot_loi_xet_theo_nhan_ben_trong():
    html = _drop_first(page(), '<h3 id="sec-4-1">', '<div><h3 id="sec-4-1">')
    html = _drop_first(html, '<h3 id="sec-4-2">', '</div><h3 id="sec-4-2">')
    assert errors_of(html) == []
    errors = errors_of(_drop_first(html, "<strong>Vì sao:</strong>", ""))
    assert len(errors) == 1 and "thiếu Vì sao (" in errors[0], errors


@pytest.mark.parametrize("heading", [
    "<h3>Lỗi thường gặp</h3>", "<h3>4.0. Lỗi thường gặp</h3>", "<h3>4.0. Sai lầm thường gặp và cách tránh</h3>",
])
@pytest.mark.parametrize("between", ["", "<p>Hai lỗi hay gặp khi mới học.</p>"])
def test_muc_4_tieu_de_nhom_truoc_cac_h3(heading, between):
    assert errors_of(_before_mistakes(heading + between)) == []


def test_muc_4_tieu_de_nhom_khong_gioi_thieu_loi_nao_van_la_loi():
    html = page()
    start, end = html.index('<h3 id="sec-4-1">'), html.index('<section id="section-5">')
    errors = errors_of(html[:start] + "<h3>Lỗi thường gặp</h3><p>Ý.</p></section>" + html[end:])
    assert len(errors) == 1 and "Mục 4" in errors[0], errors
