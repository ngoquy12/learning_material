"""--domain none: bài tập về nhà, slide và chuỗi dự phòng dùng lời văn trung tính; domain auto giữ nguyên."""
import pytest

from agents.creators.homework_creator import _fallback_de_bai
from core import domain_knowledge as dk
from core.prompts import render_prompt

LEVELS = ("co_ban", "chuyen_sau", "phan_tich", "sang_tao")
NEUTRAL_PHRASE = "bám đúng ví dụ và nội dung của buổi/lesson trong PM"


@pytest.fixture(autouse=True)
def _reset_mode():
    dk.set_domain_mode("auto")
    yield
    dk.set_domain_mode("auto")


def _forbidden_tokens():
    tokens = []
    for info in dk.BUSINESS_DOMAINS.values():
        tokens += [info["domain_id"], info["name_vi"], *info["entities"]]
    return tokens


def _assert_clean(text):
    for tok in _forbidden_tokens():
        assert tok not in text, tok
    assert "NONE" not in text
    assert "trong domain" not in text.lower()


def _hw(domain, non_code, level):
    return render_prompt("homework_creator.j2", dict(
        idx=2, total_exercises=15, level_name="L", pdf_level=level, chosen_domain=domain,
        session_id="S1", session_title="T", tech_stack="Python", previous_lessons_text="p",
        forbidden_scope="f", domain_rules_text="RULES", is_non_code_subject=non_code))


@pytest.mark.parametrize("non_code", [True, False])
@pytest.mark.parametrize("level", LEVELS)
def test_mau_bai_tap_none_trung_tinh(non_code, level):
    out = _hw("NONE", non_code, level)
    _assert_clean(out)
    assert "trong domain" not in out
    assert NEUTRAL_PHRASE in out


def test_mau_slide_stage1_none_khong_nhac_domain():
    from agents.creators.slide_deck_creator import SlideDeckCreatorAgent

    class Capture:
        prompts = []

        def complete(self, prompt):
            self.prompts.append(prompt)
            return "{}"

    llm = Capture()
    SlideDeckCreatorAgent(llm_client=llm)._stage1_content_intake(
        session_title="S", course_name="C", session_number="1", tech_stack="Python",
        lessons=[{"title": "a", "content": "b"}], domain_context=None)
    _assert_clean(llm.prompts[0])
    assert "Business Domain Context" not in llm.prompts[0]


@pytest.mark.parametrize("non_code", [True, False])
@pytest.mark.parametrize("level", LEVELS)
def test_chuoi_du_phong_none_trung_tinh(non_code, level):
    out = _fallback_de_bai(level, "Python", "NONE", 3, is_non_code=non_code)
    _assert_clean(out)
    assert "Trong hệ thống" not in out and "trong hệ thống" not in out
    assert NEUTRAL_PHRASE in out


@pytest.mark.parametrize("non_code", [True, False])
@pytest.mark.parametrize("level", LEVELS)
def test_domain_auto_giu_nguyen(non_code, level):
    out = _hw("SHOPEE_FOOD", non_code, level)
    assert "domain: SHOPEE_FOOD." in out
    assert NEUTRAL_PHRASE not in out
    fb = _fallback_de_bai(level, "Python", "SHOPEE_FOOD", 3, is_non_code=non_code)
    assert "hệ thống SHOPEE_FOOD" in fb and NEUTRAL_PHRASE not in fb


def test_hau_kiem_khong_bat_nhac_domain_khi_none():
    assert dk.text_mentions_domain("bài tập bất kỳ", "NONE") is True
    assert dk.domain_markers("NONE") == []


@pytest.mark.parametrize("tech", ["Python", "Agile Scrum"])
def test_bai_tong_hop_tren_lop_none_trung_tinh_con_auto_giu_nguyen(monkeypatch, tech):
    from agents.creators import homework_creator as hc

    prompts = []

    def fake_llm(*args, **kwargs):
        prompts.append(str(kwargs.get("user_prompt", args[1] if len(args) > 1 else "")))
        return ""

    monkeypatch.setattr(hc, "call_llm", fake_llm)
    none_out = hc.generate_inclass_synthesis_exercise("S1", "Tiêu đề", tech, chosen_domain="NONE")
    auto_out = hc.generate_inclass_synthesis_exercise("S1", "Tiêu đề", tech, chosen_domain="SHOPEE_FOOD")
    assert "NONE" not in prompts[0] + none_out
    assert NEUTRAL_PHRASE in prompts[0]
    assert "Lĩnh vực nghiệp vụ doanh nghiệp: SHOPEE_FOOD" in prompts[1]
    assert "NONE" not in none_out
    if tech == "Python":
        assert "SHOPEE_FOOD" in auto_out


def test_tieu_de_bai_tap_none_khong_in_ma_none():
    from agents.creators.homework_creator import _exercise_title

    assert _exercise_title(3, "NONE", "Hiểu") == "Bài tập 3 (Hiểu)"
    assert _exercise_title(3, "GRAB_RIDE", "Hiểu") == "Bài tập 3: GRAB_RIDE (Hiểu)"
