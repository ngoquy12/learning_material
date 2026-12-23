"""Quy tắc của tệp câu hỏi bài đọc (`reading_questions.md`): cổng harness và creator cùng import từ đây.

Nguồn DUY NHẤT cho cách tách tệp, cách trích đoạn mã được đặt trong câu hỏi và cách đối chiếu với
`reading.html`. Từ cấm, emoji, thẻ ngoặc vuông và chữ IN HOA lấy từ `core/harness/text_rules.py`;
chuẩn định danh tiếng Anh lấy từ `core/code_style.py`.

Đối chiếu mã trích không dùng regex trên HTML: bài đọc được parse bằng BeautifulSoup, lấy chữ hiển thị
và thuộc tính `data-original` (mã gốc chưa qua tô màu), rồi so sánh sau khi chuẩn hóa (bỏ mọi khoảng
trắng, thống nhất dấu nháy), nên thụt lề, xuống dòng và thẻ tô màu không làm lệch kết quả.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

from core.code_style import find_code_style_issues, find_non_english_identifiers
from core.harness.text_rules import find_all_caps, find_banned_words, find_bracket_tags, find_emoji

QUESTION_COUNT = 3
HINT_MIN_BULLETS, HINT_MAX_BULLETS = 2, 4
TITLE_PREFIX = "# Bộ câu hỏi kiểm tra bài đọc"
HINT_MARKER = "Gợi ý trả lời"
NEEDS_REVIEW_SUFFIX = ".needs_review.json"
# Đoạn trích ngắn hơn ngưỡng (sau chuẩn hóa) là giá trị lẻ như `3`, `x`: không đủ làm mốc neo.
MIN_ANCHOR_CHARS = 4
# Câu 1 trích nguyên văn: mọi đoạn trích đủ dài trong câu này phải có thật trong bài đọc.
MIN_STRICT_CHARS = 6
MAX_REPORTED_ERRORS = 12

_QUESTION_RE = re.compile(r"^###\s+Câu\s+(\d+)\s*:\s*(.*)$")
_QUOTES = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"', "«": '"', "»": '"'})
_INLINE_RE = re.compile(r"(?<!`)(`+)(?!`)(.+?)(?<!`)\1(?!`)", re.S)

# Nhãn mức độ / nhãn kiểu phân loại tuyệt đối không hiện trong câu hỏi (skill, quy tắc "Never print the level names").
_LEVELS = r"(?:thông hiểu|vận dụng|phân tích)"
_LABEL_PATTERNS: tuple[tuple[str, str], ...] = (
    (r"\(\s*mức\b", "(Mức ...)"),
    (r"\bmức\s+" + _LEVELS, "Mức " + "<tên mức>"),
    (r"\(\s*(?:xung hướng|nghịch hướng|forward|reverse)\b", "(Xung hướng/Nghịch hướng ...)"),
    (r"\(\s*" + _LEVELS + r"\s*[):\-–]", "(<tên mức>)"),
    (r"^\s*" + _LEVELS + r"\s*[:\-–)]", "<tên mức>:"),
)

# Câu hỏi chỉ được trỏ tới chính bài đọc; trỏ sang tài liệu khác là sai (học viên có thể không có tài liệu đó).
_OTHER_MATERIAL_PATTERNS: tuple[tuple[str, str], ...] = (
    (r"\bslide\b", "slide"),
    (r"\bvideo\b", "video"),
    (r"\bbai giang\b", "bài giảng"),
    (r"\bgiang vien\b", "giảng viên"),
    (r"\bbai thuc hanh\b", "bài thực hành"),
    (r"\bbai tap\b", "bài tập"),
    (r"\bquizz?\b", "quiz"),
    (r"\bbai (?:truoc|sau)\b|\bbuoi (?:truoc|sau)\b|\blesson (?:truoc|sau)\b", "bài/buổi khác"),
    (r"\b(?:lesson|session|buoi)\s*\d+\b", "bài/buổi khác"),
    (r"\bin the (?:lecture|video|slide)\b|\blecture notes?\b", "in the lecture"),
)


def normalize_name_for_scan(text: str) -> str:
    """Bỏ dấu tiếng Việt và hạ chữ thường, để dò cụm từ không phụ thuộc cách gõ dấu."""
    text = text.replace("đ", "d").replace("Đ", "D")
    decomposed = unicodedata.normalize("NFD", text)
    return "".join(c for c in decomposed if not unicodedata.combining(c)).casefold()


def normalize_for_match(text: str) -> str:
    """Chuẩn hóa để so khớp mã: NFC, thống nhất dấu nháy, bỏ MỌI khoảng trắng (kể cả nbsp)."""
    text = unicodedata.normalize("NFC", text).translate(_QUOTES)
    return re.sub(r"\s+", "", text)


# ---------------------------------------------------------------- tách markdown

def _fence_marker(line: str) -> str:
    s = line.strip()
    m = re.match(r"(`{3,})", s)
    return m.group(1) if m else ""


def _split_fences(text: str) -> tuple[list[str], str]:
    """(các khối ``` theo thứ tự, phần văn xuôi còn lại sau khi bỏ các khối đó)."""
    blocks: list[str] = []
    prose: list[str] = []
    body: list[str] | None = None
    fence = ""
    for line in text.split("\n"):
        marker = _fence_marker(line)
        if body is None:
            if marker:
                body, fence = [], marker
            else:
                prose.append(line)
        elif marker and len(marker) >= len(fence) and line.strip() == marker:
            blocks.append("\n".join(body))
            body = None
        else:
            body.append(line)
    if body is not None:  # khối không đóng: coi như đã đóng ở cuối văn bản
        blocks.append("\n".join(body))
    return blocks, "\n".join(prose)


def extract_quotes(text: str) -> tuple[list[str], list[str]]:
    """(khối mã ```, đoạn mã inline) có trong `text`, theo thứ tự xuất hiện; bỏ đoạn rỗng."""
    blocks, prose = _split_fences(text)
    fenced = [b.strip("\n") for b in blocks if b.strip()]
    inline = [m.group(2).strip() for m in _INLINE_RE.finditer(prose) if m.group(2).strip()]
    return fenced, inline


def strip_code(text: str) -> str:
    """Văn xuôi của `text`: bỏ khối ``` và đoạn mã inline."""
    _, prose = _split_fences(text)
    return _INLINE_RE.sub(" ", prose)


@dataclass
class Question:
    number: int
    text: str                      # tiêu đề + phần thân trước khối gợi ý
    has_hint: bool = False
    bullets: list[str] = field(default_factory=list)       # dòng "- ..." của gợi ý (đã bỏ "> " và "- ")
    other_lines: list[str] = field(default_factory=list)   # dòng gợi ý không phải gạch đầu dòng
    hint_text: str = ""            # nguyên văn phần gợi ý, để dò từ cấm


@dataclass
class ParsedQuestions:
    title: str = ""
    questions: list[Question] = field(default_factory=list)


def parse_reading_questions(md: str) -> ParsedQuestions:
    """Tách tiêu đề tệp và từng câu `### Câu N:`; bỏ qua dòng giống tiêu đề nằm trong khối ```."""
    parsed = ParsedQuestions()
    current: Question | None = None
    q_lines: list[str] = []
    hint_lines: list[str] = []
    in_hint = False
    fence = ""

    def close() -> None:
        nonlocal current, q_lines, hint_lines, in_hint
        if current is None:
            return
        current.text = "\n".join(q_lines).strip()
        current.hint_text = "\n".join(hint_lines)
        hint_fence = ""
        for raw in hint_lines:
            marker = _fence_marker(raw)
            if hint_fence:
                if marker and raw.strip() == hint_fence:
                    hint_fence = ""
                continue
            if marker:
                hint_fence = marker
                continue
            line = raw.strip()
            if not line:
                continue
            if line.startswith("- "):
                current.bullets.append(line[2:].strip())
            else:
                current.other_lines.append(line)
        parsed.questions.append(current)
        current, q_lines, hint_lines, in_hint = None, [], [], False

    for line in md.split("\n"):
        marker = _fence_marker(line)
        if fence:
            if marker and line.strip() == fence:
                fence = ""
        elif marker:
            fence = marker
        in_fence_line = bool(fence) or bool(marker)
        if not in_fence_line:
            m = _QUESTION_RE.match(line)
            if m:
                close()
                current = Question(number=int(m.group(1)), text="")
                q_lines = [m.group(2)]
                continue
            if current is None:
                if not parsed.title and line.startswith("# "):
                    parsed.title = line.strip()
                continue
            if line.strip() == "---":
                continue
            if not in_hint and line.lstrip().startswith(">") and HINT_MARKER.casefold() in line.casefold():
                in_hint = True
                current.has_hint = True
                continue
        if current is None:
            continue
        if in_hint:
            stripped = re.sub(r"^\s*>\s?", "", line)
            hint_lines.append(stripped)
        else:
            q_lines.append(line)
    close()
    return parsed


