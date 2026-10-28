"""Cổng bài tập (tĩnh)."""
from __future__ import annotations

from pathlib import Path

from core.harness.gates import GATES
from core.harness.gates.exercise import check_exercise, exercise_number, solution_dir
from core.harness.options import VerifyOptions

OPTS = VerifyOptions()


def prose(n_words: int) -> str:
    return " ".join(["từ"] * n_words)


def de_bai(h3=5, words=450, extra="") -> str:
    out = ["## <center>Bài tập</center>", ""]
    per = max(words // max(h3, 1), 1)
    for i in range(h3):
        out += [f"### **{i + 1}. Mục**", "", prose(per), ""]
    out += [extra]
    return "\n".join(out)


def make(tmp_path, n=3, text=None, criteria=True, starter=True, solution=True, guide=True) -> Path:
    base = tmp_path / "Bai tap"
    ex = base / f"{n}_tong_hop_demo"
    ex.mkdir(parents=True)
    (ex / "de_bai_bai_tap.md").write_text(text if text is not None else de_bai(), encoding="utf-8")
    if criteria:
        (ex / "tieu_chi_cham_diem_ai.md").write_text("tiêu chí", encoding="utf-8")
    if starter:
        (ex / "starter").mkdir()
        (ex / "starter" / "index.js").write_text("x", encoding="utf-8")
    teacher = base / "tai_lieu_giang_vien"
    teacher.mkdir()
    if solution:
        (teacher / "dap_an_mau" / f"bai_{n}").mkdir(parents=True)
        (teacher / "dap_an_mau" / f"bai_{n}" / "index.js").write_text("y", encoding="utf-8")
    if guide:
        (teacher / f"huong_dan_bai_{n}.md").write_text("hd", encoding="utf-8")
    return ex


def errors(r):
    return [f.message for f in r.findings if f.severity == "error"]


def test_registered():
    assert GATES["exercise"] is check_exercise


def test_helpers(tmp_path):
    ex = make(tmp_path, n=3)
    assert exercise_number(ex) == 3
    assert solution_dir(ex) == ex.parent / "tai_lieu_giang_vien" / "dap_an_mau" / "bai_3"


def test_complete_passes(tmp_path):
    r = check_exercise(make(tmp_path), OPTS)
    assert r.status == "pass", r.findings
    assert r.detail["h3_count"] == 5


def test_missing_criteria(tmp_path):
    r = check_exercise(make(tmp_path, criteria=False), OPTS)
    assert any("tieu_chi_cham_diem_ai.md" in m for m in errors(r))


def test_missing_solution(tmp_path):
    r = check_exercise(make(tmp_path, solution=False), OPTS)
    assert any("dap_an_mau" in m for m in errors(r))


def test_empty_solution(tmp_path):
    ex = make(tmp_path, solution=False)
    (ex.parent / "tai_lieu_giang_vien" / "dap_an_mau" / "bai_3").mkdir(parents=True)
    assert any("dap_an_mau" in m for m in errors(check_exercise(ex, OPTS)))


def test_missing_guide_and_starter(tmp_path):
    r = check_exercise(make(tmp_path, guide=False, starter=False), OPTS)
    msgs = " ".join(errors(r))
    assert "huong_dan_bai_3.md" in msgs and "starter" in msgs


def test_four_h3_is_error(tmp_path):
    r = check_exercise(make(tmp_path, text=de_bai(h3=4)), OPTS)
    assert any("### " in m for m in errors(r))


def test_h3_in_fence_not_counted(tmp_path):
    r = check_exercise(make(tmp_path, text=de_bai(h3=5, extra="```\n### giả\n```")), OPTS)
    assert r.status == "pass", r.findings


def test_1500_words_is_warning_and_900_is_fine(tmp_path):
    r = check_exercise(make(tmp_path, text=de_bai(words=900)), OPTS)
    assert r.status == "pass" and not any("số từ" in f.message for f in r.findings)  # 900 nằm trong dải mới 400-1300
    r = check_exercise(make(tmp_path / "b", text=de_bai(words=1500)), OPTS)
    assert not errors(r)
    assert any(f.severity == "warning" and "từ" in f.message for f in r.findings)


def test_code_words_not_counted(tmp_path):
    code = "```js\n" + prose(2000) + "\n```"
    r = check_exercise(make(tmp_path, text=de_bai(words=450, extra=code)), OPTS)
    assert r.status == "pass", r.findings


def test_banned_word_and_emoji(tmp_path):
    r = check_exercise(make(tmp_path, text=de_bai(extra="Tuyệt vời \U0001F600")), OPTS)
    assert len([m for m in errors(r)]) >= 2


# ---- Bài tập Python (pytest) và bài đặc biệt 16/17 ----
import importlib.util  # noqa: E402

import pytest  # noqa: E402

needs_pytest = pytest.mark.skipif(importlib.util.find_spec("pytest") is None,
                                  reason="Môi trường không có pytest để chạy bài tập Python")
RUNTIME = VerifyOptions(runtime=True)
TESTS_SRC = ("from calc import add\n\n\ndef test_add():\n    assert add(1, 2) == 3\n\n\n"
             "def test_zero():\n    assert add(0, 0) == 0\n")


def write_py(proj: Path, body: str) -> None:
    (proj / "tests").mkdir(parents=True, exist_ok=True)
    (proj / "calc.py").write_text(body, encoding="utf-8")
    (proj / "tests" / "test_calc.py").write_text(TESTS_SRC, encoding="utf-8")


def make_py(tmp_path, starter_body, solution_body="def add(a, b):\n    return a + b\n") -> Path:
    ex = make(tmp_path, n=3, starter=False, solution=False)
    (ex / "starter").mkdir()
    write_py(ex / "starter", starter_body)
    sol = solution_dir(ex)
    sol.mkdir(parents=True)
    write_py(sol, solution_body)
    return ex


@needs_pytest
def test_python_exercise_starter_partly_red_passes(tmp_path):
    ex = make_py(tmp_path, "def add(a, b):\n    return 0\n")
    r = check_exercise(ex, RUNTIME)
    assert not errors(r), r.findings
    assert r.detail["runtime"]["solution"]["runner"] == "pytest"
    assert r.detail["runtime"]["solution"]["passed"] == 2
    assert r.detail["runtime"]["starter"]["failed"] == 1


@needs_pytest
def test_python_exercise_starter_all_green_is_error(tmp_path):
    ex = make_py(tmp_path, "def add(a, b):\n    return a + b\n")
    assert any("starter" in m.lower() for m in errors(check_exercise(ex, RUNTIME)))


@needs_pytest
def test_python_exercise_solution_not_100_is_error(tmp_path):
    ex = make_py(tmp_path, "def add(a, b):\n    return 0\n", solution_body="def add(a, b):\n    return 0\n")
    assert any("Đáp án mẫu" in m for m in errors(check_exercise(ex, RUNTIME)))


RUBRIC_OK = (
    "### **Tiêu chí chấm điểm (AI / Mentor)**\n\n**Bài tập — Tổng điểm: 100 điểm**\n\n"
    "#### **1. Hiện thực hóa logic — 50 điểm**\n- Đạt test.\n\n"
    "#### **2. Dữ liệu biên — 30 điểm**\n- Chặn bẫy.\n\n"
    "#### **3. Chất lượng mã — 10 điểm**\n- Đặt tên.\n\n"
    "#### **4. Nộp bài — 10 điểm**\n- Đúng tên.\n\n"
    "#### **Điểm cộng khuyến khích (Bonus) — 10 điểm**\n- Viết thêm test.\n"
)

INCLASS_OK = (
    "# Bài tập tổng hợp trên lớp: Quản lý kho\n\n"
    "## 1. Mục tiêu bài tập\n- Vận dụng kiến thức của buổi học.\n\n"
    "## 2. Mô tả bối cảnh & Yêu cầu bài toán (Input / Output)\n- Kho nhận đơn liên tục.\n\n"
    "### Bảng ví dụ minh họa Input/Output:\n| Case | Input | Output |\n| :--- | :--- | :--- |\n| 1 | a | b |\n\n"
    "## 3. Các bước thực hiện & Quy định kỹ thuật\n- Thực thi trên Python.\n\n"
    "## 4. Checklist đánh giá kết quả (Nghiệm thu)\n- [ ] Đúng kết quả.\n"
)


def special(tmp_path, n=16, text=None, criteria=True) -> Path:
    base = tmp_path / "Bai tap"
    ex = base / f"{n}_tong_hop_demo"
    ex.mkdir(parents=True)
    (ex / "de_bai_bai_tap.md").write_text(text if text is not None else INCLASS_OK, encoding="utf-8")
    if criteria:
        (ex / "tieu_chi_cham_diem_ai.md").write_text(RUBRIC_OK, encoding="utf-8")
    return ex


def test_special_needs_only_brief_and_criteria(tmp_path):
    r = check_exercise(special(tmp_path), OPTS)
    assert r.status == "pass", r.findings
    assert not [f for f in r.findings if f.severity == "warning"]  # không cảnh báo vô nghĩa về 5 `###` hay số từ


def test_special_does_not_apply_regular_h3_and_word_rules(tmp_path):
    short = INCLASS_OK  # chỉ vài chục từ và có 1 tiêu đề `###`
    r = check_exercise(special(tmp_path, text=short), OPTS)
    assert r.status == "pass" and r.detail["h3_count"] == 1


def test_special_requires_four_sections_in_order(tmp_path):
    r = check_exercise(special(tmp_path, text=de_bai(h3=3)), OPTS)
    assert any("4 mục" in m for m in errors(r))
    swapped = INCLASS_OK.replace("## 3. Các bước", "## 5. Các bước")
    assert any("4 mục" in m for m in errors(check_exercise(special(tmp_path / "x", text=swapped), OPTS)))


def test_special_section_names_are_checked(tmp_path):
    renamed = INCLASS_OK.replace("## 4. Checklist đánh giá kết quả (Nghiệm thu)", "## 4. Phụ lục")
    assert any("mục `## 4.`" in m for m in errors(check_exercise(special(tmp_path, text=renamed), OPTS)))


def test_special_banned_word_and_emoji_stay_errors(tmp_path):
    r = check_exercise(special(tmp_path, text=INCLASS_OK + "Tuyệt vời \U0001F600\n"), OPTS)
    assert len(errors(r)) >= 2


def test_special_missing_criteria_and_empty_brief(tmp_path):
    ex = special(tmp_path, text="", criteria=False)
    msgs = " ".join(errors(check_exercise(ex, OPTS)))
    assert "tieu_chi_cham_diem_ai.md" in msgs and "de_bai_bai_tap.md" in msgs


def test_special_runtime_skipped_silently(tmp_path):
    r = check_exercise(special(tmp_path), RUNTIME)
    assert not errors(r) and r.skipped_reason in (None, "")
    assert "runtime" not in r.detail
    assert r.status != "skipped"


def test_fifteen_keeps_strict_rules(tmp_path):
    r = check_exercise(make(tmp_path, n=15, starter=False, solution=False, guide=False, text=de_bai(h3=3)), OPTS)
    msgs = " ".join(errors(r))
    assert "starter" in msgs and "dap_an_mau" in msgs and "huong_dan_bai_15.md" in msgs and "### " in msgs


# ---- Luật văn bản chung: thẻ ngoặc vuông, chữ HOA ----

def test_bracket_tag_and_all_caps_are_errors(tmp_path):
    r = check_exercise(make(tmp_path, text=de_bai(extra="[NOTE] Lưu ý quan trọng")), OPTS)
    assert any("[NOTE]" in m for m in errors(r))
    r = check_exercise(make(tmp_path / "b", text=de_bai(extra="TUYỆT ĐỐI KHÔNG ĐƯỢC SỬA TỆP NÀY")), OPTS)
    assert any("HOA" in m for m in errors(r))


def test_inline_code_and_code_blocks_are_not_flagged_as_caps_or_tags(tmp_path):
    extra = "Dùng `[A-Z]` và `SELECT FROM WHERE ORDER BY` trong truy vấn.\n\n```sql\nSELECT * FROM ORDERS WHERE STATUS = 1;\n```"
    r = check_exercise(make(tmp_path, text=de_bai(extra=extra)), OPTS)
    assert r.status == "pass", r.findings


def test_regular_title_label_is_not_a_bracket_tag(tmp_path):
    r = check_exercise(make(tmp_path, text=de_bai().replace("<center>Bài tập</center>", "<center>[Cơ bản 1] Sửa lỗi</center>")), OPTS)
    assert r.status == "pass", r.findings


# ---- Tiêu chí chấm: tổng 100 và có Bonus ----

def test_rubric_total_100_with_bonus_passes(tmp_path):
    ex = make(tmp_path)
    (ex / "tieu_chi_cham_diem_ai.md").write_text(RUBRIC_OK, encoding="utf-8")
    assert check_exercise(ex, OPTS).status == "pass"


def test_rubric_total_not_100_is_error(tmp_path):
    ex = make(tmp_path)
    (ex / "tieu_chi_cham_diem_ai.md").write_text(RUBRIC_OK.replace("— 50 điểm", "— 60 điểm"), encoding="utf-8")
    assert any("cộng 110" in m and "100" in m for m in errors(check_exercise(ex, OPTS)))


def test_rubric_without_bonus_is_error(tmp_path):
    ex = make(tmp_path)
    no_bonus = RUBRIC_OK.split("#### **Điểm cộng")[0]
    (ex / "tieu_chi_cham_diem_ai.md").write_text(no_bonus, encoding="utf-8")
    assert any("Bonus" in m for m in errors(check_exercise(ex, OPTS)))


def test_rubric_old_table_format_is_summed(tmp_path):
    ex = make(tmp_path)
    table = "| Tiêu chí | Điểm tối đa | Mô tả |\n| :--- | :--- | :--- |\n| A | 30đ | x |\n| B | 50đ | y |\n"
    (ex / "tieu_chi_cham_diem_ai.md").write_text(table, encoding="utf-8")
    msgs = errors(check_exercise(ex, OPTS))
    assert any("cộng 80" in m for m in msgs)


def test_rubric_banned_word_is_error(tmp_path):
    ex = make(tmp_path)
    (ex / "tieu_chi_cham_diem_ai.md").write_text(RUBRIC_OK + "\nTuyệt vời\n", encoding="utf-8")
    assert any("từ cấm" in m for m in errors(check_exercise(ex, OPTS)))


def test_rubric_unreadable_points_is_warning_only(tmp_path):
    r = check_exercise(make(tmp_path), OPTS)  # tiêu chí "tiêu chí": không có điểm
    assert r.status == "pass" and any(f.severity == "warning" and "điểm" in f.message for f in r.findings)
