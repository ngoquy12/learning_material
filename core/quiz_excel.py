import json
import openpyxl
import os
import tempfile
from openpyxl.styles import Font, Alignment, PatternFill
from pathlib import Path
from typing import List, Dict, Any

from core.course_layout import to_long_path
from core.lms_html import to_lms_html
from core.harness.quiz_rules import (
    DIFFICULTY_CODES,
    DIFFICULTY_LABELS_VI,
    NEW_LESSON,
    OLD_LESSON,
    SESSION_GUIDE_SHEET,
    SESSION_IMPORT_HEADERS,
    SESSION_IMPORT_SHEET,
    needs_review_path,
    normalize_difficulty,
)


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


def sync_lesson_quiz_marker(xlsx_path: Path, reasons: List[str]) -> None:
    """Quiz lesson hết lượt thử mà vẫn bị từ chối: ghi tệp đánh dấu cạnh xlsx, cùng dạng với quiz buổi; `reasons` rỗng thì xóa."""
    marker = needs_review_path(to_long_path(Path(xlsx_path)))
    if not reasons:
        marker.unlink(missing_ok=True)
        return
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.write_text(json.dumps({"needs_review": True, "questions": [], "reasons": reasons}, ensure_ascii=False, indent=2),
                      encoding="utf-8")


class QuizWriteError(RuntimeError):
    """Không ghi được trọn bộ tệp quiz; các tệp đang có được giữ nguyên."""


def write_together(outputs: List[tuple]) -> None:
    """
    Ghi nhóm tệp cùng một bộ quiz: hoặc thay được tất cả, hoặc giữ nguyên tất cả.

    `outputs` là [(đường dẫn đích, hàm ghi ra một đường dẫn)], cùng một thư mục; tệp dễ bị khóa (xlsx đang mở
    trong Excel) nên đứng đầu. Mọi tệp được dựng ở thư mục tạm trước, rồi mới thay từng tệp đích.
    """
    targets = [to_long_path(path) for path, _ in outputs]
    parent = targets[0].parent
    parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".tmp", dir=parent) as tmp:
        built = []
        for target, (_, write) in zip(targets, outputs):
            built.append(Path(tmp) / target.name)
            write(built[-1])
        previous = []
        for target in targets:
            try:
                previous.append(target.read_bytes() if target.is_file() else None)
            except OSError as exc:
                raise QuizWriteError(
                    f"không đọc được {target.name} đang có (tệp bị khóa hay thiếu quyền?); cả bộ được giữ nguyên, "
                    f"xử lý tệp rồi chạy lại ({exc})") from exc
        for done, (source, target) in enumerate(zip(built, targets)):
            try:
                os.replace(source, target)
            except OSError as exc:
                for old_target, old_bytes in zip(targets[:done], previous[:done]):
                    if old_bytes is None:
                        old_target.unlink()
                    else:
                        old_target.write_bytes(old_bytes)
                raise QuizWriteError(
                    f"không ghi được {target.name} (tệp đang mở trong Excel hay trình soạn thảo?); "
                    f"cả bộ được giữ nguyên, đóng tệp rồi chạy lại ({exc})") from exc


def write_session_quiz_set(questions: List[Dict[str, Any]], xlsx_path: Path, md_path: Path, title: str) -> None:
    """xlsx và md của một bộ quiz buổi từ cùng một danh sách câu; tệp đánh dấu cần duyệt đổi theo sau khi ghi được."""
    write_together([
        (xlsx_path, lambda path: export_quiz_to_excel(questions, str(path), mark_review=False)),
        (md_path, lambda path: write_session_quiz_markdown(questions, str(path), title)),
    ])
    _write_needs_review_marker(questions, str(to_long_path(xlsx_path)))


# Sheet hướng dẫn chép đúng sheet `Huong dan` của session_quiz_import_template.xlsx.
_SESSION_GUIDE_ROWS = (
    ("Cột", "Bắt buộc", "Giá trị hợp lệ"),
    ("question_content", "Có", "Nội dung câu hỏi (text hoặc HTML)"),
    ("type", "Không", "SINGLE_CHOICE (mặc định) | MULTIPLE_CHOICE"),
    ("points", "Không", "Số điểm, mặc định 1"),
    ("category", "Không", "BAI_CU | BAI_MOI | NONE (mặc định)"),
    ("difficulty", "Không", "Nhập code, nhãn tiếng Việt (có/không dấu) hoặc số 1-11. Mặc định EASY. "
     + " | ".join(f"{i} = {c} = {l}" for i, (c, l) in enumerate(zip(DIFFICULTY_CODES, DIFFICULTY_LABELS_VI), 1))),
    ("answer_1..answer_4", "1,2 bắt buộc", "Nội dung đáp án; answer_3, answer_4 để trống nếu không dùng"),
    ("isCorrect", "Có", "Số thứ tự đáp án đúng: 2 | nhiều đáp án: 1,2,3"),
    ("explanation_1..explanation_4", "Nên điền đủ",
     "Giải thích cho TỪNG đáp án (đúng lẫn sai) — sinh viên xem lại bài sẽ thấy giải thích của mọi đáp án"),
)
_LEGACY_CATEGORY = {"BÀI CŨ": OLD_LESSON, "BÀI MỚI": NEW_LESSON}