# ---------------------------------------------------------------- đối chiếu với bài đọc

READING_MD_CLASS = "reading-md"


def reading_as_html(path) -> str:
    """Nội dung bài đọc để đối chiếu: `reading.html` giữ nguyên; `reading.md` (bản đưa lên LMS) bọc trong <pre> đã
    escape, để `reading_corpus` lấy đúng nguyên văn markdown mà không parse nhầm ký tự `<` thành thẻ."""
    import html as _html

    p = Path(path)
    text = p.read_text(encoding="utf-8")
    if p.suffix.lower() == ".md":
        return f'<article class="{READING_MD_CLASS}"><pre>{_html.escape(text)}</pre></article>'
    return text


def reading_corpus(html: str) -> str:
    """Văn bản chuẩn hóa của bài đọc (chữ hiển thị và `data-original`), ngăn cách bằng ký tự NUL."""
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html or "", "html.parser")
    parts: list[str] = []
    for el in soup.find_all(attrs={"data-original": True}):
        parts.append(normalize_for_match(str(el.get("data-original", ""))))
    for tag in soup(["script", "style"]):
        tag.decompose()
    parts.insert(0, normalize_for_match(soup.get_text()))
    return "\x00".join(p for p in parts if p)


def find_other_material_refs(text: str) -> list[str]:
    """Tên các cụm trỏ tới tài liệu khác (slide, video, bài tập...) có trong văn xuôi `text`."""
    low = normalize_name_for_scan(strip_code(text))
    out: list[str] = []
    for pattern, name in _OTHER_MATERIAL_PATTERNS:
        if re.search(pattern, low) and name not in out:
            out.append(name)
    return out


