"""Prompt và JSON bài đọc KS26: trường mới, hồ sơ môn, và dạng HTML prompt yêu cầu phải qua được bộ kiểm."""
import contextlib
import io
import json
import re
from pathlib import Path

import pytest
from bs4 import BeautifulSoup

from agents.creators import reading_creator
from core import reading_budget as rb
from core.prompts import render_prompt
from core.validators.reading_validator import ks26_structure_errors

ROOT = Path(__file__).resolve().parent.parent
PARTS = [
    {"title": t, "summary": "Ý chính.", "html": "<p>Nội dung [chi tiết].</p>"}
    for t in ("Môn học này học gì", "Học xong bạn làm được gì", "Lợi ích cho bạn")
]
LEARN = {"prompt": "Hãy đặt ba câu hỏi về vòng lặp, không đưa lời giải.", "verify": "Chạy lại ví dụ 3.1 rồi so kết quả."}
SUMMARIES = [f"Áp dụng mục 2.{n}: tra đơn." for n in (1, 2, 3)]


def answer(prompt: str, **extra) -> dict:
    """Câu trả lời giả dùng nguyên văn khung HTML mà prompt yêu cầu."""
    example = "".join(
        f'<h3 id="sec-3-{n}">3.{n}. Tra đơn {n}</h3><p>Áp dụng mục 2.{n}: tra một mã đơn.</p>'
        '<div class="p-4 rounded-xl border border-sky-200 bg-sky-50/60"><p>Yêu cầu bài toán: tìm mã.</p></div>'
        '<pre><code class="language-python">print(1)</code></pre>' for n in (1, 2, 3)
    )
    return {
        "section1_title": "Tra cứu đơn hàng", "section2_title": "Vòng lặp", "problem_html": "<p>Cửa hàng tra đơn.</p>",
        "knowledge_html": "".join(
            f'<h3 id="sec-2-{n}">2.{n}. Ý {n}</h3><pre><code class="language-python">total = {n}</code></pre>' for n in (1, 2, 3)),
        "interactive_visualizer": {
            "is_applicable": True, "title": "2.4. Mô phỏng cơ chế vận hành từng bước", "explanation": "Theo dõi biến.",
            "code_lines": ["x = 1"], "variables": [{"name": "x", "label": "x"}],
            "steps": [{"line": 1, "ram": {"x": "1"}, "log": "<div>x</div>"}]},
        "example_html": example, "notes_html": mistake_form(prompt),
        "references": [{"title": "Python", "url": "https://docs.python.org/3/"}],
        "self_test_questions": [{"question": "Kết quả là gì?", "options": ["A. 1", "B. 2", "C. 3", "D. 4"],
                                 "correct_idx": "A", "explanation": "In ra 1."}] * 2,
        "learn_with_ai": LEARN, "example_summaries": SUMMARIES, **extra,
    }


def mistake_form(prompt: str) -> str:
    """Khung một lỗi thường gặp chép từ prompt (không lấy phần khối quy tắc của skill)."""
    head = prompt.split("=== QUY TẮC CỦA SKILL")[0]
    return re.search(r"MISTAKE FORM:\n(.*?)\nEND OF FORM", head, re.S).group(1)


