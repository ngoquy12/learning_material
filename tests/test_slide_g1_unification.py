"""G1 slide: một nguồn kiểm cho slides.html (script skill = cổng), lint slides.json vào vòng sinh, khối quy tắc của skill vào prompt."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from core.harness.gates import slide_html as gate
from core.harness.gates._skill_loader import load_skill_script
from core.harness.options import VerifyOptions
from core.harness.text_rules import BANNED_PHRASES, BANNED_WORDS
from core.skills import load_pipeline_rules

REPO = Path(__file__).resolve().parent.parent
SCRIPT = load_skill_script("slide_html", "check_slides_html")


def errors(html: str) -> list[str]:
    return [f.message for f in gate.static_html_findings(html) if f.severity == "error"]


# ---------------------------------------------------------------- slide_html: một nguồn kiểm
def test_script_va_cong_dung_chung_ham_kiem_tinh():
    html = "<p>{{ name }}</p><a href=\"#\">x</a>"
    assert SCRIPT.static_errors(html) == errors(html) != []


def test_script_bo_qua_ngoac_kep_trong_pre_code_script():
    assert SCRIPT.static_errors("<pre><code>style={{ color }}</code></pre>") == []
    assert SCRIPT.static_errors("<script>const t = `{{ a }}`</script>") == []
    assert SCRIPT.static_errors("<p>{{ a }}</p>") != []


def test_dinh_danh_tieng_viet_trong_pre_la_loi():
    html = "<pre>def tinh_tong(danh_sach):\n    return sum(danh_sach)</pre>"
    assert any("tiếng Việt" in m for m in SCRIPT.static_errors(html))
    assert SCRIPT.static_errors("<pre>def total_score(scores):\n    return sum(scores)</pre>") == []


def test_the_ngoac_vuong_kieu_note_la_loi_nhung_mang_trong_ma_thi_khong():
    assert any("[NOTE]" in m for m in SCRIPT.static_errors("<p>[NOTE] Lưu ý quan trọng</p>"))
    assert SCRIPT.static_errors("<pre>const id = users[userId];</pre><p>Mảng users[0] là phần tử đầu</p>") == []


def test_chu_hoa_hien_thi_la_loi_ke_ca_css_uppercase():
    assert any("IN HOA" in m for m in SCRIPT.static_errors("<span>KHÁI NIỆM CỐT LÕI</span>"))
    assert any("IN HOA" in m for m in SCRIPT.static_errors("<style>.lab{text-transform: uppercase}</style>"))
    assert any("IN HOA" in m for m in SCRIPT.static_errors('<span class="uppercase tracking-wide">Nhãn</span>'))
    assert SCRIPT.static_errors("<pre>const MAX_RETRY_COUNT_LIMIT = 3</pre>") == []


def test_khung_slides_frame_khong_con_uppercase():
    frame = (REPO / "goi_ky_nang_hoc_lieu" / "skills" / "slide_html" / "reference" / "slides_frame.html").read_text(encoding="utf-8")
    assert "text-transform: uppercase" not in frame
    assert "ReactJS" not in frame


def test_nguong_co_chu_va_so_slide_nam_o_script():
    assert SCRIPT.MIN_FONT_ERROR_PX == 16
    assert SCRIPT.SLIDE_COUNT_RANGE == (15, 20)
    assert SCRIPT.slide_count_warning(17) is None
    assert "15-20" in SCRIPT.slide_count_warning(8)
    skill = (REPO / "goi_ky_nang_hoc_lieu" / "skills" / "slide_html" / "SKILL.md").read_text(encoding="utf-8")
    assert "16px" in skill and "15-20" in skill


def test_cong_canh_bao_so_slide_ngoai_15_20(tmp_path):
    slides = "".join(f"<section class='slide'><h2>Slide {i}</h2></section>" for i in range(5))
    p = tmp_path / "slides.html"
    p.write_text(f"<html><body>{slides}</body></html>", encoding="utf-8")
    r = gate.check_slide_html(p, VerifyOptions())
    warns = [f.message for f in r.findings if f.severity == "warning"]
    assert any("15-20" in m for m in warns)
    assert r.status == "pass"


def test_cong_do_co_chu_nho_bang_nguong_cua_script(monkeypatch, tmp_path):
    p = tmp_path / "slides.html"
    p.write_text("<html><body><section class='slide'><h2>A</h2></section></body></html>", encoding="utf-8")
    fake = {"slides": 1, "slide_overflow": [], "horizontal_overflow": [], "console_errors": [], "has_go": True,
            "font_sizes": {"12.6": 4, "18": 10}}
    monkeypatch.setattr(gate.browser_runner, "measure_slides", lambda path: fake)
    r = gate.check_slide_html(p, VerifyOptions(runtime=True))
    assert any("16px" in f.message and f.severity == "error" for f in r.findings)


# ---------------------------------------------------------------- slide_deck: khối quy tắc của skill
def test_skill_slide_deck_co_khoi_quy_tac_day_du():
    rules = load_pipeline_rules("slide_deck")
    assert rules
    for needle in ("3-5 câu", "[~N phút]", "12 dòng", "45 ký tự", "7 mục", "4-5", "14-18", "một slide interactive",
                   "allowed_scope", "forbidden_scope"):
        assert needle in rules, needle
    assert all(w in rules for w in BANNED_WORDS)
    assert all(p in rules for p in BANNED_PHRASES)
    assert "{{" not in rules


def test_dong_tu_cam_cua_skill_slide_khop_danh_sach_chung():
    import re
    for skill in ("slide_deck", "slide_html"):
        text = (REPO / "goi_ky_nang_hoc_lieu" / "skills" / skill / "SKILL.md").read_text(encoding="utf-8")
        m = re.search(r"Banned words:\s*([^\n]+?)\.\s", text + " ")
        assert m, skill
        listed = {w.strip().lower() for w in m.group(1).split(",") if w.strip()}
        assert listed == set(BANNED_WORDS), skill


def test_prompt_stage1_stage2_mang_khoi_quy_tac_va_pham_vi():
    from agents.creators.slide_deck_creator import SlideDeckCreatorAgent

    class Capture:
        def __init__(self):
            self.prompts = []

        def complete(self, prompt):
            self.prompts.append(prompt)
            if len(self.prompts) == 1:
                return json.dumps({"knowledge_parts": []})
            return json.dumps({"slides": [{"id": 1, "type": "cover"}]})

    llm = Capture()
    agent = SlideDeckCreatorAgent(llm_client=llm)
    intake = agent._stage1_content_intake(
        session_title="S", course_name="C", session_number="01", tech_stack="python/core",
        lessons=[{"title": "L1", "content": "nội dung"}], allowed_scope="phạm vi cho phép X", forbidden_scope="phạm vi cấm Y",
    )
    agent._stage2_slide_architecture(intake=intake, session_number="01", tech_stack="python/core",
                                     allowed_scope="phạm vi cho phép X", forbidden_scope="phạm vi cấm Y")
    for prompt in llm.prompts:
        assert "QUY TẮC CỦA SKILL slide_deck" in prompt
        assert "phạm vi cho phép X" in prompt and "phạm vi cấm Y" in prompt
    assert "notes: 1-3 sentences" not in llm.prompts[1] and "phut]" not in llm.prompts[1]
