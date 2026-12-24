"""`export-quiz`: quiz.json do agent viết -> md và xlsx đúng mẫu LMS."""
from __future__ import annotations

import hashlib
import json

import pytest

from core.harness.cli import main
from core.harness.options import VerifyOptions
from core.harness.pm_spec import init_from_pm
from core.harness.quiz_rules import ENTRANCE_PLAN, EXIT_PLAN
from core.harness.verify import verify_path
from tests.harness._pm_samples import fill_titles, write_pm

TYPES = ("SYNTAX", "EXECUTION_FLOW", "CODE_TRACE", "COMPARISON", "TRAP_PREDICTION")


def lesson_items():
    return [{"question": f"Đoạn mã số {n} của kho hàng in ra giá trị nào khi chạy?", "question_type": t,
             "options": [f"Giá trị {n}{i}" for i in range(4)], "correct_option_index": 0,
             "explanation": "Biến giữ giá trị gán sau cùng.", "instant_feedback": "Xem lại thứ tự gán."}
            for n, t in enumerate(TYPES, 1)]


def _stem(n):
    """Đề khác hẳn nhau để cổng chống câu gần trùng không bắt."""
    digest = hashlib.sha256(str(n).encode()).hexdigest()
    return " ".join(digest[i:i + 6] for i in range(0, 60, 6)) + "?"


def session_items(plan):
    out = []
    for count, difficulty, category, _ in plan:
        for _ in range(count):
            n = len(out) + 1
            out.append({"question_content": _stem(n),
                        "category": category, "difficulty": difficulty, "isCorrect": 1,
                        **{f"answer_{i}": f"Kết quả {n}{i}" for i in range(1, 5)},
                        **{f"explanation_answer_{i}": f"Lý do {n}{i}" for i in range(1, 5)}})
    return out


def write(folder, name, items):
    folder.mkdir(parents=True)
    path = folder / name
    path.write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
    return path


def errors(folder, kind):
    report = verify_path(folder, VerifyOptions(kind=kind))
    return [f.message for r in report.results for f in r.findings if f.severity == "error"]


def test_lesson_quiz_passes_the_real_gate(tmp_path):
    folder = tmp_path / "Session 02 - Variables" / "Lesson 01 - Intro" / "lesson_quiz"
    path = write(folder, "quiz.json", lesson_items())
    assert main(["export-quiz", str(path), "--balance"]) == 0
    assert sorted(p.name for p in folder.iterdir()) == ["lesson_quiz_s02_l01.xlsx", "quiz.json", "quiz.md"]
    assert errors(folder, "quiz_lesson") == []
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert len({q["correct_option_index"] for q in saved}) > 1
    assert all(q["options"][q["correct_option_index"]].endswith("0") for q in saved)


@pytest.mark.parametrize("name, plan", [("entrance_quiz", ENTRANCE_PLAN), ("exit_quiz", EXIT_PLAN)])
def test_session_quiz_passes_the_real_gate(tmp_path, name, plan):
    folder = tmp_path / "Session 04 - Branching" / name
    path = write(folder, f"{name}.json", session_items(plan))
    assert main(["export-quiz", str(path), "--balance"]) == 0
    assert (folder / f"{name}.xlsx").is_file() and (folder / f"{name}.md").is_file()
    assert errors(folder, "quiz_session") == []


@pytest.mark.parametrize("change, words", [
    ({"answer_3": ""}, "Câu 2"), ({"isCorrect": 5}, "Câu 2"), ({"explanation_answer_2": None}, "Câu 2"),
    ({"difficulty": ""}, "Câu 2")])
def test_incomplete_questions_are_named_and_nothing_is_written(tmp_path, capsys, change, words):
    items = session_items(EXIT_PLAN)
    items[1].update(change)
    path = write(tmp_path / "Session 01 - A" / "exit_quiz", "exit_quiz.json", items)
    assert main(["export-quiz", str(path)]) == 1
    assert words in capsys.readouterr().err
    assert [p.name for p in path.parent.iterdir()] == ["exit_quiz.json"]


def test_quiz_title_is_the_vietnamese_one_of_the_pm(tmp_path):
    spec = init_from_pm(write_pm(tmp_path / "pm.xlsx"), tmp_path / "mon").path
    fill_titles(spec)
    folder = spec.parent / "Session 02 - Topic 02" / "Lesson 01 - Part 01" / "lesson_quiz"
    assert main(["export-quiz", str(write(folder, "quiz.json", lesson_items()))]) == 0
    assert (folder / "quiz.md").read_text(encoding="utf-8").splitlines()[0] == "# Quiz lesson: Bài 2.1"


def test_unknown_folder_and_broken_json(tmp_path, capsys):
    assert main(["export-quiz", str(write(tmp_path / "khac", "quiz.json", lesson_items()))]) == 1
    assert "lesson_quiz" in capsys.readouterr().err
    path = write(tmp_path / "Session 01 - A" / "exit_quiz", "exit_quiz.json", [])
    path.write_text("[", encoding="utf-8")
    assert main(["export-quiz", str(path)]) == 1
    assert main(["export-quiz", str(tmp_path / "none.json")]) == 1
