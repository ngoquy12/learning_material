"""
core/reading_budget.py - Nguồn sự thật duy nhất cho độ dài và thời lượng bài đọc của sinh viên (KS26).

Mục tiêu 1.000-1.300 từ không tính mã, trần 1.400 (lesson đầu môn: 1.700); tối đa 15 phút (lesson đầu
môn: 16). Script của skill, validator và cổng harness đều đo bằng measure_markdown / measure_html và
xét giới hạn bằng budget_findings ở đây, để các nơi không lệch nhau.

    phút = từ / 150 + dòng mã / 20 + 0,5 x số khung chạy + 2 nếu có mô phỏng
"""

import re
from dataclasses import dataclass

READING_TARGET_MINUTES: int = 15
READING_MINUTES_FIRST: int = 16
READING_WORD_BUDGET: tuple = (1000, 1300)
READING_WORD_CAP: int = 1400
READING_WORD_CAP_FIRST: int = 1700
READING_WORD_FLOOR: int = 600

READING_WORD_MIN: int = READING_WORD_BUDGET[0]
READING_WORD_MAX: int = READING_WORD_BUDGET[1]

MAX_SANDBOXES: int = 3
SELF_TEST_COUNT: int = 2
MAX_SIMULATORS: int = 1
LEARN_WITH_AI_MAX_WORDS: int = 80

WORDS_PER_MINUTE: int = 150
CODE_LINES_PER_MINUTE: int = 20
MINUTES_PER_SANDBOX: float = 0.5
SIMULATOR_MINUTES: float = 2.0

# Số ký tự bài đọc đưa vào prompt của quiz, câu hỏi bài đọc, kịch bản video. Bài đọc kèm mã
# có thể dài hơn 10.000 ký tự; ngưỡng 5.000-7.000 cũ cắt mất hơn nửa bài,
# nên các phần ở nửa sau không bao giờ được hỏi hay nhắc tới.
READING_CONTEXT_CHARS: int = 20000

# Ngân sách số từ THEO TỪNG MỤC. Bản trước (trần 2.000 từ): chỉ nói tổng thì LLM vẫn viết 2.674-3.764 từ
# (bài định hướng đo thật: mục 1 = 337, mục 2 = 875, mục 3 = 518, mục 4 = 428, mục 5 = 492 từ);
# giới hạn từng mục cụ thể buộc nó cắt đúng chỗ. Tỷ lệ cho 5 mục của bài đọc, tổng = 1.0;
# Mục 5 có thêm khối "Học cùng AI".
SECTION_WORD_SHARES: tuple = (0.11, 0.34, 0.24, 0.14, 0.17)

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
    """Số từ (cùng quy ước với measure_html) của từng `<section id="section-N">`; {} nếu không tách được."""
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
        for tag in sec.select(f"{_HTML_SIMULATOR}, {_HTML_NOT_PROSE}"):
            tag.extract()
        counts[int(m.group(1))] = count_words(sec.get_text(separator="\n"))
    return counts


def section_budget_warnings(html: str, word_max: int = READING_WORD_MAX) -> list:
    """Cảnh báo (không phải lỗi) cho từng mục vượt giới hạn của nó quá SECTION_BUDGET_TOLERANCE lần."""
    budgets = section_word_budgets(word_max)
    out = []
    for k, n in sorted(measure_section_words(html).items()):
        if k in budgets and n > budgets[k] * SECTION_BUDGET_TOLERANCE:
            out.append(f"Mục {k}: {n} từ, vượt giới hạn {budgets[k]} từ của mục này")
    return out


# ─────────────────────────────────────────────────────────────────────────────
# Đo độ dài, thời lượng và xét giới hạn
# ─────────────────────────────────────────────────────────────────────────────

_WORD = re.compile(r"[0-9A-Za-zÀ-ỹĐđ_]+")
_URL = re.compile(r"https?://\S+")
# Khối kết quả không phải mã sinh viên phải đọc theo từng dòng.
_OUTPUT_LANGS = ("text", "txt", "output", "plaintext")
_HTML_SCOPE = "section#course-orientation, " + ", ".join(f"section#section-{i}" for i in range(1, 6))
# Dấu hiệu mô phỏng: khối bọc (lớp sim, data-simulator) và phần tử id viz- (mô phỏng dựng tay không có khối bọc).
_HTML_SIMULATOR_BOX = ".sim, [data-simulator]"
_HTML_SIMULATOR = _HTML_SIMULATOR_BOX + ", [id^=viz-]"
_HTML_NOT_PROSE = (
    "script, style, svg, pre, [data-output-block], [id^=container-sb-], [id^=feedback-], "
    "[id$=-explanation], dialog .ks-modal-head, dialog .ks-modal-foot, button:not(.ks-card)"
)


@dataclass(frozen=True)
class ReadingMeasure:
    words: int
    code_lines: int
    sandboxes: int
    has_simulator: bool
    minutes: float


def _non_blank_lines(blocks) -> int:
    return sum(1 for body in blocks for line in body.split("\n") if line.strip())


def count_words(text: str) -> int:
    """Số từ theo quy ước chung: bỏ URL."""
    return len(_WORD.findall(_URL.sub(" ", text)))


