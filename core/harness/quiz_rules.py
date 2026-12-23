"""Quy tắc quiz dùng chung: cổng harness, validator, quiz_engine và agent sinh quiz cùng import từ đây.

Nguồn DUY NHẤT cho: cụm viện dẫn nguồn, phương án chung chung bị cấm, tham chiếu chữ cái phương án,
ngưỡng phân bố vị trí đáp án đúng, chuẩn import quiz session (sheet, cột, mã nhóm, mã độ khó), ma trận độ khó/nhóm
và các ngưỡng chống khoanh bừa (độ dài đề, độ dài phương án, đáp án đúng không thường là phương án dài nhất). Danh sách từ cấm, emoji
và thẻ ngoặc vuông nằm ở `core/harness/text_rules.py`, không lặp lại ở đây.
"""
from __future__ import annotations

import re
from collections import Counter
from pathlib import Path
from typing import Iterable, Sequence

from core.lms_html import lms_html_to_plain

# Cụm viện dẫn: câu hỏi, phương án, lời giải và phản hồi phải đứng độc lập như kiến thức chuyên môn,
# không trỏ tới slide, video, bài giảng, bài đọc hay số mục. Khớp trên văn bản đã hạ chữ thường.
# Mỗi phần tử: (regex, tên hiển thị trong thông báo lỗi).
REFERRAL_PATTERNS: tuple[tuple[str, str], ...] = (
    (r"\b(?:ở|trong|trên) slide\b", "trong slide"),
    (r"\bslide bài giảng\b", "slide bài giảng"),
    (r"\bslide đề cập\b", "slide đề cập"),
    (r"\bin the slide\b|\bon slide\b|\blecture slide\b|\bslide mentions\b", "in the slide"),
    (r"\b(?:trong|theo) bài giảng\b", "trong/theo bài giảng"),
    (r"\bin the lecture\b|\baccording to the lecture\b", "in the lecture"),
    (r"\b(?:trong|theo) video\b", "trong/theo video"),
    (r"\bin the video\b|\baccording to the video\b", "in the video"),
    (r"\b(?:từ|theo) lời giảng viên\b", "theo lời giảng viên"),
    (r"\bfrom the instructor\b|\binstructor said\b", "instructor said"),
    (r"\bbài đọc\b", "bài đọc"),
    (r"\bmục\s+\d", "Mục N"),
    (r"\btheo phần\s+\d", "theo phần N"),
    (r"\baccording to section\b", "According to Section"),
    (r"\bdựa vào đoạn văn trên\b", "dựa vào đoạn văn trên"),
    (r"\bin the scenario\b|\bin enterprise scenario\b", "in the scenario"),
    (r"\btrong kịch bản\b", "trong kịch bản"),
    (r"\bfrom an unknown source\b|\btừ một nguồn nào đó\b", "từ một nguồn nào đó"),
)

# Phương án chung chung bị cấm (quiz_generator mục 1.3, quizz_session mục 3.5).
FORBIDDEN_OPTION_PATTERNS: tuple[str, ...] = (
    r"tất\s+cả\s+(?:đều|các)\s+(?:đúng|sai|đáp\s+án|phương\s+án)",
    r"cả\s+[a-d]\s+(?:và|,)\s*[a-d]\s+đều\s+(?:đúng|sai)",
    r"cả\s+(?:\d|ba|bốn)\s+(?:đáp\s+án|phương\s+án)\s+(?:trên\s+)?đều\s+(?:đúng|sai)",
    r"không\s+(?:có\s+)?(?:đáp\s+án|phương\s+án)\s+nào(?:\s+(?:đúng|sai))?",
    r"all\s+of\s+the\s+above",
    r"none\s+of\s+the\s+above",
)

# Lời giải và phản hồi không được nêu chữ cái phương án: vị trí phương án bị xáo trộn sau khi sinh.
_OPTION_LETTER_REF = re.compile(r"(?i:đáp\s+án|phương\s+án|lựa\s+chọn|option)\s+[\"“'(]?[A-D]\b")

# Phân bố vị trí đáp án đúng: không vị trí nào được chiếm quá tỷ lệ này (45 câu session: tối đa 18 câu/vị trí).
MAX_POSITION_SHARE = 0.40
_LESSON_FIXED_TEMPLATE = list("ABCDA")

