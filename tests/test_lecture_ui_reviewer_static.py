"""lecture_ui_reviewer: prompt khớp template (cột 5/7), style cấm lấy từ skill slide_html, quét chữ IN HOA và cỡ chữ."""
import importlib

from agents.lecture_ui_reviewer_agent import ClassroomLectureUIReviewerAgent, LECTURE_UI_REVIEW_PROMPT, banned_style_tokens
from core.harness.gates._skill_loader import load_skill_script

find = ClassroomLectureUIReviewerAgent.static_style_findings


def test_prompt_dung_cot_5_7_nhu_template():
    assert "xl:col-span-5" in LECTURE_UI_REVIEW_PROMPT and "xl:col-span-7" in LECTURE_UI_REVIEW_PROMPT
    assert "xl:col-span-4" not in LECTURE_UI_REVIEW_PROMPT and "xl:col-span-8" not in LECTURE_UI_REVIEW_PROMPT


def test_danh_sach_style_cam_la_cua_skill_slide_html():
    skill = load_skill_script("slide_html", "check_slides_html")
    assert banned_style_tokens() == tuple(skill.BANNED_STYLE)
    assert any("glass-card" in m for m in find('<div class="glass-card">x</div>'))
    assert any("blur(" in m for m in find("<style>.a{filter: blur(4px)}</style>"))


def test_quet_chu_in_hoa_va_co_chu_nho():
    assert any("IN HOA" in m for m in find('<span class="uppercase">Nhãn</span>'))
    assert any("IN HOA" in m for m in find("<p>KHÁI NIỆM VÀ CÚ PHÁP</p>"))
    assert any("nhỏ hơn" in m and "10px" in m for m in find('<span class="text-[10px]">x</span>'))
    assert find("<p>Khái niệm và cú pháp</p>") == []


def test_agent_ghi_ro_chi_danh_cho_nguoi_van_hanh():
    module = importlib.import_module("agents.lecture_ui_reviewer_agent")  # `agents` đã xuất bản thể hiện cùng tên
    assert "CHỈ DÀNH CHO NGƯỜI VẬN HÀNH" in module.__doc__
