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


def test_900_words_is_warning(tmp_path):
    r = check_exercise(make(tmp_path, text=de_bai(words=900)), OPTS)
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


def special(tmp_path, n=16, text=None, criteria=True) -> Path:
    base = tmp_path / "Bai tap"
    ex = base / f"{n}_tong_hop_demo"
    ex.mkdir(parents=True)
    (ex / "de_bai_bai_tap.md").write_text(text if text is not None else de_bai(h3=3), encoding="utf-8")
    if criteria:
        (ex / "tieu_chi_cham_diem_ai.md").write_text("tiêu chí", encoding="utf-8")
    return ex


@pytest.mark.parametrize("n", [16, 17])
def test_special_needs_only_brief_and_criteria(tmp_path, n):
    r = check_exercise(special(tmp_path, n=n), OPTS)
    assert not errors(r), r.findings
    assert any(f.severity == "warning" and "###" in f.message for f in r.findings)


def test_special_h3_and_words_are_warnings(tmp_path):
    r = check_exercise(special(tmp_path, text=de_bai(h3=2, words=100)), OPTS)
    assert not errors(r), r.findings
    assert sum(1 for f in r.findings if f.severity == "warning") >= 2


def test_special_banned_word_and_emoji_stay_errors(tmp_path):
    r = check_exercise(special(tmp_path, text=de_bai(h3=3, extra="Tuyệt vời \U0001F600")), OPTS)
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
