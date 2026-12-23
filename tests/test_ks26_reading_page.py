"""Trang bài đọc KS26 do pipeline dựng: khối định hướng, thẻ tóm tắt mở hộp thoại, "Học cùng AI", hệ thiết kế."""
import contextlib
import html as html_lib
import importlib.util
import io
import json
import re
from pathlib import Path

import pytest
from bs4 import BeautifulSoup

from agents.creators import reading_creator
from core import reading_budget as rb
from core.harness.gates.reading import check_reading
from core.harness.options import VerifyOptions
from core.reading_html_sanitizer import sanitize_reading_html
from core.renderers.reading.ks26_blocks import render_example_cards, render_learn_with_ai, render_orientation
from core.renderers.reading.ks26_design import DesignError, apply_ks26_design, eyebrow_text
from core.renderers.reading_markdown import convert_html_to_markdown
from core.renderers.reading_renderer import ReadingTemplateRenderer, assemble_reading_html
from core.scope_gate import audit_artifact_scope
from core.validators.reading_validator import validate_reading_material

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "goi_ky_nang_hoc_lieu" / "skills" / "reading_generator"
EYEBROW = "IT301 · Session 01 · Lesson 02 · Bài đọc"

SENTENCE = "Nhân viên kho đọc từng mã đơn trong danh sách rồi ghi lại số bước đã đi qua để đối chiếu cuối ngày. "
PARTS = [
    {"title": "Môn học này học gì", "summary": "Bốn chặng từ biến tới sản phẩm cuối môn.",
     "html": '<div class="overflow-x-auto"><table><tr><th>Chặng</th><th>Nội dung</th></tr>'
             '<tr><td>1</td><td>Biến và vòng lặp</td></tr><tr><td>2</td><td>Hàm đệ quy</td></tr></table></div>'},
    {"title": "Học xong bạn làm được gì", "summary": "Tự viết và kiểm tra chương trình tra cứu đơn hàng.",
     "html": "<ul><li>Đọc và sửa mã do người khác viết.</li><li>Viết sản phẩm cuối môn.</li></ul>"},
    {"title": "Lợi ích cho bạn", "summary": "Nền cho các môn sau và cho phỏng vấn.",
     "html": f"<p>{SENTENCE * 3}</p>"},
]
LEARN = {"prompt": "Hãy hỏi tôi ba câu về vòng lặp, chỉ nhận xét câu trả lời, không đưa lời giải.",
         "verify": "So câu trả lời của AI với kết quả chạy ví dụ 3.1."}
SUMMARIES = [f"Áp dụng mục 2.{n}: tra cứu đơn hàng ở mức {n}." for n in (1, 2, 3)]
CODE = {
    "Python": "total = 0\nfor price in [10, 20]:\n    total += price\nprint(total)",
    "JavaScript": "let total = 0;\nfor (const price of [10, 20]) {\n  total += price;\n}\nconsole.log(total);",
    "Java": "int total = 0;\nfor (int price : prices) {\n    total += price;\n}\nSystem.out.println(total);",
    "UML": "Feature: Tra đơn hàng\n  Scenario: Mã đơn có trong kho\n    Given danh sách có 5 đơn\n    Then trả về tên khách",
}
LANG = {"Python": "python", "JavaScript": "javascript", "Java": "java", "UML": "gherkin"}


def answer(stack: str) -> dict:
    """Câu trả lời giả đúng dạng prompt yêu cầu, độ dài cỡ KS26."""
    non_code = stack == "UML"
    # Công nghệ không có mã riêng ở trên: bài kiểm tra tự đưa mã của mình vào.
    code = f'<pre><code class="language-{LANG.get(stack, "javascript")}">{CODE.get(stack, CODE["JavaScript"])}</code></pre>'
    para = f'<p class="text-slate-600 mb-4 leading-relaxed">{SENTENCE * 4}</p>'
    if non_code:
        code += '<pre class="mermaid">graph TD\nA[Nhận mã] --> B[Tra danh sách]</pre>'
    mistake = (
        '<h3 id="sec-4-3">4.3. Lỗi bỏ sót đơn cuối</h3><p><strong>Tình huống:</strong> nhân viên tra đơn cuối ngày.</p>'
        + ("" if non_code else code)
        + "<p><strong>Chạy thử:</strong> danh sách 5 đơn, dừng ở đơn thứ 4.</p><p><strong>Vì sao:</strong> vi phạm mục 2.1.</p>"
          "<p><strong>Cách sửa:</strong> xét đủ danh sách như mục 2.1.</p>")
    return {
        "section1_title": "Tra cứu đơn hàng cuối ngày", "section2_title": "Duyệt danh sách",
        "problem_html": para * 2,
        "knowledge_html": "".join(f'<h3 id="sec-2-{n}">2.{n}. Ý chính số {n}</h3>{para}{code}' for n in (1, 2, 3)),
        "interactive_visualizer": {"is_applicable": False} if non_code else {
            "is_applicable": True, "title": "2.4. Mô phỏng cơ chế vận hành từng bước", "explanation": "Theo dõi biến total.",
            "code_lines": ["total = 0", "total += 10"], "variables": [{"name": "total", "label": "Tổng"}],
            "steps": [{"line": 1, "ram": {"total": "0"}, "log": "Khởi tạo"}, {"line": 2, "ram": {"total": "10"}, "log": "Cộng"}]},
        "example_html": "".join(
            f'<h3 id="sec-3-{n}">3.{n}. Tra đơn mức {n}</h3><p>Áp dụng mục 2.{n}: tra một mã đơn.</p>'
            '<div class="p-4 rounded-xl border border-sky-200 bg-sky-50/60 my-4"><p>Yêu cầu bài toán: tìm mã đơn.</p></div>'
            f"{para}{code}" for n in (1, 2, 3)),
        "notes_html": f'<h3 id="sec-4-1">4.1. Kiến thức trọng tâm</h3>{para}' + mistake,
        "references": [{"title": "Tài liệu chính thức", "url": "https://docs.python.org/3/"}],
        "self_test_questions": [
            {"question": f"Danh sách {n} đơn, tra mã cuối thì đi qua bao nhiêu đơn?",
             "options": ["A. 1", f"B. {n}", "C. 0", "D. 2"], "correct_idx": "B", "explanation": "Xét đủ danh sách."}
            for n in (5, 8)],
        "learn_with_ai": LEARN, "example_summaries": SUMMARIES, "orientation_parts": PARTS,
    }