@pytest.fixture
def generate(monkeypatch, tmp_path):
    def run(raw=None, tech_stack="python", **state):
        seen = {}

        def fake_llm(system_prompt, user_prompt, **kwargs):
            seen.update(system=system_prompt, user=user_prompt)
            return raw if raw is not None else json.dumps(answer(system_prompt, **extra), ensure_ascii=False)

        def fake_assemble(payload, metadata):
            seen["payload"] = payload
            return real_assemble(payload, metadata)

        extra = state.pop("answer_extra", {})
        monkeypatch.setattr(reading_creator, "call_llm", fake_llm)
        monkeypatch.setattr(reading_creator, "assemble_reading_html", fake_assemble)
        monkeypatch.setattr("agents.creator_agents.get_lesson_dir", lambda s: tmp_path)
        monkeypatch.setattr("agents.creators.common_utils.generate_image_api", lambda *a, **k: False)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            seen["html"] = reading_creator.generate_reading_html(
                session_id="Session 01", lesson_id="Lesson 01", lesson_title="Vòng lặp", lesson_details="Duyệt danh sách",
                expected_output="", tech_stack=tech_stack,
                state={"session_id": "Session 01", "lesson_id": "Lesson 01", "session_kind": "THEORY",
                       "course_roadmap": "Session 01: Vòng lặp", **state})
        seen["log"] = out.getvalue()
        return seen

    real_assemble = reading_creator.assemble_reading_html
    return run


def prompt_for(**extra) -> str:
    return render_prompt("prompts/reading_master_prompt.j2", {"tech_stack": "python", **extra})


# ---------- prompt ----------

def test_first_lesson_prompt_has_orientation_schema():
    first, other = prompt_for(is_first_lesson=True), prompt_for()
    assert '"orientation_parts"' in first and "orientation_parts" not in other
    for title in (p["title"] for p in PARTS):
        assert title in first
    # Buổi khai báo Định hướng đi luồng riêng, không có khối định hướng thứ hai.
    assert "orientation_parts" not in prompt_for(is_first_lesson=True, is_orientation_lesson=True)
    for text in (first, other):
        assert '"learn_with_ai"' in text and '"example_summaries"' in text


def test_schema_co_dung_so_cau_tu_kiem_tra():
    schema = prompt_for().split("=== QUY TẮC CỦA SKILL")[0].split('"self_test_questions": [')[1]
    assert schema.count('"question"') == rb.SELF_TEST_COUNT


@pytest.mark.parametrize("first", [False, True])
def test_prompt_nguoi_dung_neu_tran_va_so_cau(generate, first):
    seen = generate(is_first_lesson=first)
    cap = rb.READING_WORD_CAP_FIRST if first else rb.READING_WORD_CAP
    minutes = rb.READING_MINUTES_FIRST if first else rb.READING_TARGET_MINUTES
    assert f"never above {cap}" in seen["system"] and f"{minutes} minutes" in seen["system"]
    assert f"exactly {rb.SELF_TEST_COUNT} interactive self-test" in seen["user"]
    assert ("Session 01: Vòng lặp" in seen["user"]) is first


def test_prompt_mang_ho_so_mon_theo_thu_muc_hoac_khoa_mon(generate):
    seen = generate(course_dir_name="pms/PM_IT301_CTDL_GT_I")
    assert "HỒ SƠ NHÓM MÔN: thuat_toan_python" in seen["system"] and "pop(0)" in seen["system"]
    assert "HỒ SƠ NHÓM MÔN: thuat_toan_python" in generate(course_dir_name="pms/Mon_A", course_key="PM_IT301")["system"]
    seen = generate(course_dir_name="pms/Python_co_ban")
    assert "HỒ SƠ NHÓM MÔN" not in seen["system"] and "chưa có hồ sơ nhóm môn" in seen["log"]


# ---------- dạng prompt yêu cầu qua được bộ kiểm ----------

@pytest.mark.parametrize("stack, non_code", [("python", False), ("agile", True)])
def test_khung_loi_trong_prompt_qua_bo_kiem(stack, non_code):
    form = mistake_form(prompt_for(tech_stack=stack, is_non_code_subject=non_code))
    assert ("<pre" in form) is not non_code
    page = f'<section id="section-4">{form}</section>'
    errors = ks26_structure_errors(page, first_lesson=False, is_orientation=False, is_non_code=non_code)
    assert not [e for e in errors if e.startswith("Mục 4")], errors