# Chuẩn import quiz session của LMS (session_quiz_import_template.xlsx): sheet, 14 cột đúng thứ tự, mã nhóm và mã độ khó.
SESSION_IMPORT_SHEET = "Template Import Quiz"
SESSION_GUIDE_SHEET = "Huong dan"
SESSION_IMPORT_HEADERS: tuple[str, ...] = (
    "question_content", "type", "points", "category", "difficulty",
    "answer_1", "answer_2", "answer_3", "answer_4", "isCorrect",
    "explanation_1", "explanation_2", "explanation_3", "explanation_4",
)
OLD_LESSON, NEW_LESSON = "BAI_CU", "BAI_MOI"
SESSION_CATEGORIES = (OLD_LESSON, NEW_LESSON, "NONE")
# Mã độ khó của mẫu import, theo đúng số thứ tự 1-11 mẫu quy định (sheet `Huong dan`).
DIFFICULTY_CODES: tuple[str, ...] = (
    "EASY", "MEDIUM", "HARD", "ADVANCED_APPLICATION", "ADVANCED_ANALYSIS", "CREATIVE",
    "COMPREHENSION", "BASIC_APPLICATION", "BASIC_ANALYSIS", "APPLICATION", "ANALYSIS",
)
DIFFICULTY_LABELS_VI: tuple[str, ...] = (
    "Dễ", "Trung bình", "Khó", "Vận dụng chuyên sâu", "Phân tích chuyên sâu", "Sáng tạo",
    "Thông hiểu", "Vận dụng sơ bộ", "Phân tích sơ bộ", "Vận dụng", "Phân tích",
)

# Ma trận quizz_session: (số câu, mã độ khó của mẫu import, nhóm, dạng Bloom). Thứ tự = thứ tự STT trong bộ 45 câu.
ENTRANCE_PLAN: tuple[tuple[int, str, str, str], ...] = (
    (12, "ADVANCED_APPLICATION", OLD_LESSON, "Advanced Application"),
    (9, "ANALYSIS", OLD_LESSON, "Debug & Error Analysis"),
    (9, "ADVANCED_ANALYSIS", OLD_LESSON, "Optimization & Security"),
    (6, "COMPREHENSION", NEW_LESSON, "Mechanical Understanding"),
    (6, "BASIC_APPLICATION", NEW_LESSON, "Basic Application"),
    (3, "BASIC_ANALYSIS", NEW_LESSON, "Basic Analysis"),
)
EXIT_PLAN: tuple[tuple[int, str, str, str], ...] = (
    (18, "APPLICATION", NEW_LESSON, "Enterprise Application"),
    (15, "ANALYSIS", NEW_LESSON, "Debug & Code Fixes"),
    (12, "CREATIVE", NEW_LESSON, "Creation & Optimization"),
)
# Số câu của một bộ quiz buổi (đầu giờ và cuối giờ cùng cỡ).
SESSION_QUIZ_SIZE = sum(row[0] for row in EXIT_PLAN)
NEEDS_REVIEW_SUFFIX = ".needs_review.json"

# Quiz lesson: đúng 5 câu theo thứ tự STT. Môn có mã dùng bộ nhãn thứ nhất, môn không viết mã (thiết kế, phân tích, quy trình)
# dùng bộ thứ hai; một bộ quiz chỉ dùng một bộ nhãn, đúng thứ tự.
LESSON_TAGS_CODE: tuple[str, ...] = ("SYNTAX", "EXECUTION_FLOW", "CODE_TRACE", "COMPARISON", "TRAP_PREDICTION")
LESSON_TAGS_NON_CODE: tuple[str, ...] = (
    "CONCEPT", "PROCESS_FLOW", "SPEC_OR_DIAGRAM_TRACE", "COMPARISON", "ANTI_PATTERN_DETECTION")
LESSON_TAG_SETS: tuple[tuple[str, ...], ...] = (LESSON_TAGS_CODE, LESSON_TAGS_NON_CODE)

# Chống khoanh bừa (bộ quiz session): đề ngắn, 4 phương án cùng cỡ, đáp án đúng không thường là phương án dài nhất.
QUESTION_MAX_CHARS = 220   # phần đề, không tính khối mã ``` và bảng
OPTION_MAX_CHARS = 110
OPTION_LENGTH_RATIO = 1.5  # phương án dài nhất / ngắn nhất
OPTION_LENGTH_SLACK = 15   # được lệch chừng này ký tự dù vượt tỉ lệ (phương án rất ngắn như `4.5:1`)
MAX_CORRECT_LONGEST_SHARE = 0.25
MAX_CORRECT_SHORTEST_SHARE = 0.35