@pytest.fixture
def build(monkeypatch, tmp_path):
    """Trang thật: prompt, bộ dựng và bước dọn HTML của html_writer_agent; chỉ mô hình và ảnh là giả."""
    def run(stack="Python", first=False, change=None, **state):
        data = answer(stack) | (change or {})
        monkeypatch.setattr(reading_creator, "call_llm", lambda *a, **k: json.dumps(data, ensure_ascii=False))
        monkeypatch.setattr("agents.creator_agents.get_lesson_dir", lambda s: tmp_path)
        monkeypatch.setattr("agents.creators.common_utils.generate_image_api", lambda *a, **k: False)
        base = {"session_id": "Session 01", "lesson_id": "Lesson 02", "session_kind": "THEORY",
                "course_dir_name": "pms/PM_IT301_Mon_hoc", "is_first_lesson": first}
        with contextlib.redirect_stdout(io.StringIO()):
            page = reading_creator.generate_reading_html(
                session_id="Session 01", lesson_id="Lesson 02", lesson_title="Duyệt danh sách đơn hàng", lesson_details="Duyệt",
                expected_output="", tech_stack=stack, state=base | state)
        return sanitize_reading_html(page)[0]
    return run


def soup_of(html: str) -> BeautifulSoup:
    return BeautifulSoup(html, "html.parser")


def ids_of(soup) -> list:
    return [tag["id"] for tag in soup.find_all(id=True)]


# ---------- hệ thiết kế ----------

@pytest.fixture(scope="module")
def template_page() -> str:
    return ReadingTemplateRenderer().render({"lesson_title": "Bài", "lesson_clean_title": "Bài", "section_titles": {},
                                             "engine_type": "pyodide", "hljs_languages": ["python"]})


@pytest.mark.parametrize("piece", ["fonts", "tailwind", "highlight_css", "eyebrow", "style"])
def test_each_replacement_hits_project_template(template_page, piece):
    page = apply_ks26_design(template_page, EYEBROW)
    soup = soup_of(page)
    if piece == "fonts":
        assert "Space+Grotesk" in page and "family=Montserrat" not in page
        assert len(soup.select('link[href*="fonts.googleapis.com/css2"]')) == 1
    elif piece == "tailwind":
        assert page.count("tailwind.config") == 1 and "#fbf8f7" in page and 'montserrat: ["Space Grotesk"' in page
    elif piece == "highlight_css":
        assert "highlight.js" in template_page and not soup.select('link[href*="highlight.js"]')
        assert soup.select('script[src*="highlight.min.js"]')
    elif piece == "eyebrow":
        assert soup.select_one(".ks-eyebrow").get_text() == EYEBROW
        assert soup.select_one(".ks-eyebrow").find_next_sibling().name == "h1"
    else:
        assert len(soup.select("head style#ks26-design")) == 1 and "--ks-red" in page


def test_apply_twice_is_identical(template_page):
    once = apply_ks26_design(template_page, EYEBROW)
    assert apply_ks26_design(once, EYEBROW) == once


@pytest.mark.parametrize("name, pattern", [
    ("tailwind", r"<script>\s*tailwind\.config.*?</script>"),
    ("phông", r"<link\s+href=\"https://fonts\.googleapis\.com/css2.*?>"),
    ("nhãn", r"<h1.*?</h1>"),
    ("head", r"</head>"),
])
def test_missing_anchor_raises(template_page, name, pattern):
    broken = re.sub(pattern, "", template_page, count=1, flags=re.S)
    assert broken != template_page
    with pytest.raises(DesignError, match=name):
        apply_ks26_design(broken, EYEBROW)


def test_eyebrow_text():
    assert eyebrow_text("PM IT301 CTDL GT I", "Session 01", "Lesson 02") == EYEBROW
    assert eyebrow_text("PM Python co ban", "Session 3", "Lesson 11") == "Python co ban · Session 03 · Lesson 11 · Bài đọc"
    assert eyebrow_text("", "", "") == "Bài đọc"


def test_eyebrow_is_escaped(template_page):
    page = apply_ks26_design(template_page, "C & <b>C++</b> · Bài đọc")
    assert soup_of(page).select_one(".ks-eyebrow").get_text() == "C & <b>C++</b> · Bài đọc"
    assert apply_ks26_design(page, "C & <b>C++</b> · Bài đọc") == page


def test_css_va_js_hop_thoai_co_trong_trang(template_page):
    """Khung hộp thoại của mẫu trang giữ đúng bộ quy tắc trong reference/ks26_page.css."""
    css = (SKILL / "reference" / "ks26_page.css").read_text(encoding="utf-8")
    rules = [line for line in css.splitlines() if "ks-card" in line or "ks-modal" in line]
    flat = re.sub(r"\s+", "", template_page)
    assert len(rules) >= 8
    for rule in rules:
        assert re.sub(r"\s+", "", rule) in flat, rule
    for name in ("openModal", "closeModal", "switchModal"):
        assert f"function {name}(" in template_page


# ---------- trang của lesson đầu môn và lesson khác ----------

def test_first_lesson_page(build):
    soup = soup_of(build(first=True))
    order = [s["id"] for s in soup.select("article section")]
    assert order == ["course-orientation"] + [f"section-{n}" for n in range(1, 6)]
    block = soup.select_one("#course-orientation")
    assert len(block.select("button.ks-card")) == len(block.select("dialog.ks-modal")) == len(block.find_all("h3")) == 3
    assert [h.get_text() for h in block.find_all("h3")] == [p["title"] for p in PARTS]
    for card, part in zip(block.select("button.ks-card"), PARTS):
        assert part["title"] in card.get_text() and part["summary"] in card.get_text()
    assert len(soup.select('a[href="#course-orientation"]')) == 2  # mục lục bên trái và mục lục di động
    assert soup.select_one(".ks-eyebrow").get_text() == "IT301 · Session 01 · Lesson 02 · Bài đọc"


def test_other_lesson_has_no_orientation(build):
    page = build()
    assert "course-orientation" not in {t for t in ids_of(soup_of(page))}
    assert 'href="#course-orientation"' not in page


def test_example_cards_replace_section_3(build):
    sec = soup_of(build()).select_one("#section-3")
    cards, dialogs = sec.select("button.ks-card"), sec.select("dialog.ks-modal")
    assert len(cards) == len(dialogs) == 3
    for n, (card, dialog) in enumerate(zip(cards, dialogs), 1):
        assert card["id"] == f"sec-3-{n}" and SUMMARIES[n - 1] in card.get_text()
        assert dialog.find("h3").get_text() == f"3.{n}. Tra đơn mức {n}"
        assert dialog.select_one(".ks-modal-body code[contenteditable]")
        assert dialog.select_one(".ks-modal-head h3")["id"] == dialog["aria-labelledby"]
    assert not [h for h in sec.find_all("h3") if not h.find_parent("dialog")]


def test_every_card_opens_existing_dialog(build):
    page = build(first=True)
    soup = soup_of(page)
    ids = ids_of(soup)
    assert len(ids) == len(set(ids)), sorted({i for i in ids if ids.count(i) > 1})
    handlers = " ".join(t["onclick"] for t in soup.find_all(onclick=True))
    targets = re.findall(r"(?:openModal|closeModal|switchModal)\(([^)]*)\)", handlers)
    dialog_ids = {d["id"] for d in soup.find_all("dialog")}
    assert targets and all(set(re.findall(r"'([^']+)'", t)) <= dialog_ids for t in targets)
    assert {re.findall(r"openModal\('([^']+)'", c["onclick"])[0] for c in soup.select(".ks-card")} == dialog_ids
    for call in re.findall(r"runPythonCode\(([^)]*)\)", handlers):
        assert set(re.findall(r"'([^']+)'", call)) <= set(ids)
    assert not soup.select("button:not([type])")


