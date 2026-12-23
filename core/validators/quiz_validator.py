# core/validators/quiz_validator.py
"""
Quiz Linter & Validator.

Kiểm một danh sách câu hỏi trước khi ghi ra tệp: cấu trúc, cụm viện dẫn (kể cả `instant_feedback`),
phương án chung chung, từ cấm, tham chiếu chữ cái phương án và chuẩn mã nguồn. Danh sách cụm/phương án nằm ở
core/harness/quiz_rules.py, từ cấm ở core/harness/text_rules.py; ở đây không giữ danh sách riêng.

Hiểu cả hai dạng khóa: quiz lesson (`question`, `options`, `explanation`, `instant_feedback`) và quiz session
(`question_content`, `answer_1..4`, `explanation_answer_1..4`).
"""
import re
from typing import Any, Dict, List, Tuple, Union

from core.harness.quiz_rules import (
    correct_is_unique_extreme,
    find_forbidden_options,
    find_option_letter_refs,
    find_referral_phrases,
    option_length_issue,
    question_length_issue,
)
from core.harness.text_rules import find_banned_words
from core.validators.master_validator import register_validator

_BAD_CLOSING_FENCE = re.compile(r"```[a-z]*[\s\S]+?```[a-z]+")


def _normalize(item: Dict[str, Any]) -> Dict[str, Any]:
    """Đưa một câu về dạng chung; `session` cho biết câu thuộc bộ quiz session."""
    session = "question_content" in item or "answer_1" in item
    if session:
        options = [str(item.get(f"answer_{i}") or "") for i in range(1, 5)]
        explanations = [str(item.get(f"explanation_answer_{i}") or "") for i in range(1, 5)]
        try:
            correct = int(str(item.get("isCorrect", 1)).strip()) - 1  # câu session mới sinh: đáp án đúng ở answer_1
        except ValueError:
            correct = -1
        return {"session": True, "question": str(item.get("question_content") or item.get("question") or ""),
                "options": options, "explanations": explanations, "feedback": None, "correct": correct}
    options = item.get("options") or []
    idx = item.get("correct_option_index")
    return {"session": False, "question": str(item.get("question") or ""),
            "options": [str(o) for o in options], "explanations": [str(item.get("explanation") or "")],
            "feedback": item.get("instant_feedback"),
            "correct": idx if isinstance(idx, int) and not isinstance(idx, bool) else -1}


def validate_quiz_json(quiz_data: List[Dict[str, Any]], lesson_scope_rules: Dict[str, Any] = None,
                       require_feedback: bool = False) -> Tuple[bool, List[str]]:
    """`require_feedback=True` (quiz lesson do agent sinh) bắt buộc có `instant_feedback`; mặc định chỉ bắt khi có khóa mà rỗng.

    Kiểm cấu trúc và chất lượng từng câu; mỗi lỗi bắt đầu bằng "Câu N" để trả lại cho model sửa."""
    errors: List[str] = []
    from core.code_style import find_code_style_issues

    longest_correct: List[int] = []
    for i, item in enumerate(quiz_data, 1):
        if not isinstance(item, dict):
            errors.append(f"Câu {i}: không phải đối tượng JSON")
            continue
        q = _normalize(item)
        question, options, explanations, feedback = q["question"], q["options"], q["explanations"], q["feedback"]

        if len(options) != 4 or any(not o.strip() for o in options):
            errors.append(f"Câu {i}: cần đúng 4 phương án không rỗng, hiện có {len([o for o in options if o.strip()])}")
        if not q["session"]:
            idx = item.get("correct_option_index")
            if isinstance(idx, bool) or not isinstance(idx, int) or not 0 <= idx <= 3:
                errors.append(f"Câu {i}: correct_option_index phải là số nguyên 0-3")

        # Chống khoanh bừa: đề ngắn, 4 phương án cùng cỡ.
        for issue in (question_length_issue(question), option_length_issue(options)):
            if issue:
                errors.append(f"Câu {i}: {issue}")
        if len(options) == 4 and correct_is_unique_extreme(options, q["correct"])[0]:
            longest_correct.append(i)

        stem_text = " ".join([question, *options, *explanations])
        for word in find_banned_words(stem_text + " " + str(feedback or "")):
            errors.append(f"Câu {i}: dùng từ/cụm bị cấm '{word}'")
        for phrase in find_referral_phrases(stem_text):
            errors.append(f"Câu {i}: viện dẫn nguồn '{phrase}' (câu hỏi, phương án và lời giải phải đứng độc lập)")
        for opt in find_forbidden_options(options):
            errors.append(f"Câu {i}: phương án chung chung bị cấm: '{opt}'")
        for ref in find_option_letter_refs(" ".join([*explanations, str(feedback or "")])):
            errors.append(f"Câu {i}: lời giải/phản hồi nêu chữ cái phương án ('{ref}'); phương án bị xáo vị trí sau khi sinh, hãy nêu nội dung phương án")

        if not q["session"]:
            if (feedback is None and not require_feedback) :
                pass
            elif feedback is None or not str(feedback).strip():
                errors.append(f"Câu {i}: thiếu `instant_feedback` (phản hồi khi chọn sai nêu khái niệm cần ôn và hiểu lầm thường gặp)")
            else:
                for phrase in find_referral_phrases(str(feedback)):
                    errors.append(
                        f"Câu {i}: phản hồi khi chọn sai (`instant_feedback`) viện dẫn nguồn '{phrase}'; "
                        "chỉ nêu khái niệm cần ôn và hiểu lầm thường gặp, không nêu mục hay bài đọc")

        if _BAD_CLOSING_FENCE.search(question) or any(_BAD_CLOSING_FENCE.search(o) for o in options):
            errors.append(f"Câu {i}: thẻ đóng khối mã bị gắn nhãn ngôn ngữ (```python); thẻ đóng phải là ``` trơn")

        style_issues: List[str] = []
        for field in [question, *options, *explanations]:
            style_issues += [m for m in find_code_style_issues(field) if m not in style_issues]
        for issue in style_issues:
            errors.append(f"Câu {i}: {issue}")

    # Từ 2 câu trở lên có đáp án đúng là phương án dài nhất duy nhất (quá 25% bộ 5 câu) thì sinh viên đoán được theo độ dài.
    # Mỗi câu một lỗi với tiền tố "Câu N:" để quiz_repair sửa đúng câu đó.
    if len(longest_correct) >= 2:
        for number in longest_correct:
            errors.append(f"Câu {number}: đáp án đúng là phương án dài nhất; viết các phương án nhiễu dài ngang hoặc dài hơn đáp án đúng")

    return len(errors) == 0, errors


@register_validator("QUIZ")
def validate_quiz(quiz_data: Union[List[Dict[str, Any]], Dict[str, Any]], lesson_scope_rules: Dict[str, Any] = None) -> Tuple[bool, List[str]]:
    """Điểm vào của Master Validator cho tài nguyên QUIZ."""
    if isinstance(quiz_data, dict):
        quiz_data = quiz_data.get("questions") or quiz_data.get("lesson_quiz") or quiz_data.get("quiz") or []
    if not isinstance(quiz_data, list):
        return False, ["Dữ liệu Quiz không đúng định dạng (yêu cầu danh sách câu hỏi)."]
    return validate_quiz_json(quiz_data, lesson_scope_rules)
