"""Quy tắc quiz dùng chung (core/harness/quiz_rules.py), validator, cổng, cân bằng đáp án và prompt session."""
import json
import random
import re
import sys
import types
from pathlib import Path

import openpyxl
import pytest

from core.harness.findings import GateResult
from core.harness.gates.quiz import check_quiz_lesson, check_quiz_session
from core.harness.options import VerifyOptions
from core.harness.quiz_rules import (
    ENTRANCE_PLAN,
    EXIT_PLAN,
    MAX_POSITION_SHARE,
    answer_position_issue,
    find_forbidden_options,
    find_option_letter_refs,
    find_referral_phrases,
    needs_review_path,
)
from core.skills import RULES_BEGIN, RULES_END, load_pipeline_rules

ROOT = Path(__file__).resolve().parent.parent
OPTS = VerifyOptions()


# --------------------------------------------------------------------------- cụm viện dẫn
@pytest.mark.parametrize("text", [
    "Xem lại Mục 2.1 để nắm vững cú pháp.",
    "Bạn hãy đọc lại bài đọc về vòng lặp.",
    "Dựa vào đoạn văn trên, hãy chọn đáp án.",
    "In the scenario above, which is correct?",
    "Theo bài giảng, phương án B đúng.",
    "Trong video giảng viên có nói",
    "According to Section 3, the loop ends.",
    "Như slide bài giảng đã nêu",
])
def test_cum_vien_dan_bi_bat(text):
    assert find_referral_phrases(text), text


@pytest.mark.parametrize("text", [
    "Hàm trả về tổng các phần tử của danh sách.",
    "Mục tiêu của vòng lặp là duyệt từng phần tử.",
    "Vòng lặp chạy 3 lần vì điều kiện sai ở lần thứ 4.",
])
def test_van_ban_sach_khong_bi_bat(text):
    assert find_referral_phrases(text) == []


def test_khong_con_chuoi_hardcode_mien_trong_quy_tac():
    src = (ROOT / "core" / "harness" / "quiz_rules.py").read_text(encoding="utf-8")
    assert "technova" not in src.lower()
    assert "technova" not in (ROOT / "core" / "quiz_engine.py").read_text(encoding="utf-8").lower()


# --------------------------------------------------------------------------- phương án cấm
@pytest.mark.parametrize("opt", [
    "Tất cả đều đúng", "tất cả đều sai", "Cả A và B đều đúng", "Không đáp án nào đúng",
    "Cả 3 đáp án trên đều sai", "All of the above", "None of the above",
])
def test_phuong_an_chung_chung_bi_cam(opt):
    assert find_forbidden_options([opt])


def test_phuong_an_binh_thuong_khong_bi_cam():
    assert find_forbidden_options(["Trả về `None`", "Ném ngoại lệ", "Trả về 0", "Vòng lặp vô tận"]) == []


def test_tham_chieu_chu_cai_phuong_an():
    assert find_option_letter_refs("Phương án B sai vì thiếu dấu ngoặc.")
    assert find_option_letter_refs("Chọn đáp án D để sửa.")
    assert find_option_letter_refs("Vòng lặp dừng khi i bằng 3.") == []


# --------------------------------------------------------------------------- phân bố đáp án
def test_phan_bo_dap_an():
    assert MAX_POSITION_SHARE == 0.40
    assert answer_position_issue(list("ABCDABCDA" * 5)[:45]) == ""
    assert answer_position_issue(list("A" * 19 + "BCD" * 9)[:45]) != ""  # 19/45 > 40%
    assert answer_position_issue(list("AAABC")) != ""  # 3/5
    assert answer_position_issue(list("ABDCA")) == ""
    assert "A,B,C,D,A" in answer_position_issue(list("ABCDA"))


# --------------------------------------------------------------------------- validator
def lesson_item(**kw):
    item = {
        "stt": 1, "question_type": "SYNTAX",
        "question": "Một hàm cần trả về tổng; câu lệnh nào đúng?",
        "options": ["`return a + b`", "`return a - b`", "`return a * b`", "`return a / b`"],
        "correct_option_index": 0,
        "explanation": "Phép cộng cho ra tổng.",
        "instant_feedback": "Chưa chính xác! Ôn lại phép toán cộng; nhiều người nhầm với phép nhân khi gộp hai giá trị.",
        "time_limit_sec": 30,
    }
    item.update(kw)
    return item


