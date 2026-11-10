"""Thống nhất skill và pipeline cho nhóm bài đọc: khối PIPELINE-RULES, một nguồn từ cấm, bỏ dự phòng cứng."""
import inspect
import re
from pathlib import Path

import pytest

from core import reading_budget as rb
from core.harness.text_rules import BANNED_PHRASES, BANNED_WORDS, find_emoji
from core.prompts import render_prompt
from core.skills import load_pipeline_rules

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "goi_ky_nang_hoc_lieu" / "skills"


def _prompt(**extra):
    ctx = dict(
        section1_title="S1", section2_title="S2", tech_stack="javascript", image_skill="", allowed_scope="",
        forbidden_scope="", chosen_domain="NONE", domain_prompt_block="", reading_minutes=15,
        word_min=rb.READING_WORD_MIN, word_max=rb.READING_WORD_MAX,
        section_budgets=rb.section_word_budgets(),
    )
    ctx.update(extra)
    return render_prompt("prompts/reading_master_prompt.j2", ctx)


# ---------- 1. Khối PIPELINE-RULES của skill ----------

def test_skill_bai_doc_co_khoi_quy_tac_va_khoi_cau_hoi():
    for skill in ("reading_generator", "reading_questions_generator"):
        assert load_pipeline_rules(skill), skill


def test_khoi_quy_tac_bai_doc_khop_ngan_sach_tung_muc():
    rules = load_pipeline_rules("reading_generator")
    split = "/".join(str(n) for n in rb.section_word_budgets().values())
    assert split in rules, split
    assert f"{rb.READING_WORD_MIN}-{rb.READING_WORD_MAX}" in rules.replace(".", "").replace(",", "") or (
        f"{rb.READING_WORD_MIN:,}-{rb.READING_WORD_MAX:,}" in rules
    )


def test_khoi_quy_tac_nap_du_tu_cam_tu_nguon_chung():
    rules = load_pipeline_rules("reading_generator")
    assert "{{" not in rules
    for w in (*BANNED_WORDS, *BANNED_PHRASES):
        assert w in rules, w


def test_skill_khong_chep_tay_danh_sach_tu_cam():
    text = (SKILLS / "reading_generator" / "SKILL.md").read_text(encoding="utf-8")
    m = re.search(r"Banned words:\s*([^\n]+?)\.\s", text + " ")
    assert m is None or "{{" in m.group(1)


def test_prompt_bai_doc_nhan_khoi_quy_tac_va_code_style():
    out = _prompt()
    assert "QUY TẮC CỦA SKILL reading_generator" in out
    assert "CHUẨN MÃ NGUỒN" in out  # code_style_prompt_block, qua cơ chế render_prompt
    assert out.count("CHUẨN MÃ NGUỒN") == 1


def test_prompt_cau_hoi_bai_doc_nhan_khoi_quy_tac_va_code_style():
    out = render_prompt("reading_questions_system.j2", {"tech_stack": "javascript"})
    assert "QUY TẮC CỦA SKILL reading_questions_generator" in out
    assert out.count("CHUẨN MÃ NGUỒN") == 1


# ---------- 5. Prompt: mẫu, viewBox, không lặp quy tắc của skill ----------

def test_prompt_khong_con_mau_bi_sao_chep():
    out = _prompt()
    assert "Ví dụ 3.1: Cơ bản" not in out
    assert "Tại sao cần dùng hàm" not in out
    assert "0 0 800 250" not in out


def test_prompt_viewbox_ty_le_16_9():
    out = _prompt()
    m = re.search(r'viewBox=\\"0 0 (\d+) (\d+)\\"', out)
    assert m, "schema diagram_svg phải có viewBox"
    w, h = int(m.group(1)), int(m.group(2))
    assert abs(w / h - 16 / 9) < 0.02


def test_prompt_khong_emoji_va_khong_lap_quy_tac_cua_skill():
    base = _prompt()
    # phần prompt trước khối skill không được chứa emoji (kể cả emoji nêu làm ví dụ cấm)
    head = base.split("=== QUY TẮC CỦA SKILL")[0]
    assert find_emoji(head) == []
    for w in BANNED_WORDS:
        assert w not in head.lower(), w
    assert "BAN ON UNNECESSARY ITALIC" not in head
    assert "MANDATORY SENTENCE ENDING PERIOD" not in head


