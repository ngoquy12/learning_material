"""Co che thut le cua trinh soan code trong trang (Tab, Shift+Tab, Enter, Backspace)."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

JS_PATH = Path(__file__).resolve().parent.parent / "templates" / "html" / "code_editor_indent.js"

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="can node de chay JS")


def run_js(expr: str):
    script = f"const api = require({json.dumps(str(JS_PATH))}); console.log(JSON.stringify({expr}));"
    out = subprocess.run(["node", "-e", script], capture_output=True, text=True, encoding="utf-8", check=True)
    return json.loads(out.stdout)


def test_unit_theo_ngon_ngu():
    assert run_js('api.unitFor("python")') == "    "
    assert run_js('api.unitFor("javascript")') == "  "
    assert run_js('api.unitFor("")') == "    "


def test_tab_khong_chon_chen_den_moc_thut_le_ke_tiep():
    r = run_js('api.applyTab("ab", 2, 2, false, "    ")')
    assert r == {"text": "ab  " + "", "start": 4, "end": 4}
    r = run_js('api.applyTab("", 0, 0, false, "    ")')
    assert r["text"] == "    " and r["start"] == 4


def test_tab_nhieu_dong_thut_vao_tung_dong_va_giu_dong_trong():
    r = run_js('api.applyTab("a\\n\\nb", 0, 4, false, "  ")')
    assert r["text"] == "  a\n\n  b"


def test_shift_tab_lui_ra_mot_cap():
    r = run_js('api.applyTab("        x\\n    y", 0, 15, true, "    ")')
    assert r["text"] == "    x\ny"
    r = run_js('api.applyTab("x", 0, 0, true, "    ")')
    assert r["text"] == "x"


def test_enter_giu_thut_le_dong_hien_tai():
    r = run_js('api.applyEnter("    x = 1", 9, 9, "    ", "python")')
    assert r["text"] == "    x = 1\n    "
    assert r["start"] == len("    x = 1\n    ")


def test_enter_sau_dau_hai_cham_python_them_mot_cap():
    r = run_js('api.applyEnter("def f(n):", 9, 9, "    ", "python")')
    assert r["text"] == "def f(n):\n    "


def test_enter_khong_them_cap_sau_hai_cham_o_ngon_ngu_khac():
    r = run_js('api.applyEnter("case x:", 7, 7, "  ", "javascript")')
    assert r["text"] == "case x:\n"


def test_enter_giua_cap_ngoac_nhon_dua_dau_dong_xuong_dong_moi():
    r = run_js('api.applyEnter("if (a) {}", 8, 8, "  ", "javascript")')
    assert r["text"] == "if (a) {\n  \n}"
    assert r["start"] == len("if (a) {\n  ")


def test_backspace_tren_vung_thut_le_lui_ve_moc_truoc():
    r = run_js('api.applyBackspace("x\\n        ", 10, 10, "    ")')
    assert r["text"] == "x\n    "
    assert run_js('api.applyBackspace("x\\n   y", 5, 5, "    ")')["text"] == "x\ny"
    assert run_js('api.applyBackspace("x\\n  y", 4, 4, "    ")')["text"] == "x\ny"
    assert run_js('api.applyBackspace("ab", 2, 2, "    ")') is None
    assert run_js('api.applyBackspace("abc", 0, 0, "    ")') is None


def test_mau_bai_doc_va_bai_thuc_hanh_nhung_co_che_thut_le():
    from core.renderers.reading_renderer import ReadingTemplateRenderer
    from agents.creators import practical_lab_creator

    source = (Path(__file__).resolve().parent.parent / "core" / "renderers" / "reading_renderer.py").read_text(encoding="utf-8")
    assert "code_editor_indent" in source
    lab_source = Path(practical_lab_creator.__file__).read_text(encoding="utf-8")
    assert "code_editor_indent" in lab_source
    assert ReadingTemplateRenderer