def test_validator_quet_instant_feedback():
    from core.validators.quiz_validator import validate_quiz_json

    ok, errors = validate_quiz_json([lesson_item(instant_feedback="Hãy xem lại Mục 2.1 trong bài đọc.")])
    assert not ok and any("phản hồi" in e.lower() and "Câu 1" in e for e in errors)
    ok, errors = validate_quiz_json([lesson_item()])
    assert ok, errors


def test_validator_bat_phuong_an_cam_va_chu_cai():
    from core.validators.quiz_validator import validate_quiz_json

    ok, errors = validate_quiz_json([lesson_item(options=["a", "b", "c", "Tất cả đều đúng"])])
    assert not ok and any("Tất cả đều đúng" in e for e in errors)
    ok, errors = validate_quiz_json([lesson_item(explanation="Phương án B sai vì thiếu dấu.")])
    assert not ok and any("chữ cái" in e for e in errors)


def test_validator_dung_danh_sach_tu_cam_chung():
    from core.validators.quiz_validator import validate_quiz_json

    ok, errors = validate_quiz_json([lesson_item(question="Hãy cùng khám phá vòng lặp.")])
    assert not ok and any("khám phá" in e for e in errors)


def test_validator_hieu_khoa_session():
    from core.validators.quiz_validator import validate_quiz_json

    q = {"question_content": "Theo bài giảng, hàm nào đúng?", "answer_1": "a", "answer_2": "b", "answer_3": "c", "answer_4": "d",
         "explanation_answer_1": "x", "explanation_answer_2": "y", "explanation_answer_3": "z", "explanation_answer_4": "t",
         "isCorrect": 1}
    ok, errors = validate_quiz_json([q])
    assert not ok and any("bài giảng" in e for e in errors)


def test_validator_bat_thieu_phan_hoi_va_so_phuong_an():
    from core.validators.quiz_validator import validate_quiz_json

    item = lesson_item()
    item.pop("instant_feedback")
    assert validate_quiz_json([item])[0]  # mặc định không bắt buộc (tương thích Master Validator)
    assert not validate_quiz_json([item], require_feedback=True)[0]
    assert not validate_quiz_json([lesson_item(options=["a", "b", "c"])])[0]


def test_ma_chet_validator_da_go():
    import core.validators.quiz_validator as qv
    import core.quiz_excel as qx

    assert not hasattr(qv, "BANNED_AI_BUZZWORDS")
    assert not hasattr(qv, "validate_and_shuffle_quiz")
    assert not hasattr(qx, "validate_and_shuffle_quiz")


# --------------------------------------------------------------------------- cân bằng đáp án
def test_xao_tron_co_rang_buoc_lesson_giu_nhat_quan():
    from core.quiz_engine import balance_lesson_answers

    items = [lesson_item(stt=i + 1, options=[f"dung{i}", f"b{i}", f"c{i}", f"d{i}"], correct_option_index=0) for i in range(5)]
    for seed in range(40):
        out = balance_lesson_answers(items, rng=random.Random(seed))
        positions = [q["correct_option_index"] for q in out]
        assert positions != [0, 1, 2, 3, 0]
        assert max(positions.count(p) for p in range(4)) <= 2
        for i, q in enumerate(out):
            assert q["options"][q["correct_option_index"]] == f"dung{i}"
            assert sorted(q["options"]) == sorted([f"dung{i}", f"b{i}", f"c{i}", f"d{i}"])
    assert items[0]["correct_option_index"] == 0  # đầu vào không bị sửa tại chỗ


def test_xao_tron_session_dong_bo_giai_thich_va_can_bang():
    from core.quiz_engine import balance_session_answers

    qs = []
    for i in range(45):
        q = {"STT": i + 1, "isCorrect": 1}
        for n, tag in enumerate("abcd", 1):
            q[f"answer_{n}"] = f"{tag}{i}"
            q[f"explanation_answer_{n}"] = f"giải thích {tag}{i}"
        qs.append(q)
    balance_session_answers(qs, rng=random.Random(7))
    counts = [sum(1 for q in qs if q["isCorrect"] == p) for p in range(1, 5)]
    assert max(counts) / 45 <= MAX_POSITION_SHARE and min(counts) >= 9
    for i, q in enumerate(qs):
        assert q[f"answer_{q['isCorrect']}"] == f"a{i}"
        for n in range(1, 5):
            assert q[f"explanation_answer_{n}"] == "giải thích " + q[f"answer_{n}"]


