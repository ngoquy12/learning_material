"""Ngân sách số từ theo từng mục của bài đọc và nút mẫu luôn có type."""
import re
from pathlib import Path

from bs4 import BeautifulSoup

from core import reading_budget as rb
from core.prompts import render_prompt

TEMPLATES = Path(__file__).resolve().parent.parent / "templates" / "html"


def test_ty_le_5_muc_tong_bang_1():
    assert len(rb.SECTION_WORD_SHARES) == 5
    assert abs(sum(rb.SECTION_WORD_SHARES) - 1.0) < 1e-9


def test_gioi_han_tung_muc_hop_le():
    budgets = rb.section_word_budgets()
    assert sorted(budgets) == [1, 2, 3, 4, 5]
    assert all(v > 0 and v % 10 == 0 for v in budgets.values())
    assert sum(budgets.values()) <= rb.READING_WORD_MAX


def test_gioi_han_tinh_theo_word_max_tuy_chon():
    budgets = rb.section_word_budgets(1000)
    assert sum(budgets.values()) <= 1000
    assert budgets[2] > budgets[1]


def _render(**extra):
    ctx = dict(
        section1_title="S1", section2_title="S2", tech_stack="x", image_skill="", allowed_scope="",
        forbidden_scope="", chosen_domain="NONE", domain_prompt_block="", reading_minutes=15,
        word_min=rb.READING_WORD_MIN, word_max=rb.READING_WORD_MAX, word_cap=rb.READING_WORD_CAP,
        section_budgets=rb.section_word_budgets(),
    )
    ctx.update(extra)
    return render_prompt("prompts/reading_master_prompt.j2", ctx)


def test_prompt_bai_doc_chua_du_5_gioi_han_muc():
    budgets = rb.section_word_budgets()
    for extra in ({}, {"is_non_code_subject": True}, {"is_orientation_lesson": True, "orientation_guideline": "g"}):
        out = _render(**extra)
        for k, n in budgets.items():
            assert re.search(rf"Mục {k} tối đa {n} từ", out), (k, n, extra)
        assert "60 từ" in out


def test_contract_nhanh_dinh_huong_trong_creator_co_gioi_han_muc():
    import inspect
    from agents.creators import reading_creator

    src = inspect.getsource(reading_creator)
    assert "section_word_budgets" in src
    assert "budget_instruction" in src


def test_thong_diep_rut_gon_nen_muc_vuot_nhieu_nhat():
    from core.validators.reading_validator import shrink_feedback

    sections = "".join(
        f'<section id="section-{i}">' + ("từ " * n) + "</section>"
        for i, n in zip(range(1, 6), (100, 100, 100, 100, 900))
    )
    msg = shrink_feedback(2500, html=f"<body>{sections}</body>")
    assert "Mục 5" in msg and "900" in msg
    # Không tách được HTML thì giữ nguyên thông điệp cũ.
    plain = shrink_feedback(2500, html="<p>không có mục</p>")
    assert plain == shrink_feedback(2500)
    assert "Mục 5" not in plain


def test_do_tu_tung_muc_tu_html():
    html = '<section id="section-1">a b c</section><section id="section-2">d e</section>'
    assert rb.measure_section_words(html) == {1: 3, 2: 2}
    assert rb.measure_section_words("<p>x</p>") == {}


def test_moi_nut_trong_mau_bai_doc_co_type():
    for name in ("reading_master.html.j2", "reading.html"):
        text = (TEMPLATES / name).read_text(encoding="utf-8")
        text = re.sub(r"\{[%{#].*?[%}#]\}", "", text, flags=re.DOTALL)  # bỏ cú pháp jinja
        soup = BeautifulSoup(text, "html.parser")
        buttons = soup.find_all("button")
        assert buttons, name
        missing = [b.get("id") or b.get_text(strip=True)[:20] for b in buttons if not b.get("type")]
        assert not missing, (name, missing)
