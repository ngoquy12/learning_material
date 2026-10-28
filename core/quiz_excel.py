import json
import openpyxl
import os
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter
from pathlib import Path
from typing import List, Dict, Any

from core.harness.quiz_rules import needs_review_path


def _write_needs_review_marker(questions: List[Dict[str, Any]], xlsx_path: str) -> None:
    """Bộ có câu còn vi phạm sau 3 lần thử (quiz_engine đánh dấu `needs_review`) thì ghi tệp cạnh xlsx để cổng và giảng viên thấy."""
    marker = needs_review_path(xlsx_path)
    flagged = [q for q in questions if q.get("needs_review")]
    if not flagged:
        if marker.exists():
            marker.unlink()
        return
    reasons: List[str] = []
    for q in flagged:
        reasons += [r for r in q.get("review_reasons", []) if r not in reasons]
    payload = {"needs_review": True, "questions": [q.get("STT") for q in flagged], "reasons": reasons}
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[Quiz Excel] Bộ quiz CẦN DUYỆT TAY ({len(flagged)} câu còn vi phạm): {marker}")


def export_quiz_to_excel(questions: List[Dict[str, Any]], file_path: str):
    """
    Exports a list of quiz questions to a standardized E-learning Excel format (sheet `Quiz Bank`, 13 columns).
    Vị trí đáp án đúng đã được cân bằng ở quiz_engine (balance_session_answers); ở đây chỉ ghi tệp.
    Câu nào mang cờ `needs_review` thì ghi thêm tệp `<tên xlsx>.needs_review.json` cạnh xlsx.
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    if ws is None:
        raise ValueError("Workbook has no active worksheet.")
    ws.title = "Quiz Bank"
    
    # Columns schema
    headers = [
        "STT", "question_content", 
        "answer_1", "explanation_answer_1",
        "answer_2", "explanation_answer_2",
        "answer_3", "explanation_answer_3",
        "answer_4", "explanation_answer_4",
        "isCorrect", "difficulty", "category"
    ]
    
    # Styles
    header_font = Font(name="Arial", size=11, bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    center_align = Alignment(horizontal="center", vertical="center")
    left_align = Alignment(horizontal="left", vertical="center", wrap_text=True)
    
    thin_border = Border(
        left=Side(style='thin', color='D9D9D9'),
        right=Side(style='thin', color='D9D9D9'),
        top=Side(style='thin', color='D9D9D9'),
        bottom=Side(style='thin', color='D9D9D9')
    )
    
    # Write headers
    for col_idx, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_idx, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = center_align
        cell.border = thin_border
        
    # Write rows
    for row_idx, q in enumerate(questions, 2):
        ws.cell(row=row_idx, column=1, value=row_idx - 1).alignment = center_align # STT
        ws.cell(row=row_idx, column=2, value=q.get("question_content", "")).alignment = left_align
        ws.cell(row=row_idx, column=3, value=q.get("answer_1", "")).alignment = left_align
        ws.cell(row=row_idx, column=4, value=q.get("explanation_answer_1", "")).alignment = left_align
        ws.cell(row=row_idx, column=5, value=q.get("answer_2", "")).alignment = left_align
        ws.cell(row=row_idx, column=6, value=q.get("explanation_answer_2", "")).alignment = left_align
        ws.cell(row=row_idx, column=7, value=q.get("answer_3", "")).alignment = left_align
        ws.cell(row=row_idx, column=8, value=q.get("explanation_answer_3", "")).alignment = left_align
        ws.cell(row=row_idx, column=9, value=q.get("answer_4", "")).alignment = left_align
        ws.cell(row=row_idx, column=10, value=q.get("explanation_answer_4", "")).alignment = left_align
        ws.cell(row=row_idx, column=11, value=q.get("isCorrect", 1)).alignment = center_align
        ws.cell(row=row_idx, column=12, value=q.get("difficulty", 1)).alignment = center_align
        ws.cell(row=row_idx, column=13, value=q.get("category", "BÀI MỚI")).alignment = center_align
        
        for col_idx in range(1, 14):
            ws.cell(row=row_idx, column=col_idx).border = thin_border
            
    # Auto-adjust column widths with safety limits
    for col in ws.columns:
        max_len = 0
        for cell in col:
            val_str = str(cell.value or '')
            # Simple length heuristic
            if len(val_str) > max_len:
                max_len = len(val_str)
        col_letter = get_column_letter(col[0].column or 1)
        ws.column_dimensions[col_letter].width = min(max(max_len + 3, 10), 60)
        
    abs_path = os.path.abspath(file_path)
    if os.name == 'nt' and not abs_path.startswith('\\\\?\\'):
        abs_path = '\\\\?\\' + abs_path
    os.makedirs(os.path.dirname(abs_path), exist_ok=True)
    saved_path = file_path
    try:
        wb.save(abs_path)
    except PermissionError:
        alt_path = abs_path.replace('.xlsx', '_new.xlsx')
        wb.save(alt_path)
        saved_path = alt_path[4:] if alt_path.startswith('\\\\?\\') else alt_path
        print(f"[Quiz Excel Warning] File locked by external process. Saved to: {alt_path}")
    _write_needs_review_marker(questions, saved_path)

# Chuẩn import quiz lesson của LMS (tệp mẫu quiz_import_template.xlsx): một câu một hàng,
# 16 cột đúng thứ tự dưới đây. Cổng core/harness/gates/quiz.py kiểm tra đúng tên sheet và hàng tiêu đề này.
LESSON_IMPORT_SHEET = "Template Import Quiz"
LESSON_IMPORT_HEADERS = (
    "question_content", "type", "points",
    "answer_1", "answer_2", "answer_3", "answer_4", "answer_5", "answer_6",
    "right_1", "right_2", "right_3", "right_4", "right_5", "right_6", "isCorrect",
)
MAX_IMPORT_OPTIONS = 6
_OPTION_LETTERS = "ABCDEF"


def _lesson_options(q: Dict[str, Any]) -> List[str]:
    options = q.get("options")
    if not options or not isinstance(options, list):
        options = [q.get(f"answer_{i}", "") for i in range(1, MAX_IMPORT_OPTIONS + 1)]
        while options and not options[-1]:
            options.pop()
    return ["" if o is None else str(o) for o in options]


def _correct_indexes(q: Dict[str, Any]) -> List[int]:
    """Chỉ số đáp án đúng (0-based). `correct_option_index` có thể là số hoặc list (nhiều đáp án)."""
    raw = q.get("correct_option_index")
    if raw is None and q.get("isCorrect") not in (None, ""):
        # Bản ghi đã mang sẵn isCorrect dạng '3' hoặc '1,3' (1-based).
        try:
            return [int(x) - 1 for x in str(q["isCorrect"]).split(",") if str(x).strip()]
        except ValueError:
            return [0]
    values = raw if isinstance(raw, (list, tuple)) else [0 if raw is None else raw]
    out = []
    for v in values:
        try:
            out.append(int(str(v).strip()))
        except ValueError:
            continue
    return sorted(set(out)) or [0]


def _lesson_import_row(q: Dict[str, Any]) -> List[Any]:
    options = _lesson_options(q)
    if len(options) > MAX_IMPORT_OPTIONS:
        print(f"  [Quiz Excel Warning] Câu hỏi có {len(options)} phương án, chuẩn import chỉ nhận {MAX_IMPORT_OPTIONS}; bỏ phần thừa.")
        options = options[:MAX_IMPORT_OPTIONS]
    correct = _correct_indexes(q)
    multiple = len(correct) > 1
    # Mặc định theo tệp mẫu LMS: câu một đáp án 1 điểm, câu nhiều đáp án 2 điểm.
    default_points = 2 if multiple else 1
    points = q.get("points", default_points)
    points = points if isinstance(points, int) and not isinstance(points, bool) and points > 0 else default_points
    answers = options + [None] * (MAX_IMPORT_OPTIONS - len(options))
    return [
        q.get("question") or q.get("question_content") or "",
        "MULTIPLE_CHOICE" if multiple else "SINGLE_CHOICE",
        points,
        *answers,
        *([None] * MAX_IMPORT_OPTIONS),  # right_1..right_6 chỉ dùng cho câu nối (MATCHING)
        ",".join(str(i + 1) for i in correct),
    ]


def export_lesson_quiz_to_excel(questions: List[Dict[str, Any]], file_path: str):
    """
    Xuất quiz lesson theo chuẩn import LMS (quiz_import_template.xlsx), sheet `Template Import Quiz`:
    16 cột `question_content, type, points, answer_1..answer_6, right_1..right_6, isCorrect`, một câu một hàng.

    Câu một đáp án: type=SINGLE_CHOICE, points=1 (số nguyên; câu nhiều đáp án points=2), isCorrect là số thứ tự đáp án đúng dạng chuỗi
    ('1'..'6'). `correct_option_index` là list nhiều phần tử -> MULTIPLE_CHOICE, isCorrect dạng '1,3'.
    Đầu vào là các câu của quiz.json (`question`, `options`, `correct_option_index` 0-based, ...).
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    if ws is None:
        raise ValueError("Workbook has no active worksheet.")
    ws.title = LESSON_IMPORT_SHEET

    header_font = Font(bold=True, color="FFFFFFFF")
    header_fill = PatternFill(start_color="FF4F46E5", end_color="FF4F46E5", fill_type="solid")
    for col_idx, header in enumerate(LESSON_IMPORT_HEADERS, 1):
        cell = ws.cell(row=1, column=col_idx, value=header)
        cell.font = header_font
        cell.fill = header_fill

    for row_idx, q in enumerate(questions, 2):
        for col_idx, value in enumerate(_lesson_import_row(q), 1):
            ws.cell(row=row_idx, column=col_idx, value=value)

    # Độ rộng cột như tệp mẫu.
    for letter, width in (("A", 45), ("B", 18), ("C", 10), ("D", 25), ("P", 15)):
        ws.column_dimensions[letter].width = width

    abs_path = os.path.abspath(file_path)
    if os.name == 'nt' and not abs_path.startswith('\\\\?\\'):
        abs_path = '\\\\?\\' + abs_path
    os.makedirs(os.path.dirname(abs_path), exist_ok=True)
    try:
        wb.save(abs_path)
    except PermissionError:
        alt_path = abs_path.replace('.xlsx', '_new.xlsx')
        wb.save(alt_path)
        print(f"[Quiz Excel Warning] File locked by external process. Saved to: {alt_path}")


