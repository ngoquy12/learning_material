"""core/quiz_repair.py: sửa đúng những câu quiz vi phạm quy tắc, giữ nguyên các câu đã đạt."""
import copy

from core.quiz_repair import failing_question_numbers, repair_quiz
from core.validators.quiz_validator import validate_quiz_json


def question(n, feedback="Chưa chính xác! Hãy ôn lại khái niệm vòng lặp và lỗi nhầm điều kiện dừng."):
    return {
        "stt": n,
        "question": f"Đoạn mã chạy bao nhiêu bước ở trường hợp {n}?",
        "options": ["Một bước", "n bước", "n bình phương bước", "Không xác định được"],
        "correct_option_index": 1,
        "explanation": "Vòng lặp duyệt mỗi phần tử đúng một lần nên số bước tỉ lệ với n.",
        "instant_feedback": feedback,
        "time_limit_sec": 30,
    }


def bad_quiz():
    quiz = [question(n) for n in range(1, 6)]
    quiz[1]["instant_feedback"] = "Chưa chính xác! Bạn hãy xem lại phần đếm bước ở Mục 2.1."
    quiz[3]["instant_feedback"] = "Chưa chính xác! Xem lại tại Mục 1 và Mục 2.2."
    return quiz


def test_xac_dinh_dung_cac_cau_sai():
    ok, errors = validate_quiz_json(bad_quiz(), require_feedback=True)
    assert not ok
    assert failing_question_numbers(errors) == {2: [e for e in errors if e.startswith("Câu 2:")], 4: [e for e in errors if e.startswith("Câu 4:")]}


def test_chi_sua_cau_sai_va_giu_nguyen_cau_dat():
    original = bad_quiz()
    calls = []

    def rewrite(item, messages):
        calls.append(item["stt"])
        fixed = copy.deepcopy(item)
        fixed["instant_feedback"] = "Chưa chính xác! Hãy ôn lại cách đếm số phép gán và so sánh trong một vòng lặp."
        return fixed

    repaired, remaining = repair_quiz(copy.deepcopy(original), rewrite)
    assert remaining == []
    assert calls == [2, 4]  # chỉ gọi cho hai câu sai
    for n in (0, 2, 4):
        assert repaired[n] == original[n]
    assert "Mục" not in repaired[1]["instant_feedback"] and "Mục" not in repaired[3]["instant_feedback"]


def test_khong_chap_nhan_ban_sua_doi_dap_an_dung():
    def rewrite(item, messages):
        fixed = copy.deepcopy(item)
        fixed["instant_feedback"] = "Chưa chính xác! Hãy ôn lại cách đếm bước."
        fixed["options"] = ["A1", "A2", "A3", "A4"]  # đổi nội dung phương án: có thể làm lệch đáp án đúng
        return fixed

    repaired, remaining = repair_quiz(bad_quiz(), rewrite, max_rounds=1)
    assert remaining  # bản sửa bị loại nên lỗi còn nguyên
    assert repaired[1]["options"] == bad_quiz()[1]["options"]


def test_het_so_vong_van_sai_thi_tra_loi_con_lai():
    def rewrite(item, messages):
        return item  # model không sửa gì

    repaired, remaining = repair_quiz(bad_quiz(), rewrite, max_rounds=2)
    assert len(remaining) == 2 and all("Mục" in e for e in remaining)


def test_loi_khi_goi_model_khong_lam_hong_bo_quiz():
    def rewrite(item, messages):
        raise RuntimeError("model lỗi")

    repaired, remaining = repair_quiz(bad_quiz(), rewrite, max_rounds=1)
    assert len(repaired) == 5 and remaining


def test_sua_thu_muc_quiz_ghi_lai_json_md_va_xlsx(tmp_path):
    import json

    from core.quiz_repair import repair_quiz_dir

    folder = tmp_path / "Lesson 01 - a" / "Quizz lesson"
    folder.mkdir(parents=True)
    (folder / "quiz.json").write_text(json.dumps(bad_quiz(), ensure_ascii=False), encoding="utf-8")
    (folder / "quiz.md").write_text("# Quizz lesson: Lesson 01 - a\n", encoding="utf-8")

    def rewrite(item, messages):
        fixed = copy.deepcopy(item)
        fixed["instant_feedback"] = "Chưa chính xác! Hãy ôn lại cách đếm số bước của một vòng lặp."
        return fixed

    result = repair_quiz_dir(folder, rewrite)
    assert result["status"] == "repaired" and result["fixed"] == [2, 4]
    assert "Mục" not in (folder / "quiz.json").read_text(encoding="utf-8")
    assert "Mục" not in (folder / "quiz.md").read_text(encoding="utf-8")
    assert repair_quiz_dir(folder, rewrite)["status"] == "pass"  # chạy lại không làm gì


def test_sua_thu_muc_khong_hoan_tat_thi_khong_ghi_de(tmp_path):
    import json

    from core.quiz_repair import repair_quiz_dir

    folder = tmp_path / "Quizz lesson"
    folder.mkdir()
    (folder / "quiz.json").write_text(json.dumps(bad_quiz(), ensure_ascii=False), encoding="utf-8")
    before = (folder / "quiz.json").read_text(encoding="utf-8")
    assert repair_quiz_dir(folder, lambda item, messages: item)["status"] == "unresolved"
    assert (folder / "quiz.json").read_text(encoding="utf-8") == before


def test_the_dong_khoi_ma_gan_nhan_duoc_sua_bang_code_khong_goi_model():
    from core.quiz_repair import fix_closing_fences

    broken = "Đoạn mã:\n```python\nfor i in range(3):\n    print(i)\n```python\nKết quả là gì?"
    assert fix_closing_fences(broken) == "Đoạn mã:\n```python\nfor i in range(3):\n    print(i)\n```\nKết quả là gì?"
    quiz = [question(n) for n in range(1, 6)]
    quiz[2]["question"] = broken
    calls = []
    repaired, remaining = repair_quiz(quiz, lambda item, messages: calls.append(item) or item)
    assert remaining == [] and calls == []


def test_quiz_rong_bao_thieu_khong_bao_dat(tmp_path):
    from core.quiz_repair import repair_quiz_dir

    folder = tmp_path / "Quizz lesson"
    folder.mkdir()
    (folder / "quiz.json").write_text("[]", encoding="utf-8")
    assert repair_quiz_dir(folder, lambda item, messages: item)["status"] == "missing"