def _unique(items: Iterable[str]) -> list[str]:
    out: list[str] = []
    for item in items:
        if item not in out:
            out.append(item)
    return out


def find_referral_phrases(text: str) -> list[str]:
    """Tên các cụm viện dẫn nguồn có trong `text` (rỗng nếu văn bản độc lập)."""
    low = (text or "").lower()
    return _unique(name for pattern, name in REFERRAL_PATTERNS if re.search(pattern, low))


def find_forbidden_options(options: Sequence[str]) -> list[str]:
    """Các phương án chung chung bị cấm (trả lại đúng chuỗi phương án đã gặp)."""
    return _unique(
        str(opt) for opt in options
        if any(re.search(p, str(opt).lower()) for p in FORBIDDEN_OPTION_PATTERNS)
    )


def find_option_letter_refs(text: str) -> list[str]:
    return _unique(m.group(0) for m in _OPTION_LETTER_REF.finditer(text or ""))


def answer_position_issue(letters: Sequence[str]) -> str:
    """Thông báo nếu vị trí đáp án đúng lệch (một vị trí vượt MAX_POSITION_SHARE) hoặc trùng mẫu A,B,C,D,A; rỗng nếu ổn."""
    letters = [str(x).strip().upper() for x in letters if str(x).strip()]
    n = len(letters)
    if not n:
        return ""
    top, count = Counter(letters).most_common(1)[0]
    if count / n > MAX_POSITION_SHARE:
        return (f"Đáp án đúng dồn vào vị trí {top}: {count}/{n} câu "
                f"({count / n:.0%}, ngưỡng {MAX_POSITION_SHARE:.0%}); cần phân bố đều A-D")
    if letters == _LESSON_FIXED_TEMPLATE:
        return "Đáp án đúng theo mẫu cố định A,B,C,D,A; cần xáo vị trí để không đoán được"
    return ""


def plan_sequence(plan: Sequence[tuple[int, str, str, str]]) -> list[tuple[str, str]]:
    """Trải ma trận thành danh sách (mã độ khó, nhóm) theo từng STT."""
    return [(diff, cat) for count, diff, cat, _ in plan for _ in range(count)]


def _fold(text: str) -> str:
    import unicodedata

    text = unicodedata.normalize("NFD", str(text or "")).replace("đ", "d").replace("Đ", "D")
    return re.sub(r"[\s_]+", " ", "".join(c for c in text if unicodedata.category(c) != "Mn")).strip().lower()


def normalize_difficulty(value) -> str:
    """Giá trị cột difficulty theo mẫu import (mã, số 1-11, nhãn tiếng Việt có/không dấu) -> mã; rỗng = EASY; sai -> ''."""
    raw = "" if value is None else str(value).strip()
    if not raw:
        return "EASY"
    if raw.isdigit():
        n = int(raw)
        return DIFFICULTY_CODES[n - 1] if 1 <= n <= len(DIFFICULTY_CODES) else ""
    folded = _fold(raw)
    for code, label in zip(DIFFICULTY_CODES, DIFFICULTY_LABELS_VI):
        if folded in (_fold(code), _fold(label)):
            return code
    return ""


def plain_question(text: str) -> str:
    """Phần chữ của đề (bỏ khối mã ``` và dòng bảng `|`), gộp khoảng trắng: dùng để đo độ dài đề."""
    text = re.sub(r"```.*?```", " ", lms_html_to_plain(text), flags=re.S)
    text = "\n".join(line for line in text.splitlines() if not line.strip().startswith("|"))
    return re.sub(r"\s+", " ", text).strip()


def question_length_issue(question: str) -> str:
    n = len(plain_question(question))
    return f"đề dài {n} ký tự (tối đa {QUESTION_MAX_CHARS}); chỉ một tình huống và một câu hỏi" if n > QUESTION_MAX_CHARS else ""