def test_learn_with_ai_before_selftest_and_two_questions(build):
    page = build()
    soup = soup_of(page)
    box = soup.select_one("#section-5 aside#learn-with-ai")
    assert [li.get_text().split(":")[0] for li in box.select("ul > li")] == ["Câu lệnh mẫu", "Kiểm chứng"]
    assert LEARN["prompt"] in box.get_text() and LEARN["verify"] in box.get_text()
    assert page.index('id="learn-with-ai"') < page.index('id="selftest-section"')
    assert len(soup.select(".selftest-question")) == 2


def test_buoi_dinh_huong_khai_bao_giu_trang_nam_muc(build):
    soup = soup_of(build(first=True, session_kind="ORIENTATION"))
    assert not soup.select("#course-orientation, .ks-card, dialog")
    assert len(soup.select('article section[id^="section-"]')) == 5
    assert len(soup.select("#section-3 h3")) == 3


# ---------- trường thiếu hoặc hỏng ----------

@pytest.mark.parametrize("bad", [None, "chuỗi", 3, [], {}, ["chuỗi", None, 3], [{"title": None, "html": []}],
                                 {"prompt": None, "verify": ["x"]}])
def test_truong_hong_khong_lam_hong_trang(bad):
    payload = {"sec1_html": "<p>a</p>", "sec2_html": "<p>b</p>", "sec4_html": "<p>d</p>",
               "sec3_html": "".join(f"<h3>3.{n}. Ví dụ</h3><p>Áp dụng mục 2.{n}: ý {n}.</p>" for n in (1, 2, 3)),
               "orientation_parts": bad, "learn_with_ai": bad, "example_summaries": bad}
    soup = soup_of(assemble_reading_html(payload, {"tech_stack": "Python", "lesson_title": "Bài"}))
    assert not soup.select("#course-orientation, #learn-with-ai")
    cards = soup.select(".ks-card")
    assert len(cards) == len(soup.select("dialog")) == 3
    # Thiếu câu tóm tắt: lấy câu "Áp dụng mục 2.x" của chính ví dụ, không để thẻ trống.
    assert "Áp dụng mục 2.2: ý 2." in cards[1].get_text()


def test_dinh_huong_bo_phan_rong():
    parts = [PARTS[0], {"title": "Rỗng", "summary": "x", "html": "<p> </p>"}, {"title": "", "html": "<p>x</p>"}]
    block = soup_of(render_orientation(parts))
    assert len(block.select(".ks-card")) == len(block.select("dialog")) == 1
    assert render_orientation([]) == "" and render_orientation(parts[1:]) == ""


def test_dinh_huong_lam_sach_noi_dung():
    part = {"title": "Dùng <for> & 'if'", "summary": "So sánh a < b & `c`",
            "html": '<h3 id="section-1">Tiêu đề thừa</h3><p id="x">Lệnh <code>for</code> chạy.</p></div></section><p>Hết'}
    block = soup_of(render_orientation([part]))
    assert len(block.find_all("section")) == len(block.find_all("h3")) == len(block.find_all("dialog")) == 1
    assert block.h3.get_text() == part["title"] and "a < b & c" in block.select_one(".ks-card").get_text()
    assert not block.find_all("code") and "section-1" not in ids_of(block)
    body = block.select_one(".ks-modal-body").get_text(" ")
    assert "Tiêu đề thừa" in body and "Lệnh for chạy." in body and "Hết" in body


def test_hoc_cung_ai_thoat_ky_tu_va_bo_y_rong():
    box = soup_of(render_learn_with_ai({"prompt": "Vì sao `a < b`?\n\nTrả lời <ngắn>.", "verify": " "}))
    assert len(box.find_all("li")) == 1 and "Vì sao a < b? Trả lời <ngắn>." in box.li.get_text()
    assert render_learn_with_ai({}) == render_learn_with_ai({"prompt": "", "verify": None}) == ""


# ---------- tách ví dụ ----------

def test_it_hon_3_vi_du_giu_nguyen_van():
    html = "<h3>3.1. A</h3><p>x &amp; y</p><h3>3.2. B</h3><br>"
    assert render_example_cards(html, SUMMARIES) == html
    assert render_example_cards("", []) == ""


@pytest.mark.parametrize("wrap", [
    "{0}", '<div class="space-y-4">{0}</div>',
], ids=["phang", "boc_ngoai"])
def test_tach_vi_du_giu_du_noi_dung(wrap):
    inner = "<p>Mở đầu.</p>" + "".join(
        f"<h3>3.{n}. Tên {n}</h3><p>Ý {n}.</p><h3>Ghi chú {n}</h3><p>Phụ {n}.</p>" for n in (1, 2, 3))
    soup = soup_of(render_example_cards(wrap.format(inner), []))
    assert soup.find("p").get_text() == "Mở đầu."
    bodies = [d.select_one(".ks-modal-body").get_text(" ") for d in soup.find_all("dialog")]
    assert [f"Ý {n}." in b and f"Phụ {n}." in b for n, b in enumerate(bodies, 1)] == [True] * 3


def test_tach_vi_du_boc_tung_the():
    html = "".join(f'<div class="vd" id="sec-3-{n}"><h3 id="a-{n}">3.{n}. Tên</h3><p>Ý {n}.</p></div>' for n in (1, 2, 3))
    soup = soup_of(render_example_cards(html, []))
    assert len(soup.find_all("dialog")) == 3
    ids = ids_of(soup)
    assert len(ids) == len(set(ids))


def test_vi_du_thieu_so_va_the_dong_thua():
    html = "".join(f"<h3>Ví dụ '{n}' <b>đậm</b></h3><p>Ý {n}.</div></p>" for n in ("a", "b", "c"))
    soup = soup_of(render_example_cards(html, ["", "x"]))
    dialogs = soup.find_all("dialog")
    assert [d.select_one(".ks-modal-foot") is not None for d in dialogs] == [True] * 3
    assert dialogs[0].h3.get_text() == "Ví dụ 'a' đậm"
    assert all(re.fullmatch(r"openModal\('[a-z0-9-]+'\)", c["onclick"]) for c in soup.select(".ks-card"))


# ---------- đo, Markdown, bộ kiểm ----------

def test_bo_do_bo_khung_hop_thoai(build):
    """Mọi phần khung của hộp thoại khớp bộ chọn của measure_html; chữ trên thẻ và trong hộp thoại vẫn được đếm."""
    page = build(first=True)
    base = rb.measure_html(page)
    soup = soup_of(page)
    for tag in soup.select(".ks-modal-head, .ks-modal-foot"):
        tag.decompose()
    assert rb.measure_html(str(soup)).words == base.words
    assert base.sandboxes == rb.MAX_SANDBOXES and base.has_simulator
    for tag in soup.select(".ks-card"):
        tag.decompose()
    assert rb.measure_html(str(soup)).words < base.words