def test_trang_dung_tu_dang_cua_prompt_chi_thieu_khoi_cua_bo_dung(generate):
    """Đi qua cả các bước làm sạch: chỉ còn khối "Học cùng AI" mà bộ dựng trang chưa phát (Task 10)."""
    html = generate()["html"]
    errors = ks26_structure_errors(html, first_lesson=False, is_orientation=False, is_non_code=False)
    assert [e for e in errors if not e.startswith(("Học cùng AI", "Tự kiểm tra"))] == []
    # Mỗi ví dụ Mục 3 một khung chạy; mã Mục 2 là thẻ tĩnh nên không vượt trần.
    assert rb.measure_html(html).sandboxes == rb.MAX_SANDBOXES
    assert not BeautifulSoup(html, "html.parser").select('#section-2 code[id^="code-sb-"]')


# ---------- trường JSON mới ----------

def test_truong_moi_duoc_mang_toi_bo_dung(generate):
    payload = generate(is_first_lesson=True, answer_extra={"orientation_parts": PARTS})["payload"]
    assert [p["title"] for p in payload["orientation_parts"]] == [p["title"] for p in PARTS]
    assert "[chi tiết]" in payload["orientation_parts"][0]["html"]
    assert payload["learn_with_ai"] == LEARN and payload["example_summaries"] == SUMMARIES


def test_lesson_khac_bo_khoi_dinh_huong(generate):
    assert generate(answer_extra={"orientation_parts": PARTS})["payload"]["orientation_parts"] == []


@pytest.mark.parametrize("bad", [None, "chuỗi", 3, ["chuỗi", None]])
def test_thieu_hoac_sai_kieu_truong_moi_khong_hong(generate, bad):
    extra = {"orientation_parts": bad, "learn_with_ai": bad, "example_summaries": bad and [bad]}
    seen = generate(is_first_lesson=True, answer_extra=extra)
    payload = seen["payload"]
    assert payload["orientation_parts"] == [] and payload["learn_with_ai"] == {}
    assert all(isinstance(s, str) for s in payload["example_summaries"])
    assert "thiếu khối định hướng" in seen["log"]


def test_cau_tra_loi_cu_khong_co_truong_moi(generate):
    raw = json.dumps({"problem_html": "<p>A</p>", "knowledge_html": "<p>B</p>", "example_html": "<p>C</p>",
                      "notes_html": "<p>D</p>"})
    payload = generate(raw)["payload"]
    assert (payload["orientation_parts"], payload["learn_with_ai"], payload["example_summaries"]) == ([], {}, [])


def test_json_hong_van_vot_duoc_truong_moi():
    data = {"problem_html": "<p>A</p>", "orientation_parts": PARTS, "learn_with_ai": LEARN,
            "example_summaries": SUMMARIES,
            "self_test_questions": [{"question": "Q", "options": ["A. a[0]", "B. b"], "correct_idx": "A"}]}
    # Hỏng ở cuối để hai tầng parser đầu thất bại.
    raw = json.dumps(data, ensure_ascii=False)[:-1] + ', "x": <<<'
    with contextlib.redirect_stdout(io.StringIO()):
        parsed = reading_creator.robust_parse_llm_json(raw)
    for key in ("orientation_parts", "learn_with_ai", "example_summaries", "self_test_questions"):
        assert parsed.get(key) == data[key], key


# ---------- luồng nội dung gốc (master content) ----------

def test_noi_dung_goc_xin_dung_2_cau_tu_kiem_tra():
    from core.schemas.llm_schemas import CreatorStage2Schema

    assert f"chính xác {rb.SELF_TEST_COUNT} câu" in CreatorStage2Schema.model_fields["self_test"].description
    source = (ROOT / "agents" / "creators" / "common_utils.py").read_text(encoding="utf-8")
    assert "3 Scenario-based" not in source and "INCLUDING code" not in source
    assert source.split('"self_test": [\n        {{')[1].split('"references"')[0].count('"question"') == rb.SELF_TEST_COUNT