def option_length_issue(options: Sequence[str]) -> str:
    """Phương án quá dài hoặc lệch độ dài nhau (đáp án dễ đoán theo độ dài); rỗng nếu ổn."""
    lens = [len(lms_html_to_plain(o).strip()) for o in options]
    if not lens:
        return ""
    if max(lens) > OPTION_MAX_CHARS:
        return f"phương án dài {max(lens)} ký tự (tối đa {OPTION_MAX_CHARS})"
    if max(lens) > OPTION_LENGTH_RATIO * min(lens) and max(lens) - min(lens) > OPTION_LENGTH_SLACK:
        return (f"độ dài 4 phương án lệch {min(lens)}-{max(lens)} ký tự (dài nhất tối đa {OPTION_LENGTH_RATIO}x ngắn nhất); "
                "viết các phương án cùng dạng, cùng cỡ")
    return ""


def correct_is_unique_extreme(options: Sequence[str], correct_index: int) -> tuple[bool, bool]:
    """(đáp án đúng là phương án dài nhất duy nhất, là phương án ngắn nhất duy nhất); `correct_index` tính từ 0."""
    lens = [len(lms_html_to_plain(o).strip()) for o in options]
    if not lens or not 0 <= correct_index < len(lens):
        return False, False
    mine = lens[correct_index]
    return mine == max(lens) and lens.count(mine) == 1, mine == min(lens) and lens.count(mine) == 1


def length_bias_issues(items: Sequence[tuple[Sequence[str], int]]) -> list[str]:
    """Cả bộ: đáp án đúng thường là phương án dài nhất (hoặc ngắn nhất) thì sinh viên đoán được theo độ dài.

    Ngưỡng theo tỷ lệ của bộ (25% dài nhất, 35% ngắn nhất). Bộ nhỏ (quiz lesson 5 câu) luôn được phép 1 câu dài nhất và
    2 câu ngắn nhất: 2/5 câu xảy ra ngẫu nhiên ở khoảng một phần ba số bộ nên không phải dấu hiệu đoán được."""
    if not items:
        return []
    flags = [correct_is_unique_extreme(opts, idx) for opts, idx in items]
    n = len(items)
    longest, shortest = sum(f[0] for f in flags), sum(f[1] for f in flags)
    allowed_longest = max(int(n * MAX_CORRECT_LONGEST_SHARE), 1)
    allowed_shortest = max(int(n * MAX_CORRECT_SHORTEST_SHARE), 2)
    issues = []
    if longest > allowed_longest:
        issues.append(f"Đáp án đúng là phương án dài nhất ở {longest}/{n} câu (tối đa {allowed_longest}); "
                      "viết nhiễu dài ngang hoặc dài hơn đáp án đúng")
    if shortest > allowed_shortest:
        issues.append(f"Đáp án đúng là phương án ngắn nhất ở {shortest}/{n} câu (tối đa {allowed_shortest}); "
                      "viết đáp án đúng dài ngang các phương án nhiễu")
    return issues


def needs_review_path(xlsx_path) -> Path:
    """Tệp đánh dấu bộ quiz session cần giảng viên duyệt tay, nằm cạnh tệp xlsx."""
    p = Path(xlsx_path)
    return p.with_name(p.stem + NEEDS_REVIEW_SUFFIX)


def question_text(stem: str) -> str:
    """Phần đề của một câu (bỏ phương án A-D và phần sau), đã chuẩn hóa khoảng trắng và chữ thường."""
    import re as _re

    head = _re.split(r"(?m)^[A-D]\.\s", stem or "", maxsplit=1)[0]
    return _re.sub(r"\s+", " ", head).strip().lower()


def near_duplicate_pairs(stems, threshold: float = 0.85):
    """Các cặp (i, j, tỉ lệ) có phần đề giống nhau từ `threshold` trở lên (chỉ số từ 0). Câu ngắn hơn 40 ký tự bỏ qua."""
    from difflib import SequenceMatcher

    texts = [question_text(s) for s in stems]
    pairs = []
    for i in range(len(texts)):
        for j in range(i + 1, len(texts)):
            a, b = texts[i], texts[j]
            if len(a) < 40 or len(b) < 40:
                continue
            matcher = SequenceMatcher(None, a, b)
            if matcher.real_quick_ratio() < threshold or matcher.quick_ratio() < threshold:
                continue
            ratio = matcher.ratio()
            if ratio >= threshold:
                pairs.append((i, j, ratio))
    return pairs
