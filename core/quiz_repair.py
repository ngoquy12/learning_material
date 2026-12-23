"""Sửa quiz theo từng câu: chỉ viết lại những câu bị cổng báo lỗi, các câu đã đạt giữ nguyên.

`repair_quiz(quiz, rewrite)` kiểm bằng `validate_quiz_json`, lấy số câu từ tiền tố "Câu N:" của mỗi lỗi, gọi `rewrite(item, messages)`
(một lần gọi model cho một câu) rồi kiểm lại. Bản sửa bị loại nếu đổi nội dung đáp án đúng hoặc số phương án, vì khi đó
`correct_option_index` có thể không còn khớp.
"""
from __future__ import annotations

import copy
import re
from typing import Any, Callable, Dict, List, Tuple

from core.validators.quiz_validator import validate_quiz_json

Rewrite = Callable[[Dict[str, Any], List[str]], Dict[str, Any]]


def failing_question_numbers(errors: List[str]) -> Dict[int, List[str]]:
    """{số câu (từ 1): [thông báo lỗi của câu đó]}."""
    found: Dict[int, List[str]] = {}
    for message in errors:
        m = re.match(r"Câu\s+(\d+)\s*:", message)
        if m:
            found.setdefault(int(m.group(1)), []).append(message)
    return found


def fix_closing_fences(text: str) -> str:
    """Thẻ đóng khối mã phải là ``` trơn: dòng ```nhãn nằm trong khối đang mở được đổi về ``` (sửa bằng code, không gọi model)."""
    out, is_open = [], False
    for line in str(text).split("\n"):
        stripped = line.strip()
        if stripped.startswith("```"):
            if is_open:
                line, is_open = line[: len(line) - len(line.lstrip())] + "```", False
            else:
                is_open = True
        out.append(line)
    return "\n".join(out)


def _mechanical_fix(item: Any) -> Any:
    if not isinstance(item, dict):
        return item
    fixed = dict(item)
    for key in ("question", "explanation", "instant_feedback"):
        if isinstance(fixed.get(key), str):
            fixed[key] = fix_closing_fences(fixed[key])
    if isinstance(fixed.get("options"), list):
        fixed["options"] = [fix_closing_fences(o) if isinstance(o, str) else o for o in fixed["options"]]
    return fixed


def _correct_text(item: Dict[str, Any]) -> Tuple[int, str]:
    options = item.get("options") or []
    idx = item.get("correct_option_index")
    text = str(options[idx]) if isinstance(idx, int) and not isinstance(idx, bool) and 0 <= idx < len(options) else ""
    return len(options), text


def _keeps_answer(before: Dict[str, Any], after: Any) -> bool:
    return isinstance(after, dict) and _correct_text(before) == _correct_text(after) and bool(_correct_text(before)[1])


def repair_quiz(quiz: List[Dict[str, Any]], rewrite: Rewrite, max_rounds: int = 2, **validate_kwargs: Any) -> Tuple[List[Dict[str, Any]], List[str]]:
    """Trả (quiz đã sửa, lỗi còn lại). Chỉ thay những câu bị báo lỗi; lỗi khi gọi model không làm mất bộ quiz."""
    validate_kwargs.setdefault("require_feedback", True)
    repaired = [_mechanical_fix(item) for item in copy.deepcopy(quiz)]
    _, errors = validate_quiz_json(repaired, **validate_kwargs)
    for _ in range(max_rounds):
        failing = failing_question_numbers(errors)
        if not failing:
            break
        for number, messages in failing.items():
            if not 1 <= number <= len(repaired) or not isinstance(repaired[number - 1], dict):
                continue
            before = repaired[number - 1]
            try:
                after = rewrite(copy.deepcopy(before), messages)
            except Exception:  # noqa: BLE001 - lỗi mạng/model: giữ bản cũ, vòng sau thử lại hoặc trả lỗi còn lại
                continue
            after = _mechanical_fix(after)
            if _keeps_answer(before, after):
                repaired[number - 1] = after
        _, errors = validate_quiz_json(repaired, **validate_kwargs)
    return repaired, errors


def _items_of(data: Any) -> List[Dict[str, Any]]:
    if isinstance(data, dict):
        return data.get("lesson_quiz") or data.get("quiz") or data.get("questions") or []
    return data if isinstance(data, list) else []


def repair_quiz_dir(quiz_dir: Any, rewrite: Rewrite, max_rounds: int = 2) -> Dict[str, Any]:
    """Sửa tại chỗ thư mục `lesson_quiz` (quiz.json, quiz.md, xlsx). Không đụng tệp nếu quiz đã đạt hoặc sửa không hết lỗi.

    Trả {"status": "pass" | "repaired" | "unresolved" | "missing", "fixed": [số câu], "remaining": [lỗi]}."""
    import json
    from pathlib import Path

    from core.quiz_excel import export_lesson_quiz_to_excel, write_lesson_quiz_markdown, write_together

    folder = Path(quiz_dir)
    json_path = folder / "quiz.json"
    if not json_path.is_file():
        return {"status": "missing", "fixed": [], "remaining": []}
    data = json.loads(json_path.read_text(encoding="utf-8"))
    items = _items_of(data)
    if not items:  # tệp giữ chỗ: chưa sinh được quiz, phải sinh lại chứ không sửa được
        return {"status": "missing", "fixed": [], "remaining": []}
    repaired, remaining = repair_quiz(items, rewrite, max_rounds)
    changed = [i + 1 for i, (a, b) in enumerate(zip(items, repaired)) if a != b]
    if remaining:
        return {"status": "unresolved", "fixed": changed, "remaining": remaining}
    if not changed:
        return {"status": "pass", "fixed": [], "remaining": []}
    if isinstance(data, dict):
        key = next(k for k in ("lesson_quiz", "quiz", "questions") if data.get(k))
        data[key] = repaired
    else:
        data = repaired
    md_path = folder / "quiz.md"
    title = folder.parent.name
    if md_path.is_file():
        first = md_path.read_text(encoding="utf-8").splitlines()[:1]
        if first and first[0].startswith("# "):
            title = first[0][2:].split(":", 1)[-1].strip() or title
    outputs = [(xlsx, lambda path: export_lesson_quiz_to_excel(repaired, str(path))) for xlsx in folder.glob("*.xlsx")]
    outputs += [
        (json_path, lambda path: path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")),
        (md_path, lambda path: write_lesson_quiz_markdown(repaired, str(path), title)),
    ]
    write_together(outputs)
    return {"status": "repaired", "fixed": changed, "remaining": []}