def test_markdown_roundtrip(build, tmp_path):
    html = build(first=True)
    path = tmp_path / "reading.html"
    path.write_text(html, encoding="utf-8")
    md = convert_html_to_markdown(str(path), default_lang="python")
    assert "## Định hướng môn học" in md and md.index("## Định hướng") < md.index("## 1.")
    assert re.findall(r"^### (3\.\d)", md, re.M) == ["3.1", "3.2", "3.3"]
    for title in [p["title"] for p in PARTS] + ["Tra đơn mức 2"]:
        assert md.count(title) == 1, title
    assert all(md.count(s) == 1 for s in SUMMARIES)
    assert "Xem ví dụ" not in md and "Đóng và đọc tiếp" not in md and "Bấm vào" not in md
    assert "Học cùng AI" in md and "Hàm đệ quy" in md and md.count("```python") >= 6
    words = rb.measure_markdown(md).words
    assert abs(rb.measure_html(html).words - words) / words <= 0.10


@pytest.mark.parametrize("first", [False, True])
@pytest.mark.parametrize("stack", ["Python", "JavaScript", "UML"])
def test_rendered_page_passes_validator_and_gate(build, tmp_path, stack, first):
    html = build(stack, first=first)
    _, errors = validate_reading_material(html, {
        "tech_stack": stack, "lesson_title": "Duyệt danh sách đơn hàng", "is_first_lesson": first,
        "enforce_word_budget": True, "enforce_code_style": True})
    assert errors == []
    course = "PM_UML" if stack == "UML" else "PM_Lap_trinh"
    path = tmp_path / course / "Session 01 - Loops" / "Lesson 02 - Lists" / "reading" / "reading.html"
    path.parent.mkdir(parents=True)
    path.write_text(html, encoding="utf-8")
    assert [f.message for f in check_reading(path, VerifyOptions()).findings if f.severity == "error"] == []


def test_mermaid_trong_hop_thoai_ve_khi_mo(build):
    """Mermaid đo chữ khi vẽ nên không vẽ được trong hộp thoại đang đóng: chỉ vẽ khi hộp thoại mở."""
    page = build("UML")
    assert soup_of(page).select("dialog .mermaid")
    assert "dialog:not([open])" in page and "renderMermaid(" in page


# ---------- khối mã tĩnh ----------

@pytest.mark.parametrize("stack, language", [("Python", "python"), ("Java", "java")])
def test_the_ma_tinh_giu_nhan_va_khong_long_khung(build, stack, language):
    code = f'<pre><code class="language-{language}">total = 0;</code></pre>'
    page = build(stack, change={"knowledge_html": "".join(f"<h3>2.{n}. Ý</h3>{code}" for n in (1, 2, 3))})
    cards = soup_of(page).select("#section-2 pre > code.hljs")
    assert len(cards) == 3 and "Đặc tả cấu trúc nghiệp vụ" not in page
    for node in cards:
        box = node.parent.parent
        assert "rounded-xl" in box["class"] and f"Cú pháp mẫu {stack}" in box.find("div").get_text()


def test_khoi_ket_qua_co_nhan_ket_qua(build):
    output = '<p>Kết quả:</p><pre><code class="language-text">30</code></pre>'
    page = build("Java", change={"knowledge_html": answer("Java")["knowledge_html"] + output})
    box = soup_of(page).select("#section-2 pre")[-1].parent
    assert "Kết quả in ra" in box.get_text() and "Đặc tả" not in page


def test_hop_dac_ta_dat_pre_ngay_trong_khung(build):
    box = soup_of(build("UML")).select_one("#section-2 pre > code.hljs").parent.parent
    assert "rounded-xl" in box["class"] and "Gherkin" in box.find("div").get_text()


# ---------- phạm vi kiến thức ----------

SCOPE = {"forbidden_scope": ["đệ quy"], "technology_stack": "Python", "is_first_lesson": True}


def test_pham_vi_bo_qua_khoi_dinh_huong_cua_lesson_dau(build):
    page = build(first=True)
    assert audit_artifact_scope(page, SCOPE, "html").violations == []
    # Lesson khác, hoặc từ nằm ngoài khối định hướng: vẫn bị bắt.
    assert audit_artifact_scope(page, SCOPE | {"is_first_lesson": False}, "html").violations == ["đệ quy"]
    outside = build(first=True, change={"problem_html": "<p>Bài này dùng đệ quy.</p>"})
    assert audit_artifact_scope(outside, SCOPE, "html").violations == ["đệ quy"]


def test_pham_vi_khoi_dinh_huong_van_chiu_kiem_khac(build):
    """Chỉ phần từ khóa của buổi sau được miễn: framework cấm và bối cảnh nghiệp vụ vẫn xét cả trang."""
    parts = [PARTS[0] | {"html": "<p>Cuối môn dùng django.</p>"}, *PARTS[1:]]
    page = build(first=True, change={"orientation_parts": parts})
    assert audit_artifact_scope(page, SCOPE, "html").violations == ["django (framework nâng cao của PYTHON)"]


def test_pham_vi_khong_bat_chu_trong_css_thiet_ke(build):
    assert "hộp thoại" in build()
    state = SCOPE | {"forbidden_scope": ["hộp thoại"], "is_first_lesson": False}
    assert audit_artifact_scope(build(), state, "html").violations == []


@pytest.mark.parametrize("checker, extra", [
    ("check_knowledge_scope_violations", {"future_lessons": [{"title": "Recursion", "details": ""}]}),
    ("check_forbidden_keywords", {"forbidden_scope": ["recursion"]}),
])
def test_bo_soat_bo_qua_khoi_dinh_huong_cua_lesson_dau(build, monkeypatch, checker, extra):
    from agents import reviewer_agents

    monkeypatch.setenv("GEMINI_API_KEY", "test")
    monkeypatch.setattr(reviewer_agents, "call_llm", lambda *a, **k: '{"status": "APPROVED", "feedback": ""}')
    parts = [PARTS[0] | {"html": "<p>Chặng 2: recursion.</p>"}, *PARTS[1:]]

    def review(html, first=True):
        with contextlib.redirect_stdout(io.StringIO()):
            return reviewer_agents.html_ux_reviewer({
                "session_id": "Session 01", "lesson_id": "Lesson 02", "tech_stack": "Python", "session_kind": "THEORY",
                "is_first_lesson": first, "lesson_title": "Duyệt danh sách", "html_content": html,
                "core_ssot": {"session_title": "Duyệt danh sách"}, **extra})

    page = build(first=True, change={"orientation_parts": parts})
    assert review(page)["status"] == "APPROVED", review(page)
    outside = answer("Python")["problem_html"] + "<p>Bài này dùng recursion.</p>"
    rejected = review(build(first=True, change={"problem_html": outside}))
    assert rejected["status"] == "REJECTED" and "recursion" in rejected["feedback"].lower()


# ---------- skill ----------

