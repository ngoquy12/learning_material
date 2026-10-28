"""Cổng slide pptx: kiểm tĩnh bằng check_deck, lint slides.json, render tùy chọn."""
from __future__ import annotations

import json
import sys

import pytest

pytest.importorskip("pptx")
from pptx import Presentation  # noqa: E402
from pptx.util import Inches, Pt  # noqa: E402

from core.harness.gates import GATES  # noqa: E402
from core.harness.gates.slide_pptx import check_slide_pptx  # noqa: E402
from core.harness.options import VerifyOptions  # noqa: E402


def make_deck(path, n=2, size_pt=18):
    prs = Presentation()
    for i in range(n):
        s = prs.slides.add_slide(prs.slide_layouts[6])
        tb = s.shapes.add_textbox(Inches(1), Inches(1), Inches(6), Inches(1))
        run = tb.text_frame.paragraphs[0].add_run()
        run.text = f"Nội dung slide {i + 1}"
        run.font.size = Pt(size_pt)
        s.notes_slide.notes_text_frame.text = "Mở đầu bằng một câu hỏi cho lớp. Giải thích ý chính của slide. Cho một ví dụ đời thường. [~2 phút]"
    prs.save(str(path))


def folder(tmp_path):
    d = tmp_path / "Slide bai giang"
    d.mkdir()
    return d


def test_registered():
    assert GATES["slide_pptx"] is check_slide_pptx


def test_clean_deck_passes(tmp_path):
    p = folder(tmp_path) / "deck.pptx"
    make_deck(p)
    r = check_slide_pptx(p, VerifyOptions())
    assert r.status == "pass", r.findings
    assert r.detail["slides"] == 2


def test_static_error_mapped(tmp_path):
    p = folder(tmp_path) / "deck.pptx"
    make_deck(p, size_pt=8)
    r = check_slide_pptx(p, VerifyOptions())
    assert r.status == "fail"
    assert any(f.severity == "error" and "cỡ chữ" in f.message for f in r.findings)


def test_slides_json_overflow_is_error(tmp_path):
    d = folder(tmp_path)
    p = d / "deck.pptx"
    make_deck(p)
    slide = {"type": "comparison_2col", "h2": "So sánh", "left_title": "A", "right_title": "B",
             "left_items": [f"mục {i}" for i in range(6)], "right_items": ["x"]}
    (d / "slides.json").write_text(json.dumps({"slides": [slide]}, ensure_ascii=False), encoding="utf-8")
    r = check_slide_pptx(p, VerifyOptions())
    assert any(f.severity == "error" and "slide 1" in f.message for f in r.findings), r.findings


def test_unreadable_pptx_is_error(tmp_path):
    p = folder(tmp_path) / "deck.pptx"
    p.write_bytes(b"not a zip")
    r = check_slide_pptx(p, VerifyOptions())
    assert r.status == "fail"


def test_render_skipped_off_windows(tmp_path, monkeypatch):
    p = folder(tmp_path) / "deck.pptx"
    make_deck(p, size_pt=8)
    monkeypatch.setattr(sys, "platform", "linux")
    r = check_slide_pptx(p, VerifyOptions(render=True))
    assert r.skipped_reason
    assert any(f.severity == "error" for f in r.findings)  # lỗi tĩnh vẫn giữ


def _deck_with_footer(path, footers):
    prs = Presentation()
    for ft in footers:
        s = prs.slides.add_slide(prs.slide_layouts[6])
        tb = s.shapes.add_textbox(Inches(1), Inches(1), Inches(6), Inches(1))
        r = tb.text_frame.paragraphs[0].add_run()
        r.text, r.font.size = "Nội dung", Pt(18)
        if ft:
            fb = s.shapes.add_textbox(Inches(1), Inches(5), Inches(6), Inches(1))
            fr = fb.text_frame.paragraphs[0].add_run()
            fr.text, fr.font.size = ft, Pt(14)
        s.notes_slide.notes_text_frame.text = "ghi chú"
    prs.save(str(path))


def test_repeated_caps_footer_is_template_chrome(tmp_path):
    p = folder(tmp_path) / "deck.pptx"
    _deck_with_footer(p, ["HỌC VIỆN ĐÀO TẠO LẬP TRÌNH"] * 4)
    r = check_slide_pptx(p, VerifyOptions())
    assert not any("viết hoa" in f.message for f in r.findings), r.findings


