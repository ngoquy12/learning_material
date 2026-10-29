"""scripts/rebuild_slides.py: dựng lại .pptx, outline và slides.html từ slides_data.json, không gọi model."""
import importlib.util
import json
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "rebuild_slides.py"


def load():
    spec = importlib.util.spec_from_file_location("rebuild_slides", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_luu_slides_data_khi_sinh_bo_slide():
    src = Path(__file__).resolve().parent.parent / "agents" / "creators" / "slide_deck_creator.py"
    text = src.read_text(encoding="utf-8")
    assert 'SLIDES_DATA_FILE = "slides_data.json"' in text and "(output_path.parent / SLIDES_DATA_FILE).write_text" in text


@pytest.mark.skipif(importlib.util.find_spec("pptx") is None, reason="cần python-pptx")
def test_dung_lai_tu_slides_data(tmp_path):
    session = tmp_path / "Session 01 - A"
    deck = session / "Slide bài giảng"
    deck.mkdir(parents=True)
    slides = [{"type": "title", "title": "Session 01 - Nhập môn", "subtitle": "Tổng quan"},
              {"type": "content", "title": "Mục tiêu", "bullets": ["Hiểu độ phức tạp", "Đếm số bước"]}]
    (deck / "slides_data.json").write_text(json.dumps({"session_title": "Session 01 - Nhập môn", "slides": slides},
                                                      ensure_ascii=False), encoding="utf-8")
    load().rebuild(session, "python/core")
    assert list(deck.glob("*.pptx")) and (deck / "outline_bai_giang.md").is_file()
    assert (session / "Bài giảng trên lớp" / "slides.html").is_file() and (deck / "slides.html").is_file()
