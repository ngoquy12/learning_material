"""Slide bài giảng: code trong outline phải đặt tên bằng tiếng Anh; sai thì sinh lại kèm phản hồi."""
import json

from agents.creators.slide_deck_creator import SlideDeckCreatorAgent

BAD = {"slides": [{"id": 1, "type": "code_right_card", "h1": "Đếm bước", "code_title": "Tổng điểm", "lang_tag": "python",
                   "code_snippet": "def tinh_tong(danh_sach):\n    return sum(danh_sach)", "card_items": ["Một vòng lặp"]}]}
GOOD = {"slides": [{"id": 1, "type": "code_right_card", "h1": "Đếm bước", "code_title": "Tổng điểm", "lang_tag": "python",
                    "code_snippet": "def total_score(scores):\n    return sum(scores)", "card_items": ["Một vòng lặp"]}]}


class FakeLLM:
    def __init__(self, replies):
        self.replies = list(replies)
        self.prompts = []

    def complete(self, prompt):
        self.prompts.append(prompt)
        return json.dumps(self.replies.pop(0), ensure_ascii=False)


def test_sinh_lai_khi_code_slide_dat_ten_tieng_viet():
    llm = FakeLLM([BAD, GOOD])
    agent = SlideDeckCreatorAgent(llm_client=llm)
    slides = agent._stage2_with_code_style(intake={"knowledge_parts": []}, session_number="01", tech_stack="python/core", session_title="Tổng quan")
    assert slides[0]["code_snippet"].startswith("def total_score")
    assert len(llm.prompts) == 2
    assert "tinh_tong" in llm.prompts[1] and "danh_sach" in llm.prompts[1]
    assert "CHUẨN MÃ NGUỒN" in llm.prompts[0]


def test_het_luot_thu_van_tra_ve_ban_cuoi_va_ghi_nhan_loi():
    llm = FakeLLM([BAD, BAD, BAD])
    agent = SlideDeckCreatorAgent(llm_client=llm)
    slides = agent._stage2_with_code_style(intake={"knowledge_parts": []}, session_number="01", tech_stack="python/core", session_title="Tổng quan")
    assert slides[0]["code_snippet"].startswith("def tinh_tong")
    assert len(llm.prompts) == 3
    assert agent.code_style_issues and "tinh_tong" in agent.code_style_issues[0]


def test_khong_sinh_lai_khi_ten_tieng_anh():
    llm = FakeLLM([GOOD])
    agent = SlideDeckCreatorAgent(llm_client=llm)
    agent._stage2_with_code_style(intake={"knowledge_parts": []}, session_number="01", tech_stack="python/core", session_title="Tổng quan")
    assert len(llm.prompts) == 1 and agent.code_style_issues == []