def test_ten_muc_trong_prompt_khop_tieu_de_bo_dung():
    out = _prompt()
    assert "5. Tài liệu tham khảo & Câu hỏi ôn tập" in out
    assert "Self-Test" not in out.split("=== QUY TẮC CỦA SKILL")[0].split("<h2>5.")[1][:60]


def test_tieu_de_muc_1_mac_dinh_tong_quat():
    src = inspect.getsource(__import__("agents.creators.reading_creator", fromlist=["x"]))
    assert "Tại sao cần học {lesson_title}" not in src


# ---------- 2. Một nguồn từ cấm ----------

def test_khong_con_danh_sach_cuc_bo():
    from core.renderers.reading import html_sanitizer
    from core.validators import reading_validator, visual_linter

    assert "banned_buzzwords" not in inspect.getsource(reading_validator)
    assert "banned_ai_words" not in inspect.getsource(visual_linter)
    assert "text_rules" in inspect.getsource(visual_linter)
    assert tuple(html_sanitizer.FORBIDDEN_AI_CLICHES) == tuple(BANNED_WORDS)


PAGE_OK = (
    '<html><body><section id="section-1"><p>' + ("từ " * 20) + "</p></section>"
    '<section id="section-2"><h3 id="sec-2-1">2.1. A</h3><p>viz-line-1</p></section>'
    '<section id="section-3"><h3>3.1. A</h3><pre><code>x</code></pre><h3>3.2. B</h3><h3>3.3. C</h3></section>'
    '<section id="section-4"><p>ok</p></section>'
    '<section id="section-5"><a href="https://example.org/doc">Tài liệu</a></section>'
    + "<p>" + ("nội dung dài " * 60) + "</p></body></html>"
)


@pytest.mark.parametrize("word", ["làm chủ", "giải mã", "hành trình", "chinh phục", "bảo bối"])
def test_validator_bat_tu_cam_cua_skill(word):
    from core.validators.reading_validator import validate_reading_material

    html = PAGE_OK.replace("ok</p>", f"{word} kiến thức.</p>")
    ok, errs = validate_reading_material(html, {"tech_stack": "javascript", "skip_size_check": True})
    assert any(word in e for e in errs), errs


def test_validator_khong_bat_tu_cam_trong_class_hay_id():
    from core.validators.reading_validator import validate_reading_material

    html = PAGE_OK.replace('<p>ok</p>', '<div class="gotcha-box" id="anti-pattern-x"><p>ok</p></div>')
    ok, errs = validate_reading_material(html, {"tech_stack": "javascript", "skip_size_check": True})
    assert not any("gotcha" in e or "anti-pattern" in e for e in errs), errs


def test_cong_bat_tu_cam(tmp_path):
    from core.harness.gates.reading import check_reading
    from core.harness.options import VerifyOptions

    fixture = (ROOT / "tests" / "fixtures" / "harness" / "reading_ok.html").read_text(encoding="utf-8")
    p = tmp_path / "Lesson 01 - Demo" / "Bài đọc" / "reading.html"
    p.parent.mkdir(parents=True)
    p.write_text(fixture.replace("</body>", "<p>Hãy làm chủ vòng lặp nhé.</p></body>"), encoding="utf-8")
    r = check_reading(p, VerifyOptions())
    errs = [f.message for f in r.findings if f.severity == "error"]
    assert r.status == "fail"
    assert any("làm chủ" in m for m in errs) and any("nhé" in m for m in errs), errs
    # mỗi từ chỉ báo một lần dù cổng có hai đường kiểm
    assert sum("làm chủ" in m for m in errs) == 1


# ---------- 3. visual_linter: 2.4 không bắt buộc cho môn không code / biến thể mô phỏng Mục 3 ----------

def _linter(content, **meta):
    from core.validators.visual_linter import validate_html_visual_layout

    return validate_html_visual_layout(content, {"skip_size_check": True, **meta})[1]


PAGE_NO_24 = '<section id="section-2"><h3 id="sec-2-1">2.1. A</h3></section><section id="section-3"><h3>3.1</h3></section>'