def _session_import_row(q: Dict[str, Any]) -> List[Any]:
    category = str(q.get("category") or NEW_LESSON).strip()
    category = _LEGACY_CATEGORY.get(category.upper(), _LEGACY_CATEGORY.get(category, category))
    correct = str(q.get("isCorrect", 1)).replace(" ", "")
    multiple = "," in correct
    return [
        q.get("question_content", ""), "MULTIPLE_CHOICE" if multiple else "SINGLE_CHOICE",
        q.get("points") or (2 if multiple else 1), category,
        normalize_difficulty(q.get("difficulty")) or str(q.get("difficulty") or ""),
        *[q.get(f"answer_{i}", "") for i in range(1, 5)],
        correct,
        *[q.get(f"explanation_answer_{i}", "") for i in range(1, 5)],
    ]


def export_quiz_to_excel(questions: List[Dict[str, Any]], file_path: str, mark_review: bool = True):
    """
    Xuất bộ quiz session theo chuẩn import LMS (session_quiz_import_template.xlsx): sheet `Template Import Quiz`, 14 cột
    `question_content, type, points, category, difficulty, answer_1..4, isCorrect, explanation_1..4`, cùng sheet `Huong dan`.
    `category` là BAI_CU/BAI_MOI, `difficulty` là mã độ khó của mẫu (ma trận ở core/harness/quiz_rules.py).
    Vị trí đáp án đúng đã được cân bằng ở quiz_engine (balance_session_answers); ở đây chỉ ghi tệp.
    Câu nào mang cờ `needs_review` thì ghi thêm tệp `<tên xlsx>.needs_review.json` cạnh xlsx.
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    if ws is None:
        raise ValueError("Workbook has no active worksheet.")
    ws.title = SESSION_IMPORT_SHEET

    header_font = Font(bold=True, color="FFFFFFFF")
    header_fill = PatternFill(start_color="FF4F46E5", end_color="FF4F46E5", fill_type="solid")
    wrap = Alignment(vertical="top", wrap_text=True)
    for col_idx, header in enumerate(SESSION_IMPORT_HEADERS, 1):
        cell = ws.cell(row=1, column=col_idx, value=header)
        cell.font = header_font
        cell.fill = header_fill
    for row_idx, q in enumerate(questions, 2):
        for col_idx, value in enumerate(_session_import_row(q), 1):
            ws.cell(row=row_idx, column=col_idx, value=to_lms_html(value)).alignment = wrap
    for letter, width in (("A", 60), ("B", 16), ("C", 8), ("D", 10), ("E", 22), ("J", 10)):
        ws.column_dimensions[letter].width = width
    for letter in ("F", "G", "H", "I", "K", "L", "M", "N"):
        ws.column_dimensions[letter].width = 40

    guide = wb.create_sheet(SESSION_GUIDE_SHEET)
    for row in _SESSION_GUIDE_ROWS:
        guide.append(list(row))
    for cell in guide[1]:
        cell.font = Font(bold=True)
    for letter, width in (("A", 28), ("B", 14), ("C", 100)):
        guide.column_dimensions[letter].width = width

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
    if mark_review:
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
            ws.cell(row=row_idx, column=col_idx, value=to_lms_html(value))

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
    lines = [f"# Quiz lesson: {lesson_title}".rstrip(), ""]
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
    Ghi tệp md của bộ quiz session (cùng danh sách với xlsx của export_quiz_to_excel) theo định dạng cổng quiz_session đọc:
    nhóm `## Nhóm: <category>`, `### Câu N`, phương án `A. ..`, `**Đáp án đúng:**` và lời giải từng phương án `- A: ..`.
    Gọi SAU export_quiz_to_excel để md và xlsx lấy cùng một thứ tự câu và đáp án.
    """
    lines = [f"# {title}".rstrip(), "", f"Bộ ngân hàng {len(questions)} câu trắc nghiệm, mỗi câu 4 phương án.", ""]
    group = None
    labels = {OLD_LESSON: "Bài cũ", NEW_LESSON: "Bài mới"}
    for n, q in enumerate(questions, 1):
        raw_category = str(q.get("category") or "").strip()
        category = labels.get(_LEGACY_CATEGORY.get(raw_category, raw_category), raw_category)
        bloom = str(q.get("bloom") or "").strip()
        key = (category, bloom, q.get("difficulty") if bloom else None)
        if category and key != group:
            group = key
            title_extra = f" - {bloom} ({q.get('difficulty')})" if bloom else ""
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