# --------------------------------------------------------------------------- cổng
def lesson_md_text(answers="ABDCA", feedback="A sai vì nhầm với phép nhân.", extra_q1=""):
    out = ["# Quiz - Demo", ""]
    tags = ["SYNTAX", "EXECUTION_FLOW", "CODE_TRACE", "COMPARISON", "TRAP_PREDICTION"]
    for i in range(1, 6):
        out += [f"### Câu {i} ({tags[i - 1]})", f"Nội dung câu {i}?{extra_q1 if i == 1 else ''}", "",
                "A. một", "B. hai", "C. ba", "D. bốn", "",
                f"**Đáp án đúng:** {answers[i - 1]}", "", "**Giải thích:** vì lý do.", "",
                f"**Phản hồi khi chọn sai:** {feedback if i == 1 else 'ôn lại khái niệm.'}", "", "---", ""]
    return "\n".join(out)


def make_lesson_dir(tmp_path, md):
    from tests.harness.test_gate_quiz import lesson_xlsx

    d = tmp_path / "Quizz lesson"
    d.mkdir(parents=True)
    (d / "quiz.md").write_text(md, encoding="utf-8")
    letters = "ABCD"
    lesson_xlsx(d / "Quizz_S01_L01.xlsx", answers=tuple(letters.index(c) + 1 for c in re.findall(r"Đáp án đúng:\*\* (\w)", md)))
    return d


def msgs(result: GateResult, severity: str):
    return [f.message for f in result.findings if f.severity == severity]


def test_cong_lesson_bat_vien_dan_trong_phan_hoi(tmp_path):
    d = make_lesson_dir(tmp_path, lesson_md_text(feedback="Hãy xem lại Mục 2.1 trong bài đọc."))
    r = check_quiz_lesson(d, OPTS)
    assert r.status == "fail"
    assert any("Câu 1" in m and "phản hồi" in m.lower() for m in msgs(r, "error")), msgs(r, "error")


def test_cong_lesson_bat_vien_dan_trong_de_bai(tmp_path):
    d = make_lesson_dir(tmp_path, lesson_md_text(extra_q1=" Dựa vào đoạn văn trên, chọn đáp án."))
    assert any("Câu 1" in m and "viện dẫn" in m for m in msgs(check_quiz_lesson(d, OPTS), "error"))


def test_cong_bat_phuong_an_chung_chung(tmp_path):
    md = lesson_md_text().replace("D. bốn", "D. Tất cả đều đúng", 1)
    d = make_lesson_dir(tmp_path, md)
    assert any("Câu 1" in m and "phương án" in m.lower() and "Tất cả đều đúng" in m for m in msgs(check_quiz_lesson(d, OPTS), "error"))


def test_cong_lesson_phan_bo_chi_canh_bao(tmp_path):
    d = make_lesson_dir(tmp_path, lesson_md_text(answers="AAABC"))
    r = check_quiz_lesson(d, OPTS)
    assert r.status == "pass"
    assert any("vị trí A" in m for m in msgs(r, "warning"))
    d2 = make_lesson_dir(tmp_path / "b", lesson_md_text(answers="ABCDA"))
    assert any("A,B,C,D,A" in m for m in msgs(check_quiz_lesson(d2, OPTS), "warning"))
    d3 = make_lesson_dir(tmp_path / "c", lesson_md_text(answers="ABDCA"))
    assert msgs(check_quiz_lesson(d3, OPTS), "warning") == []


