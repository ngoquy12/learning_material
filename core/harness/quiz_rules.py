"""Quy tắc quiz dùng chung: cổng harness, validator, quiz_engine và agent sinh quiz cùng import từ đây.

Nguồn DUY NHẤT cho: cụm viện dẫn nguồn, phương án chung chung bị cấm, tham chiếu chữ cái phương án,
ngưỡng phân bố vị trí đáp án đúng và ma trận độ khó/nhóm của bộ quiz session. Danh sách từ cấm, emoji
và thẻ ngoặc vuông nằm ở `core/harness/text_rules.py`, không lặp lại ở đây.
"""
from __future__ import annotations

import re
from collections import Counter
from pathlib import Path
from typing import Iterable, Sequence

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

# Ma trận quizz_session: (số câu, độ khó, nhóm, dạng Bloom). Thứ tự = thứ tự STT trong bộ 45 câu.
ENTRANCE_PLAN: tuple[tuple[int, int, str, str], ...] = (
    (12, 4, "BÀI CŨ", "Advanced Application"),
    (9, 6, "BÀI CŨ", "Debug & Error Analysis"),
    (9, 8, "BÀI CŨ", "Optimization & Security"),
    (6, 5, "BÀI MỚI", "Mechanical Understanding"),
    (6, 7, "BÀI MỚI", "Basic Application"),
    (3, 9, "BÀI MỚI", "Basic Analysis"),
)
EXIT_PLAN: tuple[tuple[int, int, str, str], ...] = (
    (18, 6, "BÀI MỚI", "Enterprise Application"),
    (15, 10, "BÀI MỚI", "Debug & Code Fixes"),
    (12, 11, "BÀI MỚI", "Creation & Optimization"),
)
NEEDS_REVIEW_SUFFIX = ".needs_review.json"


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


def plan_sequence(plan: Sequence[tuple[int, int, str, str]]) -> list[tuple[int, str]]:
    """Trải ma trận thành danh sách (độ khó, nhóm) theo từng STT."""
    return [(diff, cat) for count, diff, cat, _ in plan for _ in range(count)]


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