def test_linter_van_doi_2_4_voi_mon_lap_trinh():
    assert any("Section 2.4" in e for e in _linter(PAGE_NO_24, tech_stack="javascript"))


def test_linter_bo_2_4_cho_mon_khong_code():
    assert not any("Section 2.4" in e for e in _linter(PAGE_NO_24, tech_stack="agile"))


def test_linter_bo_2_4_khi_muc_3_co_mo_phong():
    page = (
        '<section id="section-2"><h3 id="sec-2-1">2.1. A</h3></section>'
        '<section id="section-3"><h3>3.1</h3><div class="l1_sim"><button type="button">Chạy</button></div></section>'
    )
    assert not any("Section 2.4" in e for e in _linter(page, tech_stack="javascript"))


def test_linter_dung_chung_bo_dem_tu_cam():
    errs = _linter("<p>" + "x " * 5 + "giải mã dữ liệu</p>", tech_stack="javascript")
    assert any("giải mã" in e for e in errs)


# ---------- 8. Kiểm bổ sung chạy lúc sinh bài (đường reviewer) ----------

def test_validator_chay_kiem_bo_sung_khi_bat_co_sinh_bai():
    from core.validators.reading_validator import validate_reading_material

    html = PAGE_OK.replace("<p>ok</p>", '<p>ok</p><button id="b">Nút</button>')
    meta = {"tech_stack": "javascript", "skip_size_check": True}
    _, plain = validate_reading_material(html, meta)
    assert not any("type" in e for e in plain)
    _, strict = validate_reading_material(html, {**meta, "enforce_word_budget": True})
    assert any('type="button"' in e for e in strict), strict


def test_kiem_bo_sung_khong_chay_hai_lan_trong_cong(tmp_path):
    from core.harness.gates.reading import check_reading
    from core.harness.options import VerifyOptions

    fixture = (ROOT / "tests" / "fixtures" / "harness" / "reading_ok.html").read_text(encoding="utf-8")
    p = tmp_path / "Lesson 01 - Demo" / "Bài đọc" / "reading.html"
    p.parent.mkdir(parents=True)
    p.write_text(fixture.replace("</body>", '<button id="zz">Nút</button></body>'), encoding="utf-8")
    r = check_reading(p, VerifyOptions())
    assert sum('type="button"' in f.message for f in r.findings) == 1


def test_placeholder_noi_dung_dang_cap_nhat_bi_chan():
    from core.harness.gates._skill_loader import load_skill_script

    errs, _ = load_skill_script("reading_generator", "check_reading").extra_checks("<p>Nội dung đang được cập nhật...</p>")
    assert any("chưa kết xuất" in e or "giữ chỗ" in e for e in errs)


# ---------- 12. Ngân sách từng mục: cảnh báo ----------

def test_canh_bao_ngan_sach_tung_muc():
    budgets = rb.section_word_budgets()
    html = "".join(
        f'<section id="section-{k}">' + ("từ " * (n * 2 if k == 3 else 5)) + "</section>"
        for k, n in budgets.items()
    )
    warns = rb.section_budget_warnings(html)
    assert len(warns) == 1 and "Mục 3" in warns[0]
    assert rb.section_budget_warnings("<p>không có mục</p>") == []


def test_cong_dua_canh_bao_ngan_sach_muc_len_muc_warning(tmp_path):
    from core.harness.gates.reading import check_reading
    from core.harness.options import VerifyOptions

    fixture = (ROOT / "tests" / "fixtures" / "harness" / "reading_ok.html").read_text(encoding="utf-8")
    p = tmp_path / "Lesson 01 - Demo" / "Bài đọc" / "reading.html"
    p.parent.mkdir(parents=True)
    p.write_text(fixture, encoding="utf-8")
    r = check_reading(p, VerifyOptions())
    measured = rb.measure_section_words(fixture)
    budgets = rb.section_word_budgets()
    expected = [k for k, n in measured.items() if k in budgets and n > budgets[k] * rb.SECTION_BUDGET_TOLERANCE]
    got = [f for f in r.findings if re.search(r"Mục \d: .*vượt", f.message)]
    assert len(got) == len(expected)
    assert all(f.severity == "warning" for f in got)


# ---------- 10. Không có dự phòng cứng ----------