def find_level_labels(text: str) -> list[str]:
    low = strip_code(text).casefold()
    return [name for pattern, name in _LABEL_PATTERNS if re.search(pattern, low, re.M)]


_IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(?:\(\))?$")


def _inline_identifier_issues(spans: list[str]) -> list[str]:
    """Đoạn inline chỉ gồm một định danh trần (vd. `danh_sach`) mà có âm tiết tiếng Việt không dấu."""
    tokens = [s for s in spans if _IDENT_RE.match(s)]
    return find_non_english_identifiers("\n".join(tokens))


def validate_reading_questions_md(md: str, reading_html: str | None) -> tuple[list[str], list[str]]:
    """(lỗi, cảnh báo) của tệp câu hỏi. `reading_html` None thì bỏ qua đối chiếu mã trích."""
    errors: list[str] = []
    warnings: list[str] = []
    if not (md or "").strip():
        return ["Tệp câu hỏi bài đọc rỗng"], warnings

    parsed = parse_reading_questions(md)
    if not parsed.title.startswith(TITLE_PREFIX):
        errors.append(
            f"Tiêu đề tệp phải bắt đầu bằng `{TITLE_PREFIX}` (hiện là `{parsed.title or 'không có'}`)")
    numbers = [q.number for q in parsed.questions]
    if numbers != list(range(1, QUESTION_COUNT + 1)):
        errors.append(
            f"Phải có đúng {QUESTION_COUNT} câu `### Câu N:` đánh số 1 đến {QUESTION_COUNT}; "
            f"hiện có {len(numbers)} câu (số thứ tự: {numbers or 'không có'})")

    corpus = reading_corpus(reading_html) if reading_html is not None else None
    all_code_text: list[str] = []
    for q in parsed.questions:
        tag = f"Câu {q.number}"
        fenced, inline = extract_quotes(q.text)
        hint_fenced, hint_inline = extract_quotes(q.hint_text)
        all_code_text += fenced + hint_fenced
        # Cấu trúc gợi ý
        if not q.has_hint:
            errors.append(f"{tag} thiếu khối gợi ý `> **{HINT_MARKER} & Định hướng đáp án:**`")
        else:
            if not HINT_MIN_BULLETS <= len(q.bullets) <= HINT_MAX_BULLETS:
                errors.append(
                    f"{tag}: gợi ý phải có {HINT_MIN_BULLETS}-{HINT_MAX_BULLETS} dòng gạch đầu dòng, hiện có {len(q.bullets)}")
            if q.other_lines:
                errors.append(
                    f"{tag}: mỗi dòng gợi ý phải bắt đầu bằng `> - ` (gạch đầu dòng); dòng sai: `{q.other_lines[0][:60]}`")
            no_period = [b for b in q.bullets if not b.rstrip().endswith(".")]
            if no_period:
                errors.append(f"{tag}: mỗi dòng gợi ý phải kết thúc bằng dấu chấm; thiếu ở `{no_period[0][-40:]}`")
        # Nhãn, tài liệu khác
        labels = find_level_labels(q.text)
        if labels:
            errors.append(f"{tag} có nhãn mức độ/phân loại ({', '.join(labels)}); câu hỏi phải đi thẳng vào nội dung")
        refs = find_other_material_refs(q.text + "\n" + q.hint_text)
        if refs:
            errors.append(f"{tag} nhắc tới tài liệu khác ({', '.join(refs)}); chỉ được dựa vào chính bài đọc")
        # Tên định danh inline
        bad_ids = _inline_identifier_issues(inline + hint_inline)
        if bad_ids:
            errors.append(
                f"{tag}: tên biến/hàm bằng tiếng Việt trong đoạn mã inline: "
                + ", ".join(f"`{n}`" for n in bad_ids[:6]) + "; đổi sang tiếng Anh đúng quy ước")
        # Neo vào bài đọc
        quotes = fenced + inline
        if not quotes:
            errors.append(
                f"{tag} chưa trích nguyên văn mã, lệnh hay dòng dữ liệu từ bài đọc (đặt trong `...` hoặc khối ```)")
        elif corpus is not None:
            anchored = [x for x in quotes if len(normalize_for_match(x)) >= MIN_ANCHOR_CHARS
                        and normalize_for_match(x) in corpus]
            if not anchored:
                errors.append(
                    f"{tag}: không đoạn trích nào có trong reading.html (ví dụ `{quotes[0][:50]}`); "
                    "phải trích đúng nguyên văn từ bài đọc, không bịa mã mới")
            if q.number == 1:
                invented = [x for x in quotes if len(normalize_for_match(x)) >= MIN_STRICT_CHARS
                            and normalize_for_match(x) not in corpus]
                if invented:
                    errors.append(
                        f"{tag}: đoạn trích `{invented[0][:50]}` không có trong reading.html; "
                        "câu 1 phải trích nguyên văn đoạn có thật của bài đọc")

    # Chữ trong văn xuôi (bỏ mã): từ cấm, emoji, thẻ ngoặc, IN HOA
    prose = strip_code(md)
    banned = find_banned_words(prose)
    if banned:
        errors.append("Có từ/cụm từ cấm: " + ", ".join(f"`{w}`" for w in banned[:8]))
    if find_emoji(md):
        errors.append("Có emoji; câu hỏi chỉ dùng chữ")
    tags = find_bracket_tags(prose)
    if tags:
        errors.append("Có thẻ ngoặc vuông kiểu [NOTE]: " + ", ".join(tags[:4]))
    caps = find_all_caps(prose)
    if caps:
        errors.append("Có cụm chữ IN HOA: " + ", ".join(f"`{c[:30]}`" for c in caps[:3]))
    # Chuẩn mã trong khối ```: định danh tiếng Anh, nhãn ngôn ngữ
    errors += find_code_style_issues(md)
    return errors, warnings