def _skill_script(name: str):
    spec = importlib.util.spec_from_file_location(f"_ks26_{name}", SKILL / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_trang_cua_skill_co_id_khoi_ks26(tmp_path):
    folder = tmp_path / "reading"
    folder.mkdir()
    (folder / "reading.md").write_text(
        "# Bài\n\n## Định hướng môn học\n<!-- layout=cards -->\n"
        + "".join(f"### Phần {n}\nTóm tắt: ý {n}.\n\nNội dung {n}.\n\n" for n in (1, 2, 3))
        + "## 5. Tự kiểm tra\n\n**Học cùng AI (mức AI-1)**\n- Câu lệnh mẫu: hỏi tôi.\n- Kiểm chứng: chạy lại.\n\n"
          "**Câu 1.** Hỏi?\n- A. x\n- B. y\n", encoding="utf-8")
    page = _skill_script("md_to_reading_html").Builder(folder).build().read_text(encoding="utf-8")
    soup = soup_of(page)
    assert len(soup.select("#learn-with-ai")) == len(soup.select("#course-orientation")) == 1
    assert len(soup.select("#section-5 #learn-with-ai li")) == 2
    apply = _skill_script("apply_design").apply
    assert apply(page) == page


def test_mau_tham_chieu_qua_bo_kiem():
    html = (ROOT / "docs" / "ks26" / "mau" / "reading_ks26.html").read_text(encoding="utf-8")
    _, errors = validate_reading_material(html, {
        "tech_stack": "python", "lesson_title": "Giới thiệu môn học", "is_first_lesson": True, "enforce_word_budget": True,
        "enforce_ks26": True, "enforce_code_style": True, "enforce_extra_checks": False})
    assert errors == []


# ---------- chữ của bài học không làm hỏng bước áp thiết kế ----------

LESSON_SNIPPETS = {
    "tailwind": "<p>Mở tệp <code>tailwind.config.js</code>.</p><pre><code class=\"language-html\">&lt;script&gt;tailwind.config = {}&lt;/script&gt;</code></pre>",
    "font": '<pre><code class="language-html">&lt;link href="https://fonts.googleapis.com/css2?family=Montserrat:wght@700" rel="stylesheet" /&gt;</code></pre>',
}


@pytest.mark.parametrize("name", list(LESSON_SNIPPETS))
def test_chu_trong_bai_khong_lam_hong_buoc_ap_thiet_ke(build, name):
    base = answer("JavaScript")["knowledge_html"]
    soup = soup_of(build("HTML/CSS Tailwind", change={"knowledge_html": base + LESSON_SNIPPETS[name]}))
    text = soup.select_one("#section-2").get_text()
    assert ("tailwind.config = {}" if name == "tailwind" else "family=Montserrat:wght@700") in text


def test_ap_thiet_ke_khong_doi_chu_trong_script_cua_bai(template_page):
    """Lời giải câu hỏi nằm nguyên văn trong script nên có thể chứa thẻ HTML thật."""
    lesson = ('<script>const explanations = {"1": "<link rel=\\"stylesheet\\" href=\\"x\\"> '
              '<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/styles/github.min.css" /> '
              '<style id="ks26-design">a</style><div class="ks-eyebrow">b</div> tailwind.config family=Montserrat"};</script>')
    page = apply_ks26_design(template_page.replace("</body>", lesson + "</body>"), EYEBROW)
    assert lesson in page and apply_ks26_design(page, EYEBROW) == page


@pytest.mark.parametrize("course, label", [("PM HTML5 va CSS3", "HTML5 va CSS3"), ("PM JavaScript ES6", "JavaScript ES6"), ("PM IT-301 Web", "IT-301")])
def test_ma_mon_co_ba_chu_so(course, label):
    assert eyebrow_text(course, "", "") == f"{label} · Bài đọc"


# ---------- phạm vi: chữ người học thấy ngoài thân bài ----------

@pytest.mark.parametrize("explanation", ["Dùng đệ quy để duyệt.", "Đúng.\nĐệ quy là đáp án."])
def test_pham_vi_xet_loi_giai_tu_kiem_tra(build, explanation):
    questions = [q | {"explanation": explanation} for q in answer("Python")["self_test_questions"]]
    page = build(change={"self_test_questions": questions})
    assert audit_artifact_scope(page, SCOPE | {"is_first_lesson": False}, "html").violations == ["đệ quy"]


def test_pham_vi_xet_mo_phong_va_chu_thay_anh():
    for page in ('<script>window.vizSteps = [{"log": "a\\nđệ quy"}];</script>', '<img src="a.png" alt="Sơ đồ đệ quy" />'):
        assert audit_artifact_scope(page, SCOPE, "html").violations == ["đệ quy"], page
    assert audit_artifact_scope("<script>function badge() { const recursion = 1; }</script>",
                                SCOPE | {"forbidden_scope": ["recursion", "badge"]}, "html").violations == []


# ---------- dấu Markdown trong tiêu đề và tóm tắt ----------

def test_dau_sao_cua_ma_khong_bi_xoa():
    title = "3.1. Dùng **kwargs và 2 ** 3"
    html = f"<h3>{title}</h3><p>a</p><h3>3.2. B</h3><p>b</p><h3>3.3. C</h3><p>c</p>"
    summaries = ["Áp dụng mục 2.1: *args và **kwargs, 2 ** 3", "Mục **2.2** và `a**b**c`", "Lệnh `x`"]
    soup = soup_of(render_example_cards(html, summaries))
    assert soup.find("h3").get_text() == title
    assert [s.get_text() for s in soup.select(".ks-card-summary")] == [summaries[0], "Mục 2.2 và a**b**c", "Lệnh x"]
    box = soup_of(render_learn_with_ai({"prompt": "Giải thích **kwargs và 2 ** 3", "verify": "**Chạy** lại"}))
    assert "Giải thích **kwargs và 2 ** 3" in box.get_text() and "Chạy lại" in box.get_text()


def test_tieu_de_va_van_xuoi_giu_dau_sao_qua_ca_quy_trinh(build):
    html = answer("Python")["example_html"].replace("Tra đơn mức 1", "Dùng **kwargs và 2 ** 3")
    assert "Dùng **kwargs và 2 ** 3" in soup_of(build(change={"example_html": html})).select_one("#section-3 dialog h3").get_text()


# ---------- mã nguồn không bị thay đổi ----------

EXACT_CODE = {
    "js_template": ("JavaScript", "javascript", "const n = 3;\nconsole.log(`Cần đặt ${n} kệ`);"),
    "js_nhieu_dong": ("JavaScript", "javascript", "const n = 1;\nconst text = `Dòng một\n    dòng hai ${n}\n> dòng ba`;\nconsole.log(text);"),
    "js_sao": ("JavaScript", "javascript", "const a = 2 ** 3 ** 1;\n/* *nhấn* **đậm** _nghiêng_ */\nconsole.log(a * a * a);"),
    "py_backtick": ("Python", "python", "# Gọi `print` để in, vô cùng ngắn\ntext = \"`a` và `b`\"\nprint(\"Lần lặp\", text, 2 ** 3 ** 1)"),
    "py_can_cot": ("Python", "python", "data = {\n    \"a\":     1,  # số    đầu\n    \"bb\": 2,\n}\n\n\n\nprint(data, \"Tuyệt vời, bẫy lỗi\")"),
    "sql_ten": ("SQL", "sql", "SELECT `order id`, `total`\nFROM `orders`\nWHERE `total` > 5;"),
    "shell": ("Bash", "bash", "files=`ls *.txt`\necho \"Có `date` và $(pwd)\" | sort\n> out.txt"),
}


@pytest.mark.parametrize("name", list(EXACT_CODE))
def test_ma_nguon_giu_nguyen_tung_ky_tu(build, tmp_path, name):
    stack, lang, source = EXACT_CODE[name]
    block = f'<pre><code class="language-{lang}">{html_lib.escape(source)}</code></pre>'
    example = "".join(f"<h3>3.{n}. Ví dụ</h3><p>Áp dụng mục 2.{n}: ý.</p>{block}" for n in (1, 2, 3))
    page = build(stack, change={"knowledge_html": f"<h3>2.1. Ý</h3><p>Mã:</p>{block}", "example_html": example})
    soup = soup_of(page)
    codes = soup.select("#section-2 pre code") + soup.select("#section-3 pre code")
    assert len(codes) == 4 and [c.get_text() for c in codes] == [source] * 4
    runnable = soup.select("#section-3 code[data-original]")
    assert len(runnable) == (3 if stack in ("Python", "JavaScript") else 0)
    assert all(c["data-original"] == source for c in runnable)
    path = tmp_path / "reading.html"
    path.write_text(page, encoding="utf-8")
    assert convert_html_to_markdown(str(path), default_lang=lang).count(f"\n{source}\n```") == 4


def test_ma_trong_van_xuoi_va_khoi_rao_markdown(build):
    from core.renderers.reading import ensure_html

    assert soup_of(ensure_html("<p>Viết <code>`a ${b}`</code> và <code>2 ** 3 ** 1</code>.</p>")).get_text() == "Viết `a ${b}` và 2 ** 3 ** 1."
    source = "for i in x:\n    print(`i`)\n\n- không phải danh sách\n"
    code = soup_of(ensure_html(f"Mở đầu\n\n```python\n{source}```\n\nKết")).find_all("code")
    assert [c.get_text() for c in code] == [source.rstrip("\n")]


def test_mo_phong_giu_thut_dau_dong(build):
    lines = ["for price in prices:", "    total += price", '    print("vô cùng", price > 5, `x`)']
    viz = answer("Python")["interactive_visualizer"] | {"code_lines": lines}
    page = build(change={"interactive_visualizer": viz})
    # Đọc chuỗi HTML gốc: BeautifulSoup gộp khoảng trắng đứng riêng ngoài <pre>.
    shown = re.findall(r'<span class="viz-code-text ([^"]*)">(.*?)</span>\s*</div>', page, flags=re.S)
    assert [html_lib.unescape(re.sub(r"<[^>]+>", "", body)) for _, body in shown] == lines
    assert all("whitespace-pre" in cls.split() for cls, _ in shown)
    soup = soup_of(page)
    assert not soup.select('[id^="viz-line-"] .truncate, [id^="viz-line-"] .min-w-0')
    assert "overflow-x-auto" in soup.select_one("#viz-code-display")["class"]


# ---------- nhãn khối mã, id, khối định hướng, dấu đầu dòng ----------

def test_ma_that_mang_nhan_plaintext_van_la_ma_trong_markdown(build, tmp_path):
    source = 'package main\n\nfunc main() {}'
    block = f'<pre><code class="language-go">{source}</code></pre>'
    path = tmp_path / "reading.html"
    # Go mang đúng tên ngôn ngữ (Ruling 33); nhãn plaintext chỉ còn ở công nghệ không nêu ngôn ngữ nào.
    path.write_text(build("Go", change={"knowledge_html": f"<h3>2.1. Ý</h3>{block}"}), encoding="utf-8")
    assert f"```go\n{source}" in convert_html_to_markdown(str(path), default_lang="text")
    path.write_text(build("software_testing/qa", change={"knowledge_html": f"<h3>2.1. Ý</h3>{block}"}), encoding="utf-8")
    assert f"```go\n{source}" in convert_html_to_markdown(str(path), default_lang="go")
    assert f"```code\n{source}" in convert_html_to_markdown(str(path), default_lang="text")


def test_id_the_khong_trung_id_san_co():
    body = '<p id="example-2">x</p><p id="modal-example-3">y</p>'
    html = f'<h3 id="a">3.1. A</h3>{body}<h3 id="a">3.2. B</h3><p>b</p><h3 id="section-2">3.3. C</h3><p>c</p>'
    soup = soup_of(render_example_cards(html, [], taken_ids=["section-2"]))
    ids = ids_of(soup)
    assert len(ids) == len(set(ids)) and "section-2" not in ids
    assert len({c["onclick"] for c in soup.select(".ks-card")}) == 3


def test_id_the_khong_trung_id_muc_khac(build):
    example = answer("Python")["example_html"].replace('id="sec-3-1"', 'id="sec-2-1"').replace('id="sec-3-2"', 'id="section-4"')
    ids = ids_of(soup_of(build(change={"example_html": example})))
    assert len(ids) == len(set(ids))


@pytest.mark.parametrize("bad", ['<meta http-equiv="refresh" content="0;url=https://x.vn">', '<link rel="stylesheet" href="https://x.vn/a.css">',
                                 '<base href="https://x.vn">', '<a href="java&#9;script:alert(1)">a</a>', '<a href=" &#1;JavaScript:alert(1)">a</a>'])
def test_dinh_huong_chan_the_va_lien_ket_nguy_hiem(bad):
    block = soup_of(render_orientation([{"title": "T", "summary": "S", "html": f"<p>Nội dung</p>{bad}"}]))
    assert not block.select("meta, link, base, a[href]") and "Nội dung" in block.get_text()


def test_danh_sach_cua_mo_hinh_co_dau_dau_dong(template_page):
    assert "article ul:not(.list-none)" in template_page and "list-style-type: disc" in template_page


def test_ma_sai_o_muc_4_khong_mang_nhan_cu_phap_mau(build, tmp_path):
    fixed = '<pre><code class="language-python">total = 1</code></pre>'
    extra = f'<h3 id="sec-4-4">4.4. Mẫu nên dùng</h3>{fixed}'
    page = build(change={"notes_html": answer("Python")["notes_html"] + fixed + extra})
    labels = [pre.parent.find("div").select_one(".ml-2").get_text() for pre in soup_of(page).select("#section-4 pre")]
    assert labels == ["Mã đang có lỗi", "Cú pháp mẫu Python", "Cú pháp mẫu Python"]
    path = tmp_path / "reading.html"
    path.write_text(page, encoding="utf-8")
    md = convert_html_to_markdown(str(path), default_lang="python")
    assert md.count("**Mã đang có lỗi:**") == 1 and "Cú pháp mẫu" not in md


# ---------- mã trong bài luôn là chữ ----------

SNIPPETS = {
    "script": "<script>alert(1)</script>",
    "script_mo": "<script>",
    "img": '<img src="x" onerror="alert(1)">',
    "trang_html": '<div class="card" onclick="go()">\n  <h3 id="a">Tên</h3>\n  <p>Chào <span class="gia">5</span></p>\n</div>',
    "svg": '<svg onload="alert(1)"><text>A</text></svg>',
    "data_original": '<b data-original="abc" title="x">chữ</b>',
    "so_sanh": "if (a < b && c > d) { go(a<b, 2 ** 3 ** 1); }",
    "backtick": "let a = `x ${b}`; let c = `<li>${b}</li>`;",
    "rao": 's = """```html\n<b>x</b>\n```"""',
    "mot_dong": 'd = {"a":     1}  # số     hai',
    "the_code": '<p>Dùng thẻ <strong onclick="x()">đậm</strong></p>\n<br>\n<iframe src="javascript:alert(1)"></iframe>',
}
ACTIVE_TAGS = ("script", "iframe", "object", "embed")


def active_parts(page: str) -> list:
    """Mọi thứ trình duyệt sẽ chạy: thẻ script, iframe và thuộc tính sự kiện, liên kết javascript."""
    soup = soup_of(page)
    parts = [str(tag) for tag in soup.find_all(ACTIVE_TAGS)]
    for tag in soup.find_all(True):
        parts += [f"{tag.name} {name}={value}" for name, value in tag.attrs.items()
                  if name.startswith("on") or name == "srcdoc" or re.sub(r"[\x00-\x20]", "", str(value)).lower().startswith("javascript:")]
    return sorted(parts)


def code_page(build, stack, body, first=True):
    """Trang có cùng một đoạn mã ở mọi chỗ của bài: khối và mã trong dòng ở Mục 1 đến 4, ô bảng, khối định hướng."""
    lang = LANG[stack]
    block = f'<pre><code class="language-{lang}">{body}</code></pre>'
    inline = f"<p>Mở <code>{body}</code> đóng.</p><table><tr><td><code>{body}</code></td><td>ô sau</td></tr></table>"
    example = "".join(f"<h3>3.{n}. Ví dụ</h3><p>Áp dụng mục 2.{n}: ý.</p>{inline}{block}" for n in (1, 2, 3))
    return build(stack, first=first, change={
        "problem_html": f"<p>a</p>{inline}{block}<p>cuối mục 1</p>", "knowledge_html": f"<h3>2.1. Ý</h3>{inline}{block}<p>cuối mục 2</p>",
        "example_html": example + "<p>cuối mục 3</p>", "notes_html": f"<h3>4.1. Ý</h3>{inline}{block}<p>cuối mục 4</p>",
        "orientation_parts": [PARTS[0] | {"html": f"<p>Đầu <code>{body}</code></p><pre>{body}</pre><p>cuối</p>"}]})


@pytest.mark.parametrize("form", ["tho", "da_thoat"])
@pytest.mark.parametrize("stack", ["JavaScript", "Python", "Java"])
@pytest.mark.parametrize("name", list(SNIPPETS))
def test_ma_trong_bai_luon_la_chu(build, name, stack, form):
    source = SNIPPETS[name]
    page = code_page(build, stack, source if form == "tho" else html_lib.escape(source))
    soup = soup_of(page)
    assert active_parts(page) == active_parts(code_page(build, stack, "x = 1"))
    for n, blocks in ((1, 1), (2, 1), (3, 3), (4, 1)):
        section = soup.select_one(f"#section-{n}")
        assert [c.get_text() for c in section.select("pre code")] == [source] * blocks, n
        assert [c.get_text() for c in section.select("p code, td code")] == [source] * blocks * 2, n
        assert f"cuối mục {n}" in section.get_text()
    runnable = soup.select("#section-3 code[data-original]")
    assert len(runnable) == (0 if stack == "Java" else 3) and all(c["data-original"] == source for c in runnable)
    assert soup.select_one("#course-orientation dialog").get_text().count(source) == 2


def test_thuc_the_trong_ma_khong_bi_thoat_hai_lan(build):
    page = code_page(build, "JavaScript", "a &lt;b&gt; &amp;lt; &quot;c&quot; <i>")
    assert {c.get_text() for c in soup_of(page).select("#section-1 code, #section-3 code, #section-4 code")} == {'a <b> &lt; "c" <i>'}


def test_the_to_mau_duoc_giu_the_khac_thanh_chu():
    from core.renderers.reading import clean_stray_chars, ensure_html

    body = ('<span class="hljs-keyword">let</span> <span class="text-blue-600 font-bold">a</span> <span class="gia">1</span>'
            '<span class="hljs-a" onclick="x()">2</span><span class="hljs-b">3')
    soup = soup_of(clean_stray_chars(ensure_html(f"<p>x</p><pre><code>{body}</code></pre><p>sau</p>")))
    assert [s.get_text() for s in soup.select("pre span")] == ["let", "a"]
    assert soup.pre.get_text() == 'let a <span class="gia">1</span><span class="hljs-a" onclick="x()">2</span><span class="hljs-b">3'


@pytest.mark.parametrize("html, kept", [
    ("<p>Mở <code>abc</p><script>alert(1)</script><p>giữa</p><p>x</code> sau</p>", ["giữa", "sau"]),
    ("<p>Mở <code>abc <script>alert(1)</script> giữa <code>y</code> sau</p>", ["giữa", "y", "sau"]),
    ("<p>Mở <code>abc</p><h3>2.2. Tiêu đề</h3><p>sau</p>", ["2.2. Tiêu đề", "sau"]),
    ("<p>Mở</p><pre><code>abc</code><p>giữa</p><script>alert(1)</script><pre><code>y</code></pre><p>sau</p>", ["giữa", "y", "sau"]),
    ('<div><span class="viz-code-text whitespace-pre"><script>alert(1)</script></span></div><p>sau</p>', ["alert(1)", "sau"]),
    ("<p>Thẻ <code><script></code> nhúng mã, <code></script></code> đóng.</p><p>sau</p>", ["<script>", "nhúng mã", "</script>", "sau"]),
    ("<p>Thẻ `<script>` và `<b>đậm</b>` nhúng mã, `</p>` đóng.</p><p>sau</p>", ["<script>", "<b>đậm</b>", "</p>", "sau"]),
    ("<p>Thẻ `<code>` rồi `<pre>`.</p><pre><code>x</code></pre><p>sau</p>", ["<code> rồi <pre>.", "sau"]),
    ('<p onclick="alert(1)">a</p><IMG SRC=x OnError=alert(1)><SCRIPT>alert(1)</SCRIPT ><p>sau</p>', ["a", "sau"]),
    ('<svg/onload=alert(1)></svg><b x" onmouseover=alert(1) y=">a</b><a href="java&#9;script:alert(1)">b</a><p>sau</p>', ["a", "b", "sau"]),
    ('<p>đầu</p><b x="<pre><code>a</code></pre><img src=x onerror=alert(1)><b x="><p>sau</p>', ["đầu", "sau"]),
])
def test_the_song_cua_mo_hinh_khong_ra_trang(build, html, kept):
    base = active_parts(build(change={"knowledge_html": "<h3>2.1. Ý</h3><p>x</p>", "problem_html": "<p>x</p>", "notes_html": "<h3>4.1. Ý</h3><p>x</p>"}))
    page = build(change={"knowledge_html": f"<h3>2.1. Ý</h3>{html}", "problem_html": html, "notes_html": f"<h3>4.1. Ý</h3>{html}"})
    # Khối mã có nút sao chép của bộ dựng.
    assert [p for p in active_parts(page) if "navigator.clipboard" not in p] == [p for p in base if "navigator.clipboard" not in p]
    soup = soup_of(page)
    for n in (1, 2, 4):
        text = soup.select_one(f"#section-{n}").get_text()
        assert all(piece in text for piece in kept), (n, text[:400])
        assert not any("sau" in c.get_text() or "giữa" in c.get_text() for c in soup.select(f"#section-{n} code"))


def test_dau_backtick_le_khong_nuot_khoi_ma(build):
    source = "let a = `x ${b}`;\nlet c = `y`;"
    stray = "<p>Dùng dấu ` để mở chuỗi.</p>"
    block = f'{stray}<pre><code class="language-javascript">{source}</code></pre><p>Hết `lệnh`.</p>'
    example = "".join(f"<h3>3.{n}. Ví dụ</h3><p>Áp dụng mục 2.{n}: ý.</p>{block}" for n in (1, 2, 3))
    soup = soup_of(build("JavaScript", change={"problem_html": block, "knowledge_html": f"<h3>2.1. Ý</h3>{block}", "example_html": example,
                                               "notes_html": f"<h3>4.1. Ý</h3>{block}"}))
    assert len(soup.select("#section-3 dialog")) == 3
    assert [c["data-original"] for c in soup.select("#section-3 code[data-original]")] == [source] * 3
    for n in (1, 2, 4):
        section = soup.select_one(f"#section-{n}")
        assert section.select_one("pre code").get_text() == source and "Dùng dấu ` để mở chuỗi." in section.get_text()
        assert "lệnh" in [c.get_text() for c in section.select("p code")]


def test_ma_mot_dong_chi_duoc_sua_khi_chac_chan(build):
    def shown(source, stack="Python"):
        page = build(stack, change={"notes_html": f"<h3>4.1. Ý</h3><pre><code>{html_lib.escape(source)}</code></pre>"})
        return soup_of(page).select_one("#section-4 pre code").get_text()

    assert shown("def f(x):    if x: return 1") == "def f(x):\n    if x: return 1"
    for source in ('d = {"a":     1}  # số     hai', "for i in x:    print(i)", "a b:    c", "# Lần lặp thứ hai"):
        assert shown(source) == source
    assert shown("const d = {a:     1};  // số     hai", "JavaScript") == "const d = {a:     1};  // số     hai"


def test_chi_bo_rao_boc_ca_cau_tra_loi(build):
    from core.renderers.reading_renderer import sanitize_and_repair_dom

    assert sanitize_and_repair_dom("```html\n<p>a</p>\n```\n") == "<p>a</p>"
    inner = "<p>Viết ```html\nx\n``` rồi</p>\n```"
    assert sanitize_and_repair_dom(inner) == inner
    soup = soup_of(build(change={"problem_html": "```html\n<p>Mở đầu</p>\n```"}))
    assert "Mở đầu" in [p.get_text() for p in soup.select("#section-1 p")] and not soup.select("#section-1 pre")


@pytest.mark.parametrize("source", ["Giải thích <script>alert(1)</script> giúp tôi", 'Vì sao <img src=x onerror="alert(1)"> hỏng?'])
def test_hoc_cung_ai_cau_hoi_va_tieu_de_la_chu(build, source):
    question = {"question": source, "options": [f"A. {source}", "B. <b>x</b>", "C. y", "D. z"], "correct_idx": "B",
                "explanation": f"{source} </script><script>alert(2)</script> <code><script></code>"}
    base = active_parts(build(change={"self_test_questions": [question | {"question": "q", "options": list("ABCD"), "explanation": "e"}] * 2}))
    page = build(change={"learn_with_ai": {"prompt": source, "verify": f"`{source}`"}, "self_test_questions": [question] * 2,
                         "section1_title": source, "example_summaries": [source] * 3})
    explanations = lambda parts: [re.sub(r"const explanations = .*", "", p) for p in parts]
    assert explanations(active_parts(page)) == explanations(base)
    soup = soup_of(page)
    assert soup.select_one("#learn-with-ai").get_text().count(source) == 2
    assert soup.select_one("#section-5").get_text().count(f"A. {source}") == 2 and source in soup.select_one("#section-1 h2").get_text()
    shown = json.loads(re.search(r"const explanations = (.*?);\n", page).group(1))["1"]
    assert not soup_of(shown).find_all(["script", "img"]) and source in soup_of(shown).get_text()


# ---------- sơ đồ Mermaid ----------

def test_so_do_mermaid_khong_mang_the_song(build):
    label = 'graph TD\nA["Dòng 1<br/>dòng 2"] --> B["<img src=x onerror=alert(1)>"]'
    block = f'<pre class="mermaid">{label}</pre>'
    page = build("UML", change={"knowledge_html": f"<h3>2.1. Ý</h3><p>x</p>{block}"})
    diagram = soup_of(page).select_one("#section-2 .mermaid")
    assert not diagram.find_all(True) and "Dòng 1<br/>dòng 2" in diagram.get_text() and "-->" in diagram.get_text()
    again = soup_of(sanitize_reading_html(page)[0]).select_one("#section-2 .mermaid")
    assert again.get_text().split() == diagram.get_text().split() and not again.find_all(True)


def test_css_va_ma_ve_so_do(build):
    page = build("UML")
    css = re.sub(r"\s+", " ", re.search(r"/\* Sơ đồ Mermaid.*?</style>", page, re.S).group(0))
    svg_rule = re.search(r"\.mermaid svg \{(.*?)\}", css).group(1)
    assert "max-width: 100% !important" in svg_rule and "height: auto !important" in svg_rule and "margin: 0 auto" in svg_rule
    assert not re.search(r"(?<![-\w])(?:min-)?width:", svg_rule.replace("max-width", "")) and "font-weight" not in css and ".nodeLabel" not in css
    assert 'article svg:not(.lucide):not(.ph):not([id^="mermaid"])' in css
    script = re.search(r"<script>\s*(?://[^\n]*\s*)*const mermaidFontsReady.*?</script>", page, re.S).group(0)
    assert "document.fonts.load" in script and "setTimeout" in script and "Promise.race" in script
    assert re.search(r'"ks-open".*?mermaidFontsReady\.then', script) and "minWidth" in script
    assert "fontSize: 16," not in script
