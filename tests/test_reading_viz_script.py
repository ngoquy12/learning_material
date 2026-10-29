"""Script `window.vizSteps` do bộ dựng mô phỏng tạo ra phải còn trong bài đọc (clean_stray_chars xóa mọi <script>)."""
import re

from core.renderers.reading.html_sanitizer import clean_stray_chars
from core.renderers.reading.visualizer_component import build_domain_adaptive_visualizer


def test_bo_dung_tao_script_va_clean_stray_chars_xoa_no():
    spec = {"code": "total = 0\nfor x in [1, 2]:\n    total += x\nprint(total)", "variables": ["total", "x"],
            "steps": [{"line": 1, "ram": {"total": "0"}, "log": "khởi tạo"}, {"line": 3, "ram": {"total": "1"}, "log": "cộng"}]}
    html = build_domain_adaptive_visualizer("Tổng danh sách", "python/core", spec)
    assert "window.vizSteps = [" in html
    assert "<script>window.vizSteps" not in clean_stray_chars(html)  # vì vậy reading_creator phải giữ lại riêng


def test_reading_creator_giu_lai_script_vizsteps():
    src = open("agents/creators/reading_creator.py", encoding="utf-8").read()
    assert r'viz_scripts = re.findall(r"<script>window\.vizSteps = .*?</script>"' in src
    assert '+ "".join(viz_scripts)' in src