def test_tham_khao_khong_bia_url():
    from core.renderers.reading import html_sanitizer
    from core.renderers.reading_renderer import assemble_reading_html

    assert html_sanitizer.sanitize_references([], "python") == []
    assert not hasattr(html_sanitizer, "CANONICAL_DOC_LINKS")
    assert "docs.python.org" not in inspect.getsource(__import__("core.renderers.reading_renderer", fromlist=["x"]))
    html = assemble_reading_html({"sec1_html": "<p>a</p>", "sec2_html": "<p>b</p>", "sec3_html": "<p>c</p>", "sec4_html": "<p>d</p>"},
                                 {"tech_stack": "javascript", "lesson_title": "T"})
    assert "docs.python.org" not in html


def test_validator_doi_lien_ket_tham_khao_that():
    from core.validators.reading_validator import validate_reading_material

    html = PAGE_OK.replace('<a href="https://example.org/doc">Tài liệu</a>', "<p>Không có</p>")
    _, errs = validate_reading_material(html, {"tech_stack": "javascript", "skip_size_check": True, "enforce_word_budget": True})
    assert any("tài liệu tham khảo" in e.lower() for e in errs), errs


def test_cau_hoi_bai_doc_khong_con_du_lieu_du_phong():
    from agents.creators import reading_questions_creator as rqc

    assert not hasattr(rqc, "_build_offline_fallback_reading_data")


def test_cau_hoi_bai_doc_bao_loi_ro_khi_llm_khong_tra_json(monkeypatch):
    from agents.creators import reading_questions_creator as rqc

    monkeypatch.setattr(rqc, "call_llm", lambda *a, **k: "khong phai json")
    monkeypatch.setattr(rqc, "log_agent_tokens", lambda *a, **k: None)
    state = {"session_id": "S", "lesson_id": "L", "tech_stack": "javascript", "html_content": "<article><pre><code>let a = 1;</code></pre></article>",
             "core_ssot": {"session_title": "T"}}
    with pytest.raises(RuntimeError, match="câu hỏi bài đọc"):
        rqc.reading_questions_creator_agent(state)


def test_cau_hoi_bai_doc_thieu_bai_doc_bao_loi_ro(monkeypatch):
    from agents.creators import reading_questions_creator as rqc

    monkeypatch.setattr(rqc, "_extract_real_reading_content", lambda state: ("", []))
    state = {"session_id": "S", "lesson_id": "L", "tech_stack": "javascript", "core_ssot": {"session_title": "T"}}
    with pytest.raises(RuntimeError, match="reading.html"):
        rqc.reading_questions_creator_agent(state)


# ---------- 11. session_reading_compiler: lưu trữ ----------

def test_session_reading_compiler_danh_dau_luu_tru():
    text = (SKILLS / "session_reading_compiler" / "SKILL.md").read_text(encoding="utf-8")
    head = text.split("---", 2)[1]
    assert "ARCHIVED" in head.upper()
    assert "operator-only" in text.lower()


# ---------- Thư mục có dấu (planner / spec_init) ----------

def test_planner_dung_ten_thu_muc_co_dau():
    src = (ROOT / "core" / "harness" / "planner.py").read_text(encoding="utf-8")
    assert '"Bài đọc"' in src and '"Câu hỏi bài đọc"' in src
    assert '"Bai doc"' not in src and '"Cau hoi bai doc"' not in src


@pytest.mark.parametrize("reading_dir,question_dir", [("Bài đọc", "Câu hỏi bài đọc"), ("Bai doc", "Cau hoi bai doc")])
def test_nhan_ra_ca_ten_thu_muc_co_dau_va_khong_dau(tmp_path, reading_dir, question_dir):
    from core.harness.planner import resolve_target

    lesson = tmp_path / "Session 01 - A" / "Lesson 01 - B"
    (lesson / reading_dir).mkdir(parents=True)
    (lesson / reading_dir / "reading.html").write_text("x", encoding="utf-8")
    (lesson / question_dir).mkdir()
    assert resolve_target(tmp_path, ["Session 01 - A", "Lesson 01 - B", "Bài đọc", "reading.html"]) is not None
    assert resolve_target(tmp_path, ["Session 01 - A", "Lesson 01 - B", "Câu hỏi bài đọc"]) is not None
