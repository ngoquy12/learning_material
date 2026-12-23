"""Cổng slide html: kiểm tĩnh slides.html."""
from __future__ import annotations

from core.harness.gates import GATES
from core.harness.gates.slide_html import check_slide_html, static_html_findings
from core.harness.options import VerifyOptions

OK = "<html><body><div class='slide active'><h2>Biến và kiểu dữ liệu</h2><p>Nội dung</p></div></body></html>"


def msgs(html):
    return [f.message for f in static_html_findings(html) if f.severity == "error"]


def test_registered():
    assert GATES["slide_html"] is check_slide_html


def test_clean_html_no_findings():
    assert static_html_findings(OK) == []


def test_banned_style():
    assert any("backdrop-filter" in m for m in msgs("<div style='backdrop-filter: blur(4px)'>x</div>"))


def test_emoji_and_banned_word_and_href():
    out = msgs("<p>Tuyệt vời \U0001F600</p><a href=\"#\">x</a>")
    assert any("emoji" in m for m in out)
    assert any("tuyệt vời" in m for m in out)
    assert any("href" in m for m in out)


def test_placeholder_outside_code_is_error():
    assert any("{{" in m for m in msgs("<p>Xin chào {{ name }}</p>"))


def test_jsx_inside_pre_is_fine():
    html = "<pre><code>&lt;div style={{ color }}&gt;</code></pre>"
    assert msgs(html) == []
    assert msgs("<pre>style={{ color }}</pre>") == []


def test_gate_reads_file(tmp_path):
    d = tmp_path / "Bai giang tren lop"
    d.mkdir()
    p = d / "slides.html"
    p.write_text(OK, encoding="utf-8")
    r = check_slide_html(p, VerifyOptions())
    assert r.status == "pass", r.findings
    p.write_text("<p>neon</p>", encoding="utf-8")
    assert check_slide_html(p, VerifyOptions()).status == "fail"


def test_slide_count_ignores_slide_title():
    from core.harness.gates.slide_html import count_slides
    html = "<div class='slide active'><div class='slide-title'>x</div></div><div class='slide'></div>"
    assert count_slides(html) == 2


def test_script_placeholder_and_code_href_ignored():
    assert msgs("<script>const t = `{{ name }}`</script>") == []
    assert msgs("<pre><code>&lt;a href=\"#\"&gt;x&lt;/a&gt;</code></pre>") == []


# --- Deck khung KS26: dùng bộ kiểm check_slides_ks26.py thay cho đo cỡ chữ và go(i) của khung mặc định ---
KS26 = (
    "<html><body><main class='deck' id='deck'>"
    + "".join(
        f'<section class="slide" data-title="Phần {i}" data-chapter="0{1 + i % 2}">'
        f"<h2>Khái niệm {i}</h2><span class='ex-tag'>Ví dụ thực tiễn</span></section>"
        for i in range(20)
    )
    + "</main></body></html>"
)
DEFAULT_MEASURE = {"slides": 1, "slide_overflow": [], "horizontal_overflow": [], "console_errors": [],
                   "font_sizes": {"12": 3}, "has_go": False}


def _write(tmp_path, html):
    d = tmp_path / "Bai giang tren lop"
    d.mkdir(exist_ok=True)
    p = d / "slides.html"
    p.write_text(html, encoding="utf-8")
    return p


def test_ks26_deck_detected():
    from core.harness.gates.slide_html import is_ks26_deck
    assert is_ks26_deck(KS26)
    assert not is_ks26_deck(OK)
    assert not is_ks26_deck("<div class='slide'><script>function go(i) {}</script></div>")


def test_ks26_runtime_uses_ks26_checker(tmp_path, monkeypatch):
    from core.harness.gates import slide_html
    calls = []
    monkeypatch.setattr(slide_html.browser_runner, "measure_slides", lambda *a, **k: DEFAULT_MEASURE)
    monkeypatch.setattr(slide_html._ks26_module(), "browser_checks", lambda path, shots: calls.append(path) or [])
    r = check_slide_html(_write(tmp_path, KS26), VerifyOptions(runtime=True))
    assert calls, "phải đo bằng browser_checks của check_slides_ks26.py"
    assert r.detail["frame"] == "ks26"
    assert r.status == "pass", r.findings
    assert not any("16px" in f.message or "go(i)" in f.message for f in r.findings)


def test_ks26_runtime_errors_reported(tmp_path, monkeypatch):
    from core.harness.gates import slide_html
    monkeypatch.setattr(slide_html._ks26_module(), "browser_checks",
                        lambda path, shots: ["1366x768 slide 3 (x): tràn dọc, nội dung cao 900px > 768px"])
    r = check_slide_html(_write(tmp_path, KS26), VerifyOptions(runtime=True))
    assert r.status == "fail"
    assert any("tràn dọc" in f.message for f in r.findings)


def test_ks26_without_browser_is_skipped(tmp_path, monkeypatch):
    from core.harness.gates import slide_html
    ks26 = slide_html._ks26_module()

    def no_browser(path, shots):
        raise ks26.BrowserUnavailable("Thiếu Playwright")

    monkeypatch.setattr(ks26, "browser_checks", no_browser)
    r = check_slide_html(_write(tmp_path, KS26), VerifyOptions(runtime=True))
    assert r.status == "skipped"
    assert "Playwright" in r.skipped_reason


def test_ks26_part_without_example_label_is_error(tmp_path):
    html = KS26.replace("<span class='ex-tag'>Ví dụ thực tiễn</span>", "")
    r = check_slide_html(_write(tmp_path, html), VerifyOptions())
    assert r.status == "fail"
    assert any("Ví dụ thực tiễn" in f.message for f in r.findings)


def test_ks26_still_applies_common_text_rules(tmp_path):
    r = check_slide_html(_write(tmp_path, KS26.replace("Khái niệm 3", "Tuyệt vời")), VerifyOptions())
    assert any("tuyệt vời" in f.message for f in r.findings)


def test_default_frame_runtime_unchanged(tmp_path, monkeypatch):
    from core.harness.gates import slide_html
    monkeypatch.setattr(slide_html.browser_runner, "measure_slides", lambda *a, **k: DEFAULT_MEASURE)
    r = check_slide_html(_write(tmp_path, OK), VerifyOptions(runtime=True))
    assert "frame" not in r.detail
    messages = [f.message for f in r.findings if f.severity == "error"]
    assert any("Chữ nhỏ hơn 16px" in m for m in messages)
    assert any("go(i)" in m for m in messages)