def count_simulators(html: str) -> int:
    """Số mô phỏng trong khối định hướng và 5 mục. Dấu hiệu lồng nhau tính một; phần tử id viz- không có khối
    bọc trong cùng một mục tính chung là một mô phỏng."""
    from bs4 import BeautifulSoup

    total = 0
    for part in BeautifulSoup(html or "", "html.parser").select(_HTML_SCOPE):
        boxes = part.select(_HTML_SIMULATOR_BOX)
        ids = {id(box) for box in boxes}
        outer = sum(1 for box in boxes if not any(id(parent) in ids for parent in box.parents))
        total += outer or int(part.select_one(_HTML_SIMULATOR) is not None)
    return total


def _measure(prose: str, code_lines: int, sandboxes: int, has_simulator: bool) -> ReadingMeasure:
    words = count_words(prose)
    minutes = (words / WORDS_PER_MINUTE + code_lines / CODE_LINES_PER_MINUTE
               + MINUTES_PER_SANDBOX * sandboxes + (SIMULATOR_MINUTES if has_simulator else 0))
    return ReadingMeasure(words, code_lines, sandboxes, has_simulator, minutes)


def measure_markdown(md: str) -> ReadingMeasure:
    """Đo từ reading.md; quy ước đếm ghi ở scripts/dem_thoi_luong.py của skill reading_generator."""
    sandboxes = len(re.findall(r"<!--\s*sandbox", md))
    has_simulator = bool(re.search(r"^###\s*2\.4\.?\s", md, re.M))
    blocks = re.findall(r"^```([^\n]*)\n(.*?)^```", md, re.M | re.S)
    code_lines = _non_blank_lines(body for lang, body in blocks if lang.strip() not in _OUTPUT_LANGS)
    code_lines += _non_blank_lines(re.findall(r"^\$\$\s*\n?(.*?)\$\$\s*$", md, re.M | re.S))
    prose = re.sub(r"^```[^\n]*\n.*?^```", " ", md, flags=re.M | re.S)
    prose = re.sub(r"^\$\$.*?\$\$\s*$", " ", prose, flags=re.M | re.S)
    prose = re.sub(r"<!--.*?-->", " ", prose, flags=re.S)
    prose = re.sub(r"\]\([^)]*\)", "]", prose)
    return _measure(prose, code_lines, sandboxes, has_simulator)


def measure_html(html: str) -> ReadingMeasure:
    """Đo từ reading.html: tiêu đề h1, khối định hướng và 5 mục; bỏ mã, kết quả chạy, mô phỏng, nút điều khiển."""
    from bs4 import BeautifulSoup, Comment

    soup = BeautifulSoup(html or "", "html.parser")
    for comment in soup.find_all(string=lambda text: isinstance(text, Comment)):
        comment.extract()
    parts = soup.select(_HTML_SCOPE)
    title = soup.find("h1")
    if title is not None and not any(part in title.parents for part in parts):
        parts.insert(0, title)

    has_simulator = False
    for part in parts:
        for tag in part.select(_HTML_SIMULATOR):
            has_simulator = True
            tag.extract()

    sandboxes = sum(len(part.select("code[id^=code-sb-]")) for part in parts)
    code_lines = _non_blank_lines(
        code.get_text()
        for part in parts
        for code in part.select("pre code")
        # data-code: mã thật của ngôn ngữ chưa có bộ tô màu, mang nhãn plaintext (code_sandbox_renderer).
        if code.get("data-code") == "1"
        or not any(f"language-{lang}" in code.get("class", []) for lang in _OUTPUT_LANGS)
    )
    for part in parts:
        for tag in part.select(_HTML_NOT_PROSE):
            tag.extract()

    prose = "\n".join(part.get_text(separator="\n") for part in parts)
    formula = r"\$\$(.*?)\$\$"
    code_lines += _non_blank_lines(re.findall(formula, prose, re.S))
    return _measure(re.sub(formula, " ", prose, flags=re.S), code_lines, sandboxes, has_simulator)


def budget_findings(m: ReadingMeasure, first_lesson: bool) -> tuple[list[str], list[str]]:
    """(lỗi, cảnh báo) về độ dài, thời lượng và số khung chạy của một bài đọc."""
    cap = READING_WORD_CAP_FIRST if first_lesson else READING_WORD_CAP
    max_minutes = READING_MINUTES_FIRST if first_lesson else READING_TARGET_MINUTES
    errors, warnings = [], []
    if m.words < READING_WORD_FLOOR:
        errors.append(f"Bài đọc quá ngắn: {m.words} từ, tối thiểu {READING_WORD_FLOOR} từ")
    elif m.words > cap:
        errors.append(f"Bài đọc quá dài: văn bản {m.words} > {cap} từ")
    elif m.words < READING_WORD_MIN:
        warnings.append(f"Bài đọc {m.words} từ, dưới mục tiêu {READING_WORD_MIN} từ")
    elif m.words > READING_WORD_MAX and not first_lesson:
        warnings.append(f"Bài đọc {m.words} từ, trên mục tiêu {READING_WORD_MAX} từ")
    # Sai số dấu phẩy động của phép cộng không được tính là vượt giờ.
    if m.minutes > max_minutes + 1e-9:
        errors.append(f"Thời lượng đọc {m.minutes:.1f} phút > {max_minutes} phút")
    if m.sandboxes > MAX_SANDBOXES:
        errors.append(f"{m.sandboxes} khung chạy > {MAX_SANDBOXES}")
    return errors, warnings
