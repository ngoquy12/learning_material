"""build_homework.py phải tự xáo phương án trắc nghiệm và đổi theo mọi chỗ gọi tên A đến D."""
import importlib.util
import re
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "goi_ky_nang_hoc_lieu/skills/chinese_lesson_generator/scripts/build_homework.py"
_spec = importlib.util.spec_from_file_location("chinese_build_homework", SCRIPT)
hw = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hw)

CRIT = [["Đủ ý chính", 10]]


def make_spec(**extra) -> dict:
    """Hai câu trắc nghiệm đều soạn đáp án đúng ở A, đúng như người soạn hay làm."""
    mc = [
        {"prompt": "Câu một", "options": ["能", "看", "吃", "在"], "answer": "A. 能 néng.",
         "criteria": "Chọn đúng A được 10 điểm. Phương án B là xem, C là ăn, D là ở."},
        {"prompt": "Câu hai", "options": ["大", "小", "多", "少"], "answer": "A. 大 dà.",
         "criteria": [["Chọn đúng A, không chọn B là nhỏ, C là nhiều, D là ít", 10]]},
    ]
    other = {"name": "Phần chữ", "lms_type": "Tự luận", "level": "Khá", "instruction": "Viết.",
             "items": [{"prompt": "Viết chữ", "answer": "能 néng.", "criteria": CRIT}]}
    quiz = {"name": "Trắc nghiệm", "lms_type": "Trắc nghiệm", "level": "Dễ", "instruction": "Chọn.", "items": mc}
    return {"title": "Buổi thử", "parts": [other, quiz, other, other],
            "notebook": {"instruction": "Viết từ mới.", "criteria": CRIT}, **extra}


def mc_items(spec: dict):
    md, data, errs = hw.build(spec)
    assert errs == []
    return md, [i for i in data["items"] if i.get("options")]


def test_correct_answers_do_not_share_a_position():
    _, items = mc_items(make_spec())
    letters = [i["answer"][0] for i in items]
    assert len(set(letters)) == len(letters)
    for item, correct in zip(items, ["能", "大"]):
        assert item["options"]["ABCD".index(item["answer"][0])] == correct


@pytest.mark.parametrize("seed", range(8))
def test_letters_in_criteria_follow_their_options(seed):
    _, (one, two) = mc_items(make_spec(seed=seed))
    meaning = {"xem": "看", "ăn": "吃", "ở": "在"}
    named = re.findall(r"\b([A-D]) là (xem|ăn|ở)\b", one["criteria"])
    assert len(named) == 3
    for letter, word in named:
        assert one["options"]["ABCD".index(letter)] == meaning[word]
    assert f"Chọn đúng {one['answer'][0]} " in one["criteria"]

    meaning = {"nhỏ": "小", "nhiều": "多", "ít": "少"}
    named = re.findall(r"\b([A-D]) là (nhỏ|nhiều|ít)\b", two["criteria"][0][0])
    assert len(named) == 3
    for letter, word in named:
        assert two["options"]["ABCD".index(letter)] == meaning[word]


def test_markdown_shows_the_same_order_as_json():
    md, items = mc_items(make_spec())
    for item in items:
        assert "\n".join(f"- {letter}. {opt}" for letter, opt in zip("ABCD", item["options"])) in md
        assert f"**Đáp án đúng:** {item['answer']}" in md


def test_rebuild_is_stable_and_leaves_the_spec_untouched():
    spec = make_spec()
    first = hw.build(spec)
    assert hw.build(spec) == first
    assert spec == make_spec()


def test_keep_option_order_leaves_the_order_as_written():
    spec = make_spec(keep_option_order=True)
    _, items = mc_items(spec)
    assert [i["options"] for i in items] == [i["options"] for i in spec["parts"][1]["items"]]
    assert [i["answer"][0] for i in items] == ["A", "A"]