def session_dir(tmp_path, kind="cuoi_gio", answers=None, plan=None, categories=None):
    from tests.harness.test_gate_quiz import SESSION_HEADERS

    plan = plan or (EXIT_PLAN if kind == "cuoi_gio" else ENTRANCE_PLAN)
    d = tmp_path / "Quizz session"
    d.mkdir(parents=True)
    rows = [(diff, cat) for count, diff, cat, _ in plan for _ in range(count)]
    letters = answers or ["ABCD"[i % 4] for i in range(45)]
    out = ["# Quiz", ""]
    for i, letter in enumerate(letters, 1):
        out += [f"### Câu {i}", f"Câu hỏi {i}?", "", "A. một", "B. hai", "C. ba", "D. bốn", "",
                f"**Đáp án đúng:** {letter}", "", "- A: x.", "- B: x.", "- C: x.", "- D: x.", "", "---", ""]
    (d / f"quizz_{kind}.md").write_text("\n".join(out), encoding="utf-8")
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Template Import Quiz"
    ws.append(SESSION_HEADERS)
    for i, ((diff, cat), letter) in enumerate(zip(rows, letters), 1):
        ws.append([f"q{i}", "SINGLE_CHOICE", 1, categories[i - 1] if categories else cat, diff, "a", "b", "c", "d",
                   str("ABCD".index(letter) + 1), "ea", "eb", "ec", "ed"])
    wb.save(d / f"Session01._Quizz_{kind}.xlsx")
    return d


def test_cong_session_dat_voi_ma_tran_dung(tmp_path):
    for kind in ("cuoi_gio", "dau_gio"):
        r = check_quiz_session(session_dir(tmp_path / kind, kind=kind), OPTS)
        assert r.status == "pass", msgs(r, "error")


def test_cong_session_ma_tran_sai(tmp_path):
    bad = [(count, "EASY", cat, b) for count, diff, cat, b in EXIT_PLAN]
    r = check_quiz_session(session_dir(tmp_path, plan=bad), OPTS)
    assert r.status == "fail" and any("ma trận" in m.lower() for m in msgs(r, "error"))


def test_cong_session_phan_bo_lech_la_loi(tmp_path):
    answers = ["A"] * 19 + ["BCD"[i % 3] for i in range(26)]
    r = check_quiz_session(session_dir(tmp_path, answers=answers), OPTS)
    assert r.status == "fail" and any("vị trí A" in m for m in msgs(r, "error"))


def test_cong_session_bat_vien_dan_va_phuong_an_cam(tmp_path):
    d = session_dir(tmp_path)
    p = d / "quizz_cuoi_gio.md"
    p.write_text(p.read_text(encoding="utf-8").replace("Câu hỏi 3?", "Theo bài giảng, câu nào đúng?").replace("D. bốn", "D. Không đáp án nào đúng", 1), encoding="utf-8")
    m = msgs(check_quiz_session(d, OPTS), "error")
    assert any("Câu 3" in x and "viện dẫn" in x for x in m)
    assert any("Câu 1" in x and "Không đáp án nào đúng" in x for x in m)


def test_cong_session_bao_bo_can_duyet_tay(tmp_path):
    d = session_dir(tmp_path)
    xlsx = next(d.glob("*.xlsx"))
    needs_review_path(xlsx).write_text(json.dumps({"reasons": ["lô 1: vi phạm viện dẫn"]}), encoding="utf-8")
    r = check_quiz_session(d, OPTS)
    assert any("duyệt tay" in m for m in msgs(r, "warning"))


# --------------------------------------------------------------------------- skill và prompt
def test_skill_quiz_co_khoi_quy_tac_va_noi_dung_chinh():
    for name in ("quiz_generator", "quizz_session"):
        rules = load_pipeline_rules(name)
        assert rules, f"{name} thiếu khối {RULES_BEGIN}"
    gen = load_pipeline_rules("quiz_generator")
    assert "instant_feedback" in gen and "misconception" in gen.lower()
    assert "Mục" in gen  # nêu rõ cụm bị cấm
    assert "Banned words:" in gen
    ses = load_pipeline_rules("quizz_session")
    for label in ("Advanced Application", "Creation & Optimization", "Basic Analysis"):
        assert label in ses
    assert "English" in ses and "language tag" in ses.lower()


def test_cum_cam_trong_skill_deu_bi_bo_bat():
    for name in ("quiz_generator", "quizz_session"):
        block = load_pipeline_rules(name)
        m = re.search(r"Referral phrases:\s*([^\n]+)", block)
        assert m, name
        phrases = re.findall(r'"([^"]+)"', m.group(1))
        assert len(phrases) >= 8
        for phrase in phrases:
            probe = phrase.replace("...", "3").replace("N", "3")
            assert find_referral_phrases(probe), f"{name}: `{phrase}` không bị quy tắc chung bắt"