def _clean_md_field(text: Any) -> str:
    """Bỏ vạch `---` dính ở cuối trường (dấu vết khi tách từ md cũ) để không lặp vạch ngăn câu."""
    value = "" if text is None else str(text).strip()
    while value.endswith("---"):
        value = value[:-3].rstrip()
    return value


def write_lesson_quiz_markdown(questions: List[Dict[str, Any]], file_path: str, lesson_title: str) -> None:
    """
    Ghi quiz.md của lesson theo định dạng mà cổng quiz_lesson (core/harness/gates/quiz.py) đọc:
    `### Câu N (QUESTION_TYPE)`, phương án `A. ..`, `**Đáp án đúng:**`, `**Giải thích:**`,
    `**Phản hồi khi chọn sai:**`, mỗi câu kết thúc bằng `---`.
    """
    lines = [f"# Quizz lesson: {lesson_title}".rstrip(), ""]
    for n, q in enumerate(questions, 1):
        q_type = str(q.get("question_type") or "").strip()
        lines.append(f"### Câu {n} ({q_type})" if q_type else f"### Câu {n}")
        lines.append(_clean_md_field(q.get("question") or q.get("question_content")))
        lines.append("")
        for letter, opt in zip(_OPTION_LETTERS, _lesson_options(q)):
            lines.append(f"{letter}. {_clean_md_field(opt)}")
        lines.append("")
        answer = ", ".join(_OPTION_LETTERS[i] for i in _correct_indexes(q) if 0 <= i < len(_OPTION_LETTERS))
        lines += [f"**Đáp án đúng:** {answer}", ""]
        lines += [f"**Giải thích:** {_clean_md_field(q.get('explanation'))}", ""]
        lines += [f"**Phản hồi khi chọn sai:** {_clean_md_field(q.get('instant_feedback'))}", ""]
        lines += ["---", ""]
    path = Path(file_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def write_session_quiz_markdown(questions: List[Dict[str, Any]], file_path: str, title: str) -> None:
    """
    Ghi tệp md của bộ quiz session (13 cột xlsx của export_quiz_to_excel) theo định dạng cổng quiz_session đọc:
    nhóm `## Nhóm: <category>`, `### Câu N`, phương án `A. ..`, `**Đáp án đúng:**` và lời giải từng phương án `- A: ..`.
    Gọi SAU export_quiz_to_excel để md và xlsx lấy cùng một thứ tự câu và đáp án.
    """
    lines = [f"# {title}".rstrip(), "", f"Bộ ngân hàng {len(questions)} câu trắc nghiệm, mỗi câu 4 phương án.", ""]
    group = None
    for n, q in enumerate(questions, 1):
        category = str(q.get("category") or "").strip()
        bloom = str(q.get("bloom") or "").strip()
        key = (category, bloom, q.get("difficulty") if bloom else None)
        if category and key != group:
            group = key
            title_extra = f" - {bloom} (độ khó {q.get('difficulty')})" if bloom else ""
            lines += [f"## Nhóm: {category}{title_extra}", ""]
        lines += [f"### Câu {n}", _clean_md_field(q.get("question_content")), ""]
        answers = [" ".join(_clean_md_field(q.get(f"answer_{i}")).split()) for i in range(1, 5)]
        for letter, text in zip("ABCD", answers):
            lines.append(f"{letter}. {text}")
        correct = q.get("isCorrect", 1)
        try:
            correct_index = max(1, min(4, int(correct)))
        except (TypeError, ValueError):
            correct_index = 1
        lines += ["", f"**Đáp án đúng:** {'ABCD'[correct_index - 1]}", ""]
        for i, letter in enumerate("ABCD", 1):
            lines.append(f"- {letter}: " + " ".join(_clean_md_field(q.get(f"explanation_answer_{i}")).split()))
        lines += ["", "---", ""]
    path = Path(file_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")
