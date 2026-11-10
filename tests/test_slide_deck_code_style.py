"""Slide bài giảng: stage 2 phải qua chuẩn mã nguồn (định danh tiếng Anh) và deck_lint của skill; sai thì sinh lại kèm phản hồi cụ thể."""
import copy
import json
from pathlib import Path

from agents.creators.slide_deck_creator import SlideDeckCreatorAgent
from core.harness.gates._skill_loader import load_skill_script

REPO = Path(__file__).resolve().parent.parent
LINT = load_skill_script("slide_deck", "deck_lint")
BASE = LINT.load_slides(REPO / "goi_ky_nang_hoc_lieu" / "skills" / "slide_deck" / "reference" / "example_slides.json")
CODE_SLIDE = 3  # code_right_card trong bộ mẫu


def deck(snippet: str) -> dict:
    slides = copy.deepcopy(BASE)
    slides[CODE_SLIDE]["code_snippet"] = snippet
    return {"slides": slides}


BAD = deck("def tinh_tong(danh_sach):\n    return sum(danh_sach)")
GOOD = deck("def total_score(scores):\n    return sum(scores)")


class FakeLLM:
    def __init__(self, replies):
        self.replies = list(replies)
        self.prompts = []

    def complete(self, prompt):
        self.prompts.append(prompt)
        return json.dumps(self.replies.pop(0), ensure_ascii=False)


def run(agent):
    return agent._stage2_with_code_style(intake={"knowledge_parts": []}, session_number="01", tech_stack="python/core", session_title="Tổng quan")


def test_sinh_lai_khi_code_slide_dat_ten_tieng_viet():
    llm = FakeLLM([BAD, GOOD])
    agent = SlideDeckCreatorAgent(llm_client=llm)
    slides = run(agent)
    assert slides[CODE_SLIDE]["code_snippet"].startswith("def total_score")
    assert len(llm.prompts) == 2
    assert "tinh_tong" in llm.prompts[1] and "danh_sach" in llm.prompts[1]
    assert "CHUẨN MÃ NGUỒN" in llm.prompts[0]


def test_het_luot_thu_van_tra_ve_ban_cuoi_va_ghi_nhan_loi():
    llm = FakeLLM([BAD, BAD, BAD])
    agent = SlideDeckCreatorAgent(llm_client=llm)
    slides = run(agent)
    assert slides[CODE_SLIDE]["code_snippet"].startswith("def tinh_tong")
    assert len(llm.prompts) == 3
    assert agent.code_style_issues and "tinh_tong" in agent.code_style_issues[0]


def test_khong_sinh_lai_khi_ten_tieng_anh():
    llm = FakeLLM([GOOD])
    agent = SlideDeckCreatorAgent(llm_client=llm)
    run(agent)
    assert len(llm.prompts) == 1 and agent.code_style_issues == [] and agent.deck_lint_issues == []


def test_sinh_lai_khi_deck_lint_co_loi_va_phan_hoi_neu_dung_loi():
    short_notes = copy.deepcopy(GOOD)
    short_notes["slides"][4]["notes"] = "Đi từng bước. [~3 phut]"
    llm = FakeLLM([short_notes, GOOD])
    agent = SlideDeckCreatorAgent(llm_client=llm)
    slides = run(agent)
    assert len(llm.prompts) == 2
    assert "LỖI KIỂM TRA SLIDE" in llm.prompts[1]
    assert "slide 5" in llm.prompts[1] and "[~N phút]" in llm.prompts[1] and "3-5 câu" in llm.prompts[1]
    assert slides[4]["notes"] != "Đi từng bước. [~3 phut]"
    assert agent.deck_lint_issues == []


def test_het_luot_deck_lint_van_loi_thi_ghi_nhan_de_danh_dau_can_duyet_tay():
    bad = copy.deepcopy(GOOD)
    bad["slides"][4]["notes"] = "Một câu thôi. [~3 phút]"
    llm = FakeLLM([bad, bad, bad])
    agent = SlideDeckCreatorAgent(llm_client=llm)
    run(agent)
    assert len(llm.prompts) == SlideDeckCreatorAgent.MAX_STAGE2_ATTEMPTS == 3
    assert any("slide 5" in m and "notes" in m for m in agent.deck_lint_issues)
