"""
core/reading_budget.py - Nguồn sự thật duy nhất cho thời lượng bài đọc của sinh viên.

15 phút là GIỚI HẠN CỨNG, quy đổi thành 1.500-2.000 từ (kể cả mã nguồn và khối mô
phỏng tương tác). Mọi prompt, validator, phân tích học tập và tài liệu phải lấy số từ
đây thay vì tự ghi số riêng, để các nơi không lệch nhau.
"""

import re

READING_TARGET_MINUTES: int = 15
READING_WORD_BUDGET: tuple = (1500, 2000)

READING_WORD_MIN: int = READING_WORD_BUDGET[0]
READING_WORD_MAX: int = READING_WORD_BUDGET[1]

# Số ký tự bài đọc đưa vào prompt của quiz, câu hỏi bài đọc, kịch bản video. Bài 1.500-2.000
# từ tiếng Việt dài khoảng 10.000-14.000 ký tự; ngưỡng 5.000-7.000 cũ cắt mất hơn nửa bài,
# nên các phần ở nửa sau không bao giờ được hỏi hay nhắc tới.
READING_CONTEXT_CHARS: int = 20000

# Ngân sách số từ THEO TỪNG MỤC. Chỉ nói tổng 1.500-2.000 từ thì LLM vẫn viết 2.674-3.764 từ
# (bài định hướng đo thật: mục 1 = 337, mục 2 = 875, mục 3 = 518, mục 4 = 428, mục 5 = 492 từ);
# giới hạn từng mục cụ thể buộc nó cắt đúng chỗ. Tỷ lệ cho 5 mục của bài đọc, tổng = 1.0.
SECTION_WORD_SHARES: tuple = (0.12, 0.36, 0.26, 0.14, 0.12)

# Một mục vượt giới hạn quá ngần này (120%) mới bị cảnh báo; tổng số từ mới là điều kiện nghiệm thu.
SECTION_BUDGET_TOLERANCE: float = 1.2

# Phần tự kiểm tra (mục 5): mỗi câu hỏi + 4 phương án + giải thích không quá khoảng ngần này từ.
SELF_TEST_QUESTION_WORD_LIMIT: int = 60


def section_word_budgets(word_max: int = READING_WORD_MAX) -> dict:
    """Giới hạn từ tối đa của từng mục {1: n1, ..., 5: n5}; làm tròn xuống chục, tổng không vượt word_max."""
    return {
        i: max(int(word_max * share) // 10 * 10, 10)
        for i, share in enumerate(SECTION_WORD_SHARES, start=1)
    }


def section_budget_instruction(word_max: int = READING_WORD_MAX) -> str:
    """Chỉ dẫn cứng đưa vào prompt bài đọc: giới hạn từng mục và cách viết ngắn."""
    budgets = section_word_budgets(word_max)
    limits = "; ".join(f"Mục {k} tối đa {n} từ" for k, n in budgets.items())
    return (
        f"PER-SECTION WORD LIMITS (hard, the page is rejected when exceeded): {limits}. "
        "Write short, never repeat an idea, one idea per sentence. "
        f"Self-test (section 5): each question + 4 options + explanation together must stay within about "
        f"{SELF_TEST_QUESTION_WORD_LIMIT} từ."
    )


def measure_section_words(html: str) -> dict:
    """Số từ hiển thị của từng `<section id="section-N">` trong HTML đã biên dịch; {} nếu không tách được."""
    from bs4 import BeautifulSoup

    try:
        soup = BeautifulSoup(html or "", "html.parser")
    except Exception:
        return {}
    counts = {}
    for sec in soup.find_all("section", id=True):
        m = re.fullmatch(r"section-(\d+)", sec.get("id", ""))
        if not m:
            continue
        for tag in sec(["script", "style"]):
            tag.extract()
        counts[int(m.group(1))] = len(sec.get_text(separator=" ").split())
    return counts


def section_budget_warnings(html: str, word_max: int = READING_WORD_MAX) -> list:
    """Cảnh báo (không phải lỗi) cho từng mục vượt giới hạn của nó quá SECTION_BUDGET_TOLERANCE lần."""
    budgets = section_word_budgets(word_max)
    out = []
    for k, n in sorted(measure_section_words(html).items()):
        if k in budgets and n > budgets[k] * SECTION_BUDGET_TOLERANCE:
            out.append(f"Mục {k}: {n} từ, vượt giới hạn {budgets[k]} từ của mục này")
    return out
