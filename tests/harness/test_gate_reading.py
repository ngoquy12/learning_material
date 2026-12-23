"""Cổng bài đọc."""
from __future__ import annotations

import re
from pathlib import Path

from bs4 import BeautifulSoup

from core.harness.gates import GATES
from core.harness.gates.reading import check_reading
from core.harness.options import VerifyOptions

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "harness" / "reading_ok.html"
OPTS = VerifyOptions()


def _put(tmp_path: Path, html: str) -> Path:
    p = tmp_path / "Lesson 01 - Demo" / "Bai doc" / "reading.html"
    p.parent.mkdir(parents=True)
    p.write_text(html, encoding="utf-8")
    return p


def test_registered():
    assert GATES["reading"] is check_reading


def test_good_reading_passes(tmp_path):
    r = check_reading(_put(tmp_path, FIXTURE.read_text(encoding="utf-8")), OPTS)
    assert r.status == "pass", [f.message for f in r.findings if f.severity == "error"]
    assert r.kind == "reading" and 1000 <= r.detail["word_count"] <= 1400


def test_bad_href_and_emoji_fail(tmp_path):
    html = FIXTURE.read_text(encoding="utf-8").replace("</body>", '<a href="#">x</a><p>\u2705</p></body>')
    r = check_reading(_put(tmp_path, html), OPTS)
    assert r.status == "fail"
    msgs = [f.message for f in r.findings if f.severity == "error"]
    assert any('href="#"' in m for m in msgs)
    assert any("emoji" in m.lower() for m in msgs)


def test_empty_fails(tmp_path):
    assert check_reading(_put(tmp_path, ""), OPTS).status == "fail"


def _strip_sim(html: str) -> str:
    # bỏ dấu hiệu mô phỏng ở Mục 3 (tiêu đề + lớp *_sim), giữ phần còn lại
    html = re.sub(r"Mô phỏng tương tác", "Minh họa", html)
    return re.sub(r"\bl\d+[_-]sim\b", "l1_demo", html)


def test_section_24_not_required_when_section3_has_simulator(tmp_path):
    # visual_linter dùng cùng quy tắc với cổng: biến thể mô phỏng ở cuối Mục 3 không bị đòi Mục 2.4.
    r = check_reading(_put(tmp_path, FIXTURE.read_text(encoding="utf-8")), OPTS)
    assert not any("Section 2.4" in f.message for f in r.findings)


def test_section_24_stays_error_without_simulator(tmp_path):
    r = check_reading(_put(tmp_path, _strip_sim(FIXTURE.read_text(encoding="utf-8"))), OPTS)
    assert r.status == "fail"
    assert any("Section 2.4" in f.message and f.severity == "error" for f in r.findings)


def test_simulator_detector_ignores_unrelated_buttons():
    from core.harness.gates.reading import has_section3_simulator

    def sec(inner):
        return f'<section id="section-3">{inner}</section>'

    # tiêu đề mô phỏng nhưng nút không thuộc khối đó (nút sao chép trong <pre>)
    assert not has_section3_simulator(sec(
        '<h3>Mô phỏng tương tác: x</h3><pre><button type="button">Sao chép</button>code</pre>'))
    # nút ngoài cạnh khối chỉ mang lớp sim
    assert not has_section3_simulator(sec(
        '<div class="flip-sim-card">a</div><button type="button">Sao chép</button>'))
    # <pre> có nút sao chép lồng trong phần tử lớp sim
    assert not has_section3_simulator(sec(
        '<div class="l1_sim"><pre><button type="button">Sao chép</button></pre></div>'))
    # nút nằm ở đoạn sau tiêu đề kế tiếp
    assert not has_section3_simulator(sec(
        '<h3>Mô phỏng tương tác: x</h3><p>t</p><h3>Khác</h3><button type="button">Sao chép</button>'))
    # đúng: điều khiển nằm trong khối sim, hoặc ngay sau tiêu đề
    assert has_section3_simulator(sec('<div class="l1_sim"><button type="button">Chạy</button></div>'))
    assert has_section3_simulator(sec(
        '<h3>Mô phỏng tương tác: x</h3><div><button type="button">Chạy</button></div>'))