def test_ma_tran_session_trong_skill_khop_ma():
    text = (ROOT / "goi_ky_nang_hoc_lieu" / "skills" / "quizz_session" / "SKILL.md").read_text(encoding="utf-8")
    for plan in (ENTRANCE_PLAN, EXIT_PLAN):
        for count, diff, _, bloom in plan:
            assert re.search(rf"\({count} questions\)`?:\s*{re.escape(bloom)}\s*\|\s*difficulty:\s*`{diff}`", text), (count, diff, bloom)


def test_skill_khong_con_emoji_trong_tieu_de():
    from core.harness.text_rules import find_emoji

    for name in ("quiz_generator", "quizz_session", "exam_generator"):
        text = (ROOT / "goi_ky_nang_hoc_lieu" / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
        assert find_emoji(text) == [], name


def test_skill_quiz_generator_co_muc_dinh_dang_tep():
    text = (ROOT / "goi_ky_nang_hoc_lieu" / "skills" / "quiz_generator" / "SKILL.md").read_text(encoding="utf-8")
    for needle in ("Template Import Quiz", "### Câu N (TAG)", "**Đáp án đúng:**", "**Phản hồi khi chọn sai:**", "isCorrect", "16 columns",
                   "LESSON_TAGS_NON_CODE", "ANTI_PATTERN_DETECTION", "220 characters", "reading 'comments'"):
        assert needle in text, needle


def test_skill_quizz_session_co_cot_sheet_va_buoi_dau():
    text = (ROOT / "goi_ky_nang_hoc_lieu" / "skills" / "quizz_session" / "SKILL.md").read_text(encoding="utf-8")
    for needle in ("Template Import Quiz", "Huong dan", "explanation_1", "BAI_CU", "isCorrect", "first theory session", "needs_review"):
        assert needle in text, needle


def test_prompt_lesson_khong_tro_ve_bai_doc_va_khong_co_mau_dap_an_co_dinh():
    from core.prompts import render_prompt

    out = render_prompt("quiz_creator.j2", {"tech_stack": "python/core", "lang_tag": "python"})
    assert "pointing to relevant lesson section" not in out
    assert "QUY TẮC CỦA SKILL quiz_generator" in out
    assert "CHUẨN MÃ NGUỒN" in out
    src = (ROOT / "agents" / "creators" / "quiz_creator.py").read_text(encoding="utf-8")
    assert "Mục 2." not in src and "Mục 3." not in src and "Mục 4" not in src
    assert '"correct_option_index": 1,' not in src and '"correct_option_index": 3,' not in src


def test_quiz_agent_tu_choi_phan_hoi_vien_dan_va_tra_loi_cu_the(monkeypatch):
    import agents.creators.quiz_creator as qc
    from core.exceptions import GenerationError

    bad = [lesson_item(stt=i + 1, instant_feedback="Xem lại Mục 2.1 trong bài đọc.") for i in range(5)]
    monkeypatch.setattr(qc, "call_llm", lambda *a, **k: json.dumps(bad))
    state = {"session_id": "Session 01", "lesson_id": "L1", "tech_stack": "python/core", "lesson_content": {"problem": "x"},
             "core_ssot": {"lesson_title": "Biến"}}
    with pytest.raises(GenerationError) as exc:
        qc.quiz_agent(state)
    assert "Câu 1" in str(exc.value) and "phản hồi" in str(exc.value).lower()


def test_quiz_agent_xao_tron_sau_khi_sinh(monkeypatch):
    import agents.creators.quiz_creator as qc

    good = [lesson_item(stt=i + 1, correct_option_index=0) for i in range(5)]
    monkeypatch.setattr(qc, "call_llm", lambda *a, **k: json.dumps(good))
    state = {"session_id": "Session 01", "lesson_id": "L1", "tech_stack": "python/core", "lesson_content": {"problem": "x"},
             "core_ssot": {"lesson_title": "Biến"}}
    out = qc.quiz_agent(state)["quiz_json"]
    positions = [q["correct_option_index"] for q in out]
    assert positions != [0, 1, 2, 3, 0] and max(positions.count(p) for p in range(4)) <= 2
    assert all(q["options"][q["correct_option_index"]] == "`return a + b`" for q in out)


def test_ma_chet_quiz_creator_va_engine_da_go():
    import agents.creators.quiz_creator as qc
    import core.quiz_engine as qe

    assert not hasattr(qc, "generate_fallback_5_question_quiz")
    for name in ("StudentClassifier", "extract_15_question_entrance_exam", "extract_15_question_exit_exam"):
        assert not hasattr(qe, name)


# --------------------------------------------------------------------------- engine session
class FakeStore:
    def query(self, *a, **k):
        return []


def session_item(i, **kw):
    q = {"STT": i, "question_content": f"Tình huống {i}: hàm nào trả về tổng?",
         "answer_1": "`sum(items)`", "explanation_answer_1": "Cộng mọi phần tử.",
         "answer_2": "`len(items)`", "explanation_answer_2": "Chỉ đếm phần tử.",
         "answer_3": "`max(items)`", "explanation_answer_3": "Lấy lớn nhất.",
         "answer_4": "`min(items)`", "explanation_answer_4": "Lấy nhỏ nhất.", "isCorrect": 1}
    q.update(kw)
    return q


@pytest.fixture
def fake_env(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    fake = types.ModuleType("core.vector_store")
    fake.get_vector_store = lambda: FakeStore()
    monkeypatch.setitem(sys.modules, "core.vector_store", fake)


def test_prompt_session_co_chuan_skill_va_chuan_ma_nguon(fake_env, monkeypatch):
    import core.llm as llm
    from core.quiz_engine import generate_quiz_batch_via_llm

    seen = []

    def fake_llm(system_prompt, user_prompt, **kw):
        seen.append(system_prompt)
        return json.dumps([session_item(i) for i in range(1, 4)])

    monkeypatch.setattr(llm, "call_llm", fake_llm)
    out = generate_quiz_batch_via_llm("Vòng lặp", "python/core", 3, "APPLICATION", "BAI_MOI", 1, bloom="Debug & Code Fixes")
    assert len(out) == 3 and not any(q.get("needs_review") for q in out)
    prompt = seen[0]
    assert "QUY TẮC CỦA SKILL quizz_session" in prompt and "CHUẨN MÃ NGUỒN" in prompt
    assert "Debug & Code Fixes" in prompt
    assert "Always place the correct answer in 'answer_1'" in prompt  # đáp án đúng ở answer_1, code cân bằng vị trí sau
    assert "Phân tích vì sao B sai" not in prompt


def test_session_het_3_lan_khong_chap_nhan_im_lang(fake_env, monkeypatch, capsys):
    import core.llm as llm
    from core.quiz_engine import generate_quiz_batch_via_llm

    calls = []

    def fake_llm(system_prompt, user_prompt, **kw):
        calls.append(user_prompt)
        return json.dumps([session_item(i, question_content="Theo bài giảng, hàm nào đúng?") for i in range(1, 4)])

    monkeypatch.setattr(llm, "call_llm", fake_llm)
    out = generate_quiz_batch_via_llm("Vòng lặp", "python/core", 3, "APPLICATION", "BAI_MOI", 1)
    assert len(calls) == 3
    assert "bài giảng" in calls[1]  # lỗi cụ thể của lần trước được trả lại cho model
    assert len(out) == 3 and all(q["needs_review"] for q in out)
    assert all(q["review_reasons"] for q in out)
    assert "CẦN DUYỆT TAY" in capsys.readouterr().out


def test_xuat_xlsx_ghi_tep_can_duyet_tay(tmp_path):
    from core.quiz_excel import export_quiz_to_excel

    qs = [session_item(i, difficulty="APPLICATION", category="BAI_MOI") for i in range(1, 4)]
    qs[1]["needs_review"] = True
    qs[1]["review_reasons"] = ["lô 1: viện dẫn"]
    x = tmp_path / "a.xlsx"
    export_quiz_to_excel(qs, str(x))
    sidecar = needs_review_path(x)
    assert sidecar.exists() and "viện dẫn" in sidecar.read_text(encoding="utf-8")
    clean = tmp_path / "b.xlsx"
    export_quiz_to_excel([session_item(1, difficulty="APPLICATION", category="BAI_MOI")], str(clean))
    assert not needs_review_path(clean).exists()


def test_ke_hoach_session_dung_ma_tran():
    assert [c for c, *_ in ENTRANCE_PLAN] == [12, 9, 9, 6, 6, 3] and sum(c for c, *_ in ENTRANCE_PLAN) == 45
    assert [d for _, d, *_ in ENTRANCE_PLAN] == [
        "ADVANCED_APPLICATION", "ANALYSIS", "ADVANCED_ANALYSIS", "COMPREHENSION", "BASIC_APPLICATION", "BASIC_ANALYSIS"]
    assert [c for c, *_ in EXIT_PLAN] == [18, 15, 12] and [d for _, d, *_ in EXIT_PLAN] == ["APPLICATION", "ANALYSIS", "CREATIVE"]
    assert {cat for _, _, cat, _ in ENTRANCE_PLAN} == {"BAI_CU", "BAI_MOI"} and {cat for _, _, cat, _ in EXIT_PLAN} == {"BAI_MOI"}


def test_quiz_agent_sua_rieng_tung_cau_sai_thay_vi_bo_ca_bo(monkeypatch):
    import agents.creators.quiz_creator as qc

    items = [lesson_item(stt=i + 1) for i in range(5)]
    items[2]["instant_feedback"] = "Chưa chính xác! Xem lại Mục 2.1."
    calls = []

    def fake_llm(system_prompt, user_prompt, **kwargs):
        calls.append(kwargs.get("agent_name"))
        if kwargs.get("agent_name") == "Quiz_Repair_Agent":
            fixed = dict(items[2], instant_feedback="Chưa chính xác! Hãy ôn lại cách đếm số bước của một vòng lặp.")
            return json.dumps(fixed)
        return json.dumps(items)

    monkeypatch.setattr(qc, "call_llm", fake_llm)
    state = {"session_id": "Session 01", "lesson_id": "L1", "tech_stack": "python/core", "lesson_content": {"problem": "x"},
             "core_ssot": {"lesson_title": "Biến"}}
    out = qc.quiz_agent(state)["quiz_json"]
    assert calls == ["Quiz_Agent", "Quiz_Repair_Agent"]  # đúng một lần sửa, cho đúng một câu
    assert len(out) == 5 and all("Mục" not in q["instant_feedback"] for q in out)


# --------------------------------------------------------------------------- chuẩn import session và chống khoanh bừa
def test_xuat_session_dung_mau_import(tmp_path):
    from core.harness.quiz_rules import SESSION_IMPORT_HEADERS
    from core.quiz_excel import export_quiz_to_excel

    qs = [session_item(1, difficulty="APPLICATION", category="BAI_MOI", isCorrect=3),
          session_item(2, difficulty="ADVANCED_APPLICATION", category="BÀI CŨ")]
    x = tmp_path / "s.xlsx"
    export_quiz_to_excel(qs, str(x))
    wb = openpyxl.load_workbook(x)
    assert wb.sheetnames == ["Template Import Quiz", "Huong dan"]
    rows = list(wb["Template Import Quiz"].iter_rows(values_only=True))
    assert rows[0] == SESSION_IMPORT_HEADERS
    assert rows[1][:5] == ("Tình huống 1: hàm nào trả về tổng?", "SINGLE_CHOICE", 1, "BAI_MOI", "APPLICATION")
    assert rows[1][9] == "3" and rows[1][10] == "Cộng mọi phần tử."
    assert rows[2][3] == "BAI_CU"  # nhãn cũ có dấu được đổi sang mã của mẫu


@pytest.mark.parametrize("value,code", [
    ("ANALYSIS", "ANALYSIS"), ("6", "CREATIVE"), (11, "ANALYSIS"), ("Vận dụng sơ bộ", "BASIC_APPLICATION"),
    ("van dung so bo", "BASIC_APPLICATION"), ("thong hieu", "COMPREHENSION"), (None, "EASY"), ("12", ""), ("abc", ""),
])
def test_doc_ma_do_kho_theo_mau(value, code):
    from core.harness.quiz_rules import normalize_difficulty

    assert normalize_difficulty(value) == code


def test_do_dai_de_va_phuong_an():
    from core.harness.quiz_rules import option_length_issue, question_length_issue

    assert question_length_issue("ngắn?") == ""
    assert "đề dài" in question_length_issue("x" * 221)
    assert question_length_issue("Đoạn mã sau in gì?\n```python\n" + "x = 1\n" * 80 + "```") == ""
    assert option_length_issue(["`4.5:1`", "`3.0:1`", "`2.5:1`", "`7.0:1`"]) == ""
    assert "lệch" in option_length_issue(["Có", "Không", "Chỉ khi dùng chế độ tối và đổi nền", "Tùy"])
    assert "tối đa" in option_length_issue(["x" * 111, "y" * 100, "z" * 100, "w" * 100])


def test_dap_an_dung_dai_nhat_qua_nhieu():
    from core.harness.quiz_rules import length_bias_issues

    long_first = (["đáp án đúng dài hơn hẳn", "nhiễu ngắn a", "nhiễu ngắn b", "nhiễu ngắn c"], 0)
    even = (["phương án một", "phương án hai", "phương án ba", "phương án bốn"], 0)
    assert length_bias_issues([long_first] * 2 + [even] * 8) == []
    issues = length_bias_issues([long_first] * 4 + [even] * 6)
    assert issues and "dài nhất ở 4/10" in issues[0]


def test_cong_session_bat_de_dai_va_dap_an_dai_nhat(tmp_path):
    d = session_dir(tmp_path)
    x = next(d.glob("*.xlsx"))
    wb = openpyxl.load_workbook(x)
    ws = wb["Template Import Quiz"]
    ws.cell(row=2, column=1, value="x" * 230)
    for r in range(2, 20):  # 18/45 câu: đáp án đúng là phương án dài nhất
        correct = int(ws.cell(row=r, column=10).value)
        ws.cell(row=r, column=5 + correct, value="đáp án đúng dài hơn")
    wb.save(x)
    m = msgs(check_quiz_session(d, OPTS), "error")
    assert any("Câu 1" in s and "đề dài 230" in s for s in m), m
    assert any("phương án dài nhất ở 18/45" in s for s in m), m


def test_engine_tra_loi_khi_dap_an_dung_dai_nhat_trong_lo():
    from core.quiz_engine import _batch_errors

    def item(first):
        return session_item(1, answer_1=first, answer_2="`len(items)`", answer_3="`max(items)`", answer_4="`min(items)`")

    assert not [e for e in _batch_errors([item("`sum(items)`")] * 3, "") if "dài nhất" in e]
    errors = _batch_errors([item("`sum(items)` cộng mọi phần tử")] * 2 + [item("`sum(items)`")], "")
    flagged = {e.split(":")[0] for e in errors if "đáp án đúng là phương án dài nhất" in e}
    assert flagged == {"Câu 1", "Câu 2"}, errors  # mỗi câu một lỗi, tiền tố "Câu N:" để quiz_repair sửa đúng câu đó


def test_xuat_session_khong_mang_ghi_chu_cua_mau(tmp_path):
    """Mở tệp mẫu bằng openpyxl rồi lưu lại làm hỏng ghi chú của mẫu: web LMS (exceljs) báo
    "Cannot read properties of undefined (reading 'comments')". Bộ xuất dựng sổ mới, không có phần comments/vml."""
    import zipfile

    from core.quiz_excel import export_quiz_to_excel

    x = tmp_path / "s.xlsx"
    export_quiz_to_excel([session_item(1, difficulty="APPLICATION", category="BAI_MOI")], str(x))
    names = zipfile.ZipFile(x).namelist()
    assert not [n for n in names if "comment" in n.lower() or n.lower().endswith(".vml")], names


def test_nguong_do_dai_bo_nho_khong_bat_nham_2_tren_5():
    from core.harness.quiz_rules import length_bias_issues

    shortest = (["đúng", "nhiễu dài hơn một", "nhiễu dài hơn hai", "nhiễu dài hơn ba"], 0)
    even = (["phương án một", "phương án hai", "phương án ba", "phương án bốn"], 0)
    assert length_bias_issues([shortest] * 2 + [even] * 3) == []
    issues = length_bias_issues([shortest] * 3 + [even] * 2)
    assert issues and "ngắn nhất ở 3/5" in issues[0]
    longest = (["đáp án đúng dài hơn hẳn", "nhiễu a", "nhiễu b", "nhiễu c"], 0)
    assert length_bias_issues([longest] + [even] * 4) == []
    assert "dài nhất ở 2/5" in length_bias_issues([longest] * 2 + [even] * 3)[0]