LEGACY_JSON_NAME = "reading_questions.json"


def stale_json_problem(md: str, json_text: str) -> str:
    """Lỗi nếu `reading_questions.json` cạnh tệp md hỏi câu không có trong md (rỗng nếu json rỗng hoặc khớp).

    Nguồn duy nhất là `reading_questions.md`; json là bản cũ của luồng sinh trước. Để json lệch nằm cạnh md thì người
    dùng hay công cụ upload đọc nhầm sẽ lấy câu hỏi không còn khớp bài đọc."""
    import json

    try:
        data = json.loads(json_text)
    except ValueError:
        return ""
    items = (data.get("questions") or data.get("cases") or []) if isinstance(data, dict) else data
    texts = [str(q.get("question") or q.get("content") or "") if isinstance(q, dict) else str(q)
             for q in (items if isinstance(items, list) else [])]
    md_norm = normalize_for_match(md)
    stale = [i for i, t in enumerate(texts, 1) if t.strip() and normalize_for_match(t) not in md_norm]
    if not stale:
        return ""
    return (f"{LEGACY_JSON_NAME} là bản cũ: câu {', '.join(map(str, stale[:5]))} không có trong reading_questions.md. "
            "Nguồn duy nhất là tệp .md; chuyển tệp json vào lưu trữ để không ai đọc nhầm")


def needs_review_path(md_path) -> Path:
    """Tệp đánh dấu bộ câu hỏi cần giảng viên duyệt tay, nằm cạnh `reading_questions.md`."""
    p = Path(md_path)
    return p.with_name(p.stem + NEEDS_REVIEW_SUFFIX)