def test_single_caps_text_is_error(tmp_path):
    p = folder(tmp_path) / "deck.pptx"
    _deck_with_footer(p, ["", "", "", "TIÊU ĐỀ VIẾT HOA QUÁ DÀI"])
    r = check_slide_pptx(p, VerifyOptions())
    assert any(f.severity == "error" and "viết hoa" in f.message for f in r.findings)


# --- render ---
@pytest.fixture
def render_env(tmp_path, monkeypatch):
    from core.harness.gates import slide_pptx as mod
    monkeypatch.setattr(mod, "RENDER_ROOT", tmp_path / "render")
    monkeypatch.setattr(sys, "platform", "win32")
    p = folder(tmp_path) / "deck.pptx"
    make_deck(p)
    return mod, p


def test_render_probe_not_ok_skips_and_cleans(render_env, monkeypatch):
    mod, p = render_env
    deck = mod._check_deck()
    monkeypatch.setattr(deck, "render_with_powerpoint", lambda *a: {"status": "FAILED", "reason": "no ppt"})
    r = check_slide_pptx(p, VerifyOptions(render=True))
    assert "no ppt" in r.skipped_reason
    assert list(mod.RENDER_ROOT.iterdir()) == []


def test_render_raising_skips(render_env, monkeypatch):
    mod, p = render_env
    deck = mod._check_deck()

    def boom(*a):
        raise RuntimeError("com error")

    monkeypatch.setattr(deck, "render_with_powerpoint", boom)
    r = check_slide_pptx(p, VerifyOptions(render=True))
    assert "com error" in r.skipped_reason
    assert list(mod.RENDER_ROOT.iterdir()) == []


def test_render_ok_maps_measured(render_env, monkeypatch):
    mod, p = render_env
    deck = mod._check_deck()
    monkeypatch.setattr(deck, "render_with_powerpoint", lambda *a: {"status": "OK"})
    monkeypatch.setattr(deck, "measured_checks", lambda probe: {"errors": ["slide 1: tràn"], "warnings": ["slide 2: sát mép"]})
    r = check_slide_pptx(p, VerifyOptions(render=True))
    assert not r.skipped_reason
    assert any(f.severity == "error" and "tràn" in f.message for f in r.findings)
    assert any(f.severity == "warning" and "sát mép" in f.message for f in r.findings)
    assert r.detail["render_dir"].startswith(str(mod.RENDER_ROOT))


def test_caps_text_from_template_is_exempt(tmp_path):
    from core.harness.gates.slide_pptx import _check_deck
    deck_mod = _check_deck()
    caps = "KHUNG CHỮ HOA CỦA TEMPLATE"
    tpl = tmp_path / "tpl.pptx"
    _deck_with_footer(tpl, [caps])
    d = folder(tmp_path)
    p = d / "deck.pptx"
    _deck_with_footer(p, ["", "", "", caps])
    with_tpl = deck_mod.static_checks(p, tpl)
    assert not any("viết hoa" in e for e in with_tpl["errors"]), with_tpl["errors"]
    no_tpl = deck_mod.static_checks(p, tmp_path / "missing.pptx")  # template thiếu: không miễn trừ, không lỗi
    # mẫu mặc định của dự án không chứa chuỗi này
    assert any("viết hoa" in e for e in no_tpl["errors"])


def test_render_ok_prunes_old_render_dirs(render_env, monkeypatch):
    import os
    mod, p = render_env
    deck = mod._check_deck()
    monkeypatch.setattr(deck, "render_with_powerpoint", lambda *a: {"status": "OK"})
    monkeypatch.setattr(deck, "measured_checks", lambda probe: {"errors": [], "warnings": []})
    mod.RENDER_ROOT.mkdir(parents=True)
    old = []
    for i in range(7):
        d = mod.RENDER_ROOT / f"deck_old{i}"
        d.mkdir()
        (d / "slide1.png").write_bytes(b"x")
        os.utime(d, (1_000_000 + i, 1_000_000 + i))
        old.append(d)
    keep_file = mod.RENDER_ROOT / "note.txt"  # tệp lạ không bị đụng tới
    keep_file.write_text("x")
    r = check_slide_pptx(p, VerifyOptions(render=True))
    from pathlib import Path
    left = {x.name for x in mod.RENDER_ROOT.iterdir() if x.is_dir()}
    assert len(left) == mod.RENDER_KEEP
    assert Path(r.detail["render_dir"]).name in left
    # giữ các thư mục mới nhất, xóa các thư mục cũ nhất
    assert {d.name for d in old[-(mod.RENDER_KEEP - 1):]} <= left
    assert not old[0].exists()
    assert keep_file.exists()