def test_bracket_tag_inside_code_is_not_error(tmp_path):
    code = "<pre><code class=\"language-javascript\">console.log('[INFO] server started');</code></pre>"
    html = FIXTURE.read_text(encoding="utf-8").replace("</body>", code + "</body>")
    r = check_reading(_put(tmp_path, html), OPTS)
    assert not any("ngoặc vuông" in f.message for f in r.findings), [f.message for f in r.findings]


def test_bracket_tag_in_prose_is_error(tmp_path):
    html = FIXTURE.read_text(encoding="utf-8").replace("</body>", "<p>[NOTE] Ghi chú quan trọng.</p></body>")
    r = check_reading(_put(tmp_path, html), OPTS)
    assert any("ngoặc vuông" in f.message for f in r.findings if f.severity == "error")


def test_ten_mon_lay_tu_thu_muc():
    from pathlib import Path
    from core.harness.gates.reading import course_name_from_path
    p = Path("output/pms/PM_IT103_UI_UX_Design_Standard/Session 02/Lesson 03/Bai doc/reading.html")
    assert course_name_from_path(p) == "PM IT103 UI UX Design Standard"
    assert course_name_from_path(Path("reading.html")) == ""


def test_mon_thiet_ke_khong_bi_doi_khoi_ma():
    from core.course_nature import is_non_code_subject
    assert is_non_code_subject(course_name="PM IT103 UI UX Design Standard", lesson_title="Lesson 03 - Ung dung AI trong viet noi dung")
    assert not is_non_code_subject(course_name="PM IT301 Thuat toan Python", lesson_title="Lesson 03 - Ung dung AI trong viet noi dung")


def test_cong_dung_cong_nghe_ghi_trong_trang(tmp_path):
    """Thư mục môn tên "KS26" không cho biết môn không có mã: cổng từng đòi khối "Mã sai" ở bài UML mà pipeline đã duyệt."""
    from core.renderers.reading_renderer import assemble_reading_html
    from core.harness.gates.reading import page_tech_stack

    page = assemble_reading_html({"problem_html": "<p>x</p>"}, {"tech_stack": "uml", "lesson_title": "Ký hiệu"})
    assert page_tech_stack(page) == "uml"
    assert page_tech_stack('<code class="language-python">x</code>') == "python"  # bài cũ không có thẻ meta

    soup = BeautifulSoup(FIXTURE.read_text(encoding="utf-8"), "html.parser")
    for pre in soup.find(id="section-4").find_all("pre"):
        pre.decompose()
    html = str(soup)
    path = _put(tmp_path, html)
    needs_code = lambda: [f.message for f in check_reading(path, OPTS).findings if f.severity == "error" and "Mã sai" in f.message]
    assert needs_code()
    path.write_text(html.replace("<head>", '<head><meta name="tech-stack" content="uml" />', 1), encoding="utf-8")
    assert not needs_code()


def test_logo_cua_khung_trang_khong_bi_doi_chu_thich():
    """Logo nằm trong mọi bài đọc do khung trang đặt; ảnh minh họa trong bài vẫn phải có chú thích."""
    from core.validators.reading_checks import extra_checks

    assert extra_checks('<header><img src="Logo.png" alt="Rikkei Academy Logo"><span>x</span></header>') == ([], [])
    assert len(extra_checks('<div><img src="logo_scene.png" alt="Ảnh"></div>')[1]) == 1


def test_only_the_frame_logo_is_exempt_from_the_caption_rule():
    from core.validators.reading_checks import extra_checks

    _, warnings = extra_checks('<section><header><img src="so_do.png" alt="Sơ đồ kho"><span>x</span></header></section>')
    assert len(warnings) == 1 and "so_do.png" in warnings[0]


def test_empty_tech_stack_meta_falls_back_to_the_code_blocks():
    from core.harness.gates.reading import page_tech_stack

    code = '<pre><code class="language-python">x = 1</code></pre>'
    assert page_tech_stack(f'<meta name="tech-stack" content=" ">{code}') == "python"
    assert page_tech_stack(f'<meta name="tech-stack" content="uml">{code}') == "uml"
