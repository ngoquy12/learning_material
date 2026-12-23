"""
core/validators/reading_validator.py
Programmatic Validation Layer for Reading Materials.
Checks HTML structure, JS syntax, Mermaid diagram syntax, and pedagogical standards using BeautifulSoup AST.
"""

import html
import re
from typing import Tuple, List, Dict, Any, Union
from bs4 import BeautifulSoup, NavigableString
from core.validators.syntax_linter import lint_html_syntax
from core.validators.master_validator import register_validator
from core.reading_budget import (
    LEARN_WITH_AI_MAX_WORDS,
    MAX_SIMULATORS,
    READING_TARGET_MINUTES,
    READING_WORD_CAP,
    READING_WORD_CAP_FIRST,
    READING_WORD_MAX,
    READING_WORD_MIN,
    SELF_TEST_COUNT,
    budget_findings,
    count_simulators,
    count_words,
    measure_html,
    measure_section_words,
    section_word_budgets,
)

def visible_text(html: str) -> str:
    """Văn bản người học nhìn thấy: bỏ script, style, chú thích HTML và thẻ."""
    try:
        soup = BeautifulSoup(html, "html.parser")
    except Exception:
        return re.sub(r"<[^>]+>", " ", html)
    from bs4 import Comment

    for tag in soup(["script", "style"]):
        tag.extract()
    for c in soup.find_all(string=lambda x: isinstance(x, Comment)):
        c.extract()
    return soup.get_text(separator=" ")


def shrink_feedback(word_count: int, html: str = "", cap: int = READING_WORD_CAP) -> str:
    """
    Phản hồi rút gọn có SỐ cụ thể. Bản cũ chỉ nói "hãy rút gọn" nên LLM cắt quá ít
    (lần chạy thật: 3133 -> 2597 -> 2772 từ, hết lượt thử vẫn vượt).

    Nếu truyền `html` (bài đã biên dịch) và tách được các `<section id="section-N">`, thông
    điệp nêu thêm số từ đo được của từng mục so với giới hạn và chỉ mục vượt nhiều nhất.
    """
    cut = max(word_count - cap, 0)
    msg = (
        f"Bài đọc quá dài (đang {word_count} từ không tính mã, cần <= {cap} từ, cắt khoảng {cut} từ) "
        f"so với giới hạn {READING_TARGET_MINUTES} phút (mục tiêu {READING_WORD_MIN}-{READING_WORD_MAX} từ). "
        "Hãy bỏ ví dụ phụ và giải thích lặp lại, giữ 1 vấn đề chính."
    )
    budgets = section_word_budgets()
    measured = {k: v for k, v in measure_section_words(html).items() if k in budgets} if html else {}
    if not measured:
        return msg
    detail = "; ".join(f"Mục {k}: {measured[k]}/{budgets[k]} từ" for k in sorted(measured))
    worst = max(measured, key=lambda k: measured[k] - budgets[k])
    over = measured[worst] - budgets[worst]
    if over > 0:
        msg += (
            f" Số từ từng mục (đo được/giới hạn): {detail}. "
            f"Mục {worst} vượt nhiều nhất ({measured[worst]} từ, vượt {over} từ): cắt mục này trước."
        )
    else:
        msg += f" Số từ từng mục (đo được/giới hạn): {detail}."
    return msg


# ─────────────────────────────────────────────────────────────────────────────
# Quy tắc cấu trúc KS26 của bài đọc thường
# ─────────────────────────────────────────────────────────────────────────────

_ORIENTATION_PARTS = 3
_LEARN_WITH_AI_ITEMS = 2
_APPLIES_RE = re.compile(r"áp dụng mục 2\.\d", re.IGNORECASE)
_EXAMPLE_TITLE_RE = re.compile(r"3\.\d")
_MISTAKE_LABELS = ("Tình huống", "Chạy thử", "Vì sao", "Cách sửa")
# Nhãn: số thứ tự một cấp (tùy chọn), tên nhãn, đuôi ngắn (tối đa 5 từ) rồi dấu ngăn ":" "(" hoặc gạch ngang.
_LABEL_NUMBER = r"(?:\d{1,2}[.)]\s+|[-•]\s+)?"
_LABEL_TAIL = r"(?:\s+(?:[^\s:.(–—]|\.(?=\d))+){0,5}?"
_LABEL_SEPARATOR = r"\s*(?:[:(–—]|\s-\s)"
# Trong đoạn văn, đuôi chỉ được nhận khi có dấu ngăn: câu thường mở đầu bằng "Vì sao ..." không phải nhãn.
_LABEL_RES = {
    label: re.compile(rf"{_LABEL_NUMBER}{label}(?:{_LABEL_TAIL}{_LABEL_SEPARATOR}|\s*(?:\.|$))", re.IGNORECASE)
    for label in _MISTAKE_LABELS
}
# Ô tiêu đề (tiêu đề con, ô bảng, chữ đậm đứng đầu đoạn) được có đuôi ngắn mà không cần dấu ngăn.
_TITLE_LABEL_RES = {
    label: re.compile(rf"{_LABEL_NUMBER}{label}{_LABEL_TAIL}(?:{_LABEL_SEPARATOR}|\s*\.?$)", re.IGNORECASE)
    for label in _MISTAKE_LABELS
}
_TITLE_TAGS = ("h3", "h4", "h5", "h6", "dt", "summary", "th", "strong", "b")
_INLINE_TAGS = ("span", "strong", "b", "em", "i")
_LABEL_TAGS = _TITLE_TAGS + ("p", "li", "div", "span", "td", "dd")
_MISTAKE_TITLE_RE = re.compile(r"[\d.)\s]*(?:lỗi|sai lầm)\b", re.IGNORECASE)
_MISTAKE_GROUP_RE = re.compile(r"(?:lỗi|sai lầm) thường gặp", re.IGNORECASE)
# Tiêu đề chỉ giới thiệu các lỗi đứng sau nó (không nêu một lỗi cụ thể).
_GROUP_TITLE_RE = re.compile(
    r"[\d.)\s]*(?:(?:các|những|một số) )?(?:lỗi|sai lầm) thường gặp(?: và cách (?:tránh|khắc phục|sửa))?\s*[.:]?$",
    re.IGNORECASE,
)
_OUTPUT_CLASSES = {"language-text", "language-txt", "language-output", "language-plaintext"}


def _text(node) -> str:
    return " ".join(node.get_text(" ").split())


def _orientation_errors(soup, order, first_lesson: bool) -> List[str]:
    blocks = soup.select("#course-orientation")
    if not first_lesson:
        if blocks:
            return ["Định hướng: chỉ lesson đầu môn có khối #course-orientation, bài này không được có (đang có "
                    f"{len(blocks)} khối)."]
        return []
    if len(blocks) != 1:
        return [f"Định hướng: lesson đầu môn cần đúng 1 khối #course-orientation trước Mục 1 (đang có {len(blocks)})."]
    block, errors = blocks[0], []
    sec1 = soup.find(id="section-1")
    if sec1 is not None and order[id(block)] > order[id(sec1)]:
        errors.append("Định hướng: khối #course-orientation phải đứng trước Mục 1.")
    parts = len(block.find_all("h3"))
    if parts != _ORIENTATION_PARTS:
        errors.append(f"Định hướng: khối #course-orientation có {parts} phần (h3), yêu cầu đúng {_ORIENTATION_PARTS} phần.")
    codes = len(block.find_all("pre")) + sum(1 for c in block.find_all("code") if not c.find_parent("pre"))
    if codes:
        errors.append(f"Định hướng: khối #course-orientation có {codes} đoạn mã, yêu cầu 0 đoạn mã.")
    return errors


def _learn_with_ai_errors(soup, order) -> List[str]:
    boxes = soup.select("#learn-with-ai")
    if len(boxes) != 1:
        return [f"Học cùng AI: có {len(boxes)} khối #learn-with-ai, yêu cầu đúng 1 khối trong Mục 5."]
    box, errors = boxes[0], []
    selftest = soup.find(id="selftest-section") or soup.select_one(".selftest-question")
    if box.find_parent(id="section-5") is None or (selftest is not None and order[id(box)] > order[id(selftest)]):
        errors.append("Học cùng AI: khối #learn-with-ai phải nằm trong #section-5, trước phần tự kiểm tra (#selftest-section).")
    items = len(box.find_all("li"))
    if items != _LEARN_WITH_AI_ITEMS:
        errors.append(f"Học cùng AI: khối có {items} ý (li), yêu cầu đúng {_LEARN_WITH_AI_ITEMS} ý.")
    words = count_words(box.get_text("\n"))
    if words > LEARN_WITH_AI_MAX_WORDS:
        errors.append(f"Học cùng AI: khối dài {words} từ, tối đa {LEARN_WITH_AI_MAX_WORDS} từ.")
    return errors


def _example_errors(soup) -> List[str]:
    """Mỗi ví dụ Mục 3 có câu "Áp dụng mục 2.x" (trong ví dụ, hoặc trên thẻ mở hộp thoại của ví dụ)."""
    sec = soup.find(id="section-3")
    if sec is None:
        return []
    headings = [h for h in sec.find_all("h3") if "mô phỏng" not in _text(h).lower()]
    examples = [h for h in headings if _EXAMPLE_TITLE_RE.match(_text(h))] or headings
    index = {id(h): i for i, h in enumerate(examples)}
    bodies = [[] for _ in examples]
    current = None
    for node in sec.descendants:
        if id(node) in index:
            current = index[id(node)]
        elif current is not None and type(node) is NavigableString:
            bodies[current].append(str(node))
    missing = []
    for heading, body in zip(examples, bodies):
        text = " ".join(body)
        dialog = heading.find_parent("dialog")
        if dialog is not None and dialog.get("id"):
            opener = re.compile(rf"openModal\(\s*['\"]{re.escape(dialog['id'])}['\"]")
            text = " ".join([_text(dialog), *(_text(card) for card in sec.find_all(onclick=opener))])
        if not _APPLIES_RE.search(" ".join(text.split())):
            missing.append(_text(heading))
    if not missing:
        return []
    return [f"Mục 3: {len(missing)}/{len(examples)} ví dụ thiếu câu \"Áp dụng mục 2.x\" (mỗi ví dụ cần nêu ý của Mục 2 "
            f"mà nó áp dụng): {'; '.join(missing)}."]


def _is_wrong_code(pre) -> bool:
    """Khối mã do người viết đặt vào, không phải ô kết quả chạy."""
    if str(pre.get("id", "")).startswith(("output-", "expected-")) or pre.has_attr("data-output-block"):
        return False
    code = pre.find("code")
    return code is None or code.get("data-code") == "1" or not _OUTPUT_CLASSES & set(code.get("class", []))


def _starts_block(tag) -> bool:
    """Phần tử trong dòng chỉ là nhãn khi đứng đầu đoạn (hoặc ngay sau <br>)."""
    node = tag
    while node is not None and node.name in _INLINE_TAGS:
        for sibling in node.previous_siblings:
            if getattr(sibling, "name", None) == "br":
                return True
            if type(sibling) is NavigableString and sibling.strip():
                return False
            if getattr(sibling, "name", None) and _text(sibling):
                return False
        node = node.parent
    return True


def _in_header_row(tag) -> bool:
    """
    Phần tử nằm trong hàng tiêu đề cột của bảng (bảng quyết định, bảng theo dõi), nên không phải nhãn.
    Hàng có cả th và td là hàng mang nhãn ở đầu hàng. Hàng đầu toàn td chỉ là tiêu đề cột khi không
    hàng nào khác của bảng mở đầu bằng một nhãn (bảng nhãn xếp dọc).
    """
    cell = tag if tag.name in ("td", "th") else tag.find_parent(["td", "th"])
    row = cell.find_parent("tr") if cell is not None else None
    if row is None:
        return False
    if row.find_parent("thead") is not None:
        return True
    kinds = {c.name for c in row.find_all(["td", "th"], recursive=False)}
    if "th" in kinds:
        return "td" not in kinds
    rows = row.find_parent("table").find_all("tr") if row.find_parent("table") is not None else [row]
    if row is not rows[0]:
        return False
    first_cells = (other.find(["td", "th"], recursive=False) for other in rows[1:])
    return not any(c is not None and any(r.match(_text(c)) for r in _TITLE_LABEL_RES.values()) for c in first_cells)


def _is_label(tag, label: str) -> bool:
    if tag.name not in _LABEL_TAGS or (tag.name in _INLINE_TAGS and not _starts_block(tag)):
        return False
    if _in_header_row(tag):
        return False
    patterns = _TITLE_LABEL_RES if tag.name in _TITLE_TAGS else _LABEL_RES
    return bool(patterns[label].match(_text(tag)))


def _label_count(tags, label: str) -> int:
    """Số nhãn trong đoạn; phần tử bọc ngoài một nhãn khác (div, p quanh strong) không tính thêm."""
    matched = [t for t in tags if _is_label(t, label)]
    outer = {id(parent) for t in matched for parent in t.parents}
    return sum(1 for t in matched if id(t) not in outer)


def _mistake_errors(soup, is_non_code: bool) -> List[str]:
    """
    Mỗi lỗi thường gặp của Mục 4 đủ Tình huống, Chạy thử, Vì sao, Cách sửa và mã sai. Một đoạn dưới tiêu đề
    h3/h4 là lỗi khi tiêu đề bắt đầu bằng "Lỗi"/"Sai lầm", nằm dưới tiêu đề "lỗi thường gặp", có ít nhất
    một nhãn hoặc có khối mã; còn lại là đoạn tóm tắt hay bảng quyết định.
    """
    sec = soup.find(id="section-4")
    if sec is None:
        return []
    segments = [(None, [])]
    for tag in sec.find_all(True):
        # Tiêu đề chính là một nhãn thì thuộc về lỗi đang xét, không mở đoạn mới.
        if tag.name in ("h3", "h4") and not any(_is_label(tag, label) for label in _MISTAKE_LABELS):
            segments.append((tag, []))
        else:
            segments[-1][1].append(tag)

    required = ", ".join(_MISTAKE_LABELS) + ("" if is_non_code else " và Mã sai")
    # (tiêu đề, số nhãn, số khối mã, có phải lỗi thường gặp) của từng đoạn.
    checked, parents = [], []
    for i, (heading, tags) in enumerate(segments):
        title = _text(heading) if heading is not None else ""
        in_group = False
        if heading is not None:
            parents = [(level, text) for level, text in parents if level < heading.name]
            in_group = any(_MISTAKE_GROUP_RE.search(text) for _, text in parents)
            parents.append((heading.name, title))
        counts = {label: _label_count(tags, label) for label in _MISTAKE_LABELS}
        codes = sum(1 for t in tags if t.name == "pre" and _is_wrong_code(t))
        is_mistake = bool(any(counts.values()) or codes)
        if not is_mistake:
            following = segments[i + 1][0] if i + 1 < len(segments) else None
            is_container = heading is not None and following is not None and following.name > heading.name
            is_mistake = not is_container and bool(in_group or _MISTAKE_TITLE_RE.match(title))
        checked.append((title, counts, codes, is_mistake))

    errors, found = [], 0
    for i, (title, counts, codes, is_mistake) in enumerate(checked):
        if not is_mistake:
            continue
        introduces = (not codes and not any(counts.values()) and _GROUP_TITLE_RE.match(title)
                      and any(later[3] for later in checked[i + 1:]))
        if introduces:
            continue
        items = max(1, *counts.values())
        found += items
        missing = [label for label in _MISTAKE_LABELS if counts[label] < items]
        forms = [f'mở đầu đoạn bằng "{label}:"' for label in missing]
        if not is_non_code and codes < items:
            missing.append("Mã sai")
            forms.append("đặt mã sai trong một khối <pre>")
        if missing:
            errors.append(f"Mục 4: lỗi thường gặp \"{title or 'đầu mục'}\" thiếu {', '.join(missing)} "
                          f"(mỗi lỗi cần đủ {required}; {', '.join(forms)}).")
    if not found:
        errors.append(f"Mục 4: không có lỗi thường gặp nào, cần ít nhất 1 lỗi đủ {required}. Một lỗi được nhận ra khi "
                      'tiêu đề h3/h4 bắt đầu bằng "Lỗi" hoặc "Sai lầm", nằm dưới tiêu đề "Lỗi thường gặp", '
                      "có đoạn mở đầu bằng một trong các nhãn trên, hoặc có khối mã.")
    return errors


def ks26_structure_errors(html: str, *, first_lesson: bool, is_orientation: bool, is_non_code: bool) -> List[str]:
    """
    Lỗi cấu trúc KS26 của một trang bài đọc. Độ dài, thời lượng và số khung chạy do budget_findings xét.
    Buổi Định hướng khai báo trong PM (`is_orientation`) chỉ chịu giới hạn số mô phỏng và ngân sách.
    """
    soup = BeautifulSoup(html or "", "html.parser")
    errors = []
    simulators = count_simulators(html)
    if simulators > MAX_SIMULATORS:
        errors.append(f"Mô phỏng: trang có {simulators} mô phỏng, tối đa {MAX_SIMULATORS} mô phỏng.")
    if is_orientation:
        return errors

    order = {id(tag): i for i, tag in enumerate(soup.find_all(True))}
    questions = len(soup.select(".selftest-question"))
    if questions != SELF_TEST_COUNT:
        errors.append(f"Tự kiểm tra: có {questions} câu (.selftest-question), yêu cầu đúng {SELF_TEST_COUNT} câu.")
    errors += _learn_with_ai_errors(soup, order)
    errors += _orientation_errors(soup, order, first_lesson)
    errors += _example_errors(soup)
    errors += _mistake_errors(soup, is_non_code)
    return errors


def validate_reading_json_payload(payload: Dict[str, Any]) -> Tuple[bool, List[str]]:
    """Validates structured JSON payload before rendering Jinja2 HTML."""
    if not isinstance(payload, dict) or not payload:
        return False, ["Payload JSON bài đọc bị trống hoặc không đúng định dạng dictionary."]
    
    errors = []
    required_keys = ["sec1_html", "sec2_html", "sec3_html", "sec4_html"]
    for k in required_keys:
        if not payload.get(k):
            errors.append(f"Payload JSON thiếu thông tin trường dữ liệu bắt buộc '{k}'.")
            
    return len(errors) == 0, errors

@register_validator("READING")
def validate_reading_material(content: Union[str, Dict[str, Any]], metadata: Dict[str, Any] = None) -> Tuple[bool, List[str]]:
    """
    Validates a generated reading material for structural integrity, syntax, and pedagogical standards.
    Uses BeautifulSoup DOM AST parser for robust structural verification.
    """
    if isinstance(content, dict):
        content = content.get("html") or str(content)
        
    if not content:
        return False, ["Nội dung bài đọc bị trống."]
        
    errors = []
    
    metadata = metadata or {}
    lesson_type = str(metadata.get("lesson_type", "")).upper()
    lesson_title = str(metadata.get("lesson_title", "")).lower()
    
    # Dùng chung bộ phân loại ở core/session_types.py thay vì giữ bản sao heuristic
    # riêng. Hai bản sao trôi khỏi nhau nghĩa là cùng một bài học được coi là buổi
    # định hướng ở nơi này nhưng không phải ở nơi kia.
    #
    # `lesson_type` là LOẠI BUỔI (session_kind) chứ không phải loại lesson: trước đây nó
    # được truyền làm "session_type" nên khi buổi là THEORY, detect_session_type trả ngay
    # THEORY và bỏ qua tiêu đề — bài định hướng bị chấm như bài lập trình trong vòng thử
    # lại, rồi lại bị chấm như bài định hướng khi kiểm sau (chỉ có tiêu đề).
    from core.session_types import is_orientation_lesson

    is_first_lesson = bool(metadata.get("is_first_lesson"))
    is_orientation = bool(metadata.get("is_orientation")) or is_orientation_lesson(
        str(metadata.get("lesson_title", "") or ""),
        str(metadata.get("lesson_details", "") or ""),
        metadata.get("lesson_type", ""),
        is_first_lesson,
    )
    
    # 1. HTML & JS Syntax Validation
    is_valid_syntax, syntax_errors = lint_html_syntax(content)
    if not is_valid_syntax:
        errors.extend(syntax_errors)    
        
    try:
        soup = BeautifulSoup(content, "html.parser")
    except Exception:
        soup = None

    tech_stack_str = str(metadata.get("tech_stack") or "").lower().strip()
    course_name_str = str(metadata.get("course_name") or "")
    from core.course_nature import is_non_code_subject
    is_non_code = is_non_code_subject(tech_stack=tech_stack_str, course_name=course_name_str, lesson_title=lesson_title)

    if is_orientation:
        # Orientation Lesson Validation (Session 01)
        # Check that NO runnable code sandboxes exist
        # Xét trên HTML đã bỏ <script>: mẫu trang luôn kèm hàm JS runVizStep() dùng chung,
        # kiểm trên HTML thô thì MỌI bài sinh từ mẫu đều bị coi là có code demo.
        no_script = re.sub(r"<script\b[^>]*>.*?</script>", " ", content, flags=re.DOTALL | re.IGNORECASE)
        if (
            "pyodide-editor" in no_script
            or "runCode(" in no_script
            or "runVizStep(" in no_script
            or 'id="viz-code-display"' in no_script
        ):
            errors.append("Bài đọc Định hướng Session 01 vi phạm quy chuẩn: CẤM tạo code demo hoặc code sandbox rỗng.")
            
        # Check presence of 3 core orientation topics
        content_lower = content.lower()
        if not ("lộ trình" in content_lower or "tổng quan" in content_lower or "roadmap" in content_lower or "timeline" in content_lower):
            errors.append("Bài đọc Session 01 thiếu nội dung Phần 1: Tổng quan nội dung & Lộ trình môn học (Timeline/List).")
        if not ("phương pháp" in content_lower or "tiền đề" in content_lower or "học tập" in content_lower):
            errors.append("Bài đọc Session 01 thiếu nội dung Phần 2: Phương pháp học tập hiệu quả & Kiến thức tiền đề.")
        if not ("demo" in content_lower or "sản phẩm" in content_lower or "kết quả" in content_lower or "dự án" in content_lower):
            errors.append("Bài đọc Session 01 thiếu nội dung Phần 3: Demo sản phẩm dự án đầu ra.")
    else:
        # Check non-code subject zero code violation
        if is_non_code:
            if "pyodide-editor" in content or re.search(r'\bdef\s+[a-zA-Z_]\w*\s*\(', content):
                errors.append("Bài đọc môn Phân tích thiết kế / Agile Scrum vi phạm quy chuẩn nghiêm ngặt: TUYỆT ĐỐI CẤM chứa mã nguồn code Python (def, return, pyodide-editor). Hãy sử dụng sơ đồ luồng Mermaid/UML, bảng quy tắc, hoặc kịch bản Gherkin/User Story.")

        # Standard Technical Lesson Validation (Must contain 5 Section IDs)
        required_section_ids = ["section-1", "section-2", "section-3", "section-4", "section-5"]
        if soup:
            missing_ids = [sid for sid in required_section_ids if not soup.find(id=sid)]
        else:
            missing_ids = [sid for sid in required_section_ids if f'id="{sid}"' not in content and f'id=\'{sid}\'' not in content]
            
        if missing_ids:
            errors.append(f"Bài đọc vi phạm định dạng 5 Section cố định: thiếu các Section ID {', '.join(missing_ids)}.")

        # Section 3 AST / Diagram / Code Block Check
        if soup:
            sec3_node = soup.find(id="section-3")
            if sec3_node:
                if is_non_code:
                    has_content = bool(sec3_node.find("pre") or sec3_node.find("code") or sec3_node.find(class_="mermaid") or "mermaid" in str(sec3_node) or sec3_node.find("table"))
                    if not has_content:
                        errors.append("Section 3 vi phạm quy chuẩn: Bắt buộc phải chứa các sơ đồ quy trình Mermaid, bảng đặc tả hoặc kịch bản minh họa.")
                else:
                    has_code = bool(sec3_node.find("pre") or sec3_node.find("code") or "pyodide-editor" in str(sec3_node))
                    if not has_code:
                        errors.append("Section 3 vi phạm quy chuẩn: Bắt buộc phải chứa khối mã nguồn ví dụ thực hành (<pre><code>...).")
                
                # Section 3 Minimum 3 Progressive Examples Check
                h3_count = len(sec3_node.find_all("h3"))
                if h3_count < 3:
                    errors.append(f"Section 3 vi phạm quy chuẩn: Phải có ít nhất 3 ví dụ ứng dụng thực tế 3.1, 3.2, 3.3 (hiện tại có {h3_count} ví dụ).")
        else:
            if "id=\"section-3\"" in content or "id='section-3'" in content:
                sec3_match = re.search(r'id=["\']section-3["\'].*?(?=<section|\Z)', content, re.DOTALL)
                if sec3_match:
                    sec3_text = sec3_match.group(0)
                    if not is_non_code and not ("<pre" in sec3_text or "<code" in sec3_text or "pyodide-editor" in sec3_text):
                        errors.append("Section 3 vi phạm quy chuẩn: Bắt buộc phải chứa khối mã nguồn ví dụ thực hành (<pre><code>...).")
                    h3_count = len(re.findall(r'<h3\b[^>]*>', sec3_text))
                    if h3_count < 3:
                        errors.append(f"Section 3 vi phạm quy chuẩn: Phải có ít nhất 3 ví dụ ứng dụng thực tế 3.1, 3.2, 3.3 (hiện tại có {h3_count} ví dụ).")

    # 2b. Liên kết tài liệu tham khảo thật (Mục 5): không còn URL dự phòng cứng, thiếu thì bắt sinh lại.
    if metadata.get("enforce_word_budget") and soup is not None:
        sec5 = soup.find(id="section-5")
        if sec5 is not None and not any(
            str(a.get("href", "")).lower().startswith(("http://", "https://")) for a in sec5.find_all("a")
        ):
            errors.append(
                "Mục 5 thiếu liên kết tài liệu tham khảo chính thức: thêm 1-3 URL https thật trong trường "
                "`references` (tài liệu của hãng/ngôn ngữ), tuyệt đối không bịa URL."
            )

    # 3. Forbidden Text Emoji Check
    from agents.reviewer_agents import check_forbidden_emojis
    emoji_err = check_forbidden_emojis(content)
    if emoji_err:
        errors.append(f"Bài đọc chứa emoji văn bản bị cấm: {emoji_err}")

    # 4. Pyodide WASM Browser Compatibility Check strictly for Python code blocks
    is_python_course = (tech_stack_str == "python" or "python" in tech_stack_str) and not any(
        kw in tech_stack_str for kw in ["sql", "git", "bash", "docker", "agile", "architecture", "uml", "design", "java", "javascript", "react", "node", "cpp", "c++"]
    )
    if not is_orientation and not is_non_code and is_python_course:
        from core.validators.syntax_linter import lint_pyodide_compatibility
        pyodide_errors = lint_pyodide_compatibility(content)
        if pyodide_errors:
            errors.extend(pyodide_errors)

    # 5b. Độ dài, thời lượng, số khung chạy (nguồn: core/reading_budget.py) và cấu trúc KS26.
    # Chỉ áp dụng khi người gọi bật (reviewer của pipeline, cổng harness): các lời gọi kiểm tra cấu trúc
    # với đoạn HTML mẫu ngắn không bị coi là bài đọc hoàn chỉnh.
    enforce_budget = bool(metadata.get("enforce_word_budget"))
    if enforce_budget:
        measure = measure_html(content)
        budget_errors, _ = budget_findings(measure, is_first_lesson)
        cap = READING_WORD_CAP_FIRST if is_first_lesson else READING_WORD_CAP
        errors.extend(
            shrink_feedback(measure.words, content, cap) if e.startswith("Bài đọc quá dài") else e
            for e in budget_errors
        )
    if metadata.get("enforce_ks26", enforce_budget):
        errors.extend(ks26_structure_errors(
            content, first_lesson=is_first_lesson, is_orientation=is_orientation, is_non_code=is_non_code
        ))

    # 5c. Định danh trong khối mã phải bằng tiếng Anh (core/code_style.py)
    if metadata.get("enforce_code_style") and not is_non_code and not is_orientation:
        from core.code_style import find_non_english_identifiers_in_html
        bad_names = find_non_english_identifiers_in_html(content)
        if bad_names:
            errors.append(
                "Mã nguồn đặt tên biến/hàm bằng tiếng Việt: " + ", ".join(f"`{n}`" for n in bad_names[:12])
                + ". Đổi toàn bộ định danh sang tiếng Anh đúng quy ước ngôn ngữ (ví dụ `calculate_total`, `items`, `score`); "
                "lời văn, chú thích và chuỗi in ra vẫn là tiếng Việt có dấu."
            )

    # 6. Minimum length check
    if len(content.strip()) < 500:
        errors.append(f"Độ dài bài đọc quá ngắn ({len(content)} ký tự, yêu cầu tối thiểu 500 ký tự).")

    # 7. Automated Visual Regression & Layout Inspection (Rule 3 & 11)
    from core.validators.visual_linter import validate_html_visual_layout
    # Bài định hướng không có sandbox, Section 2.4 hay mục lục 2 cấp: báo cho bộ kiểm hình thức biết.
    is_valid_vis, visual_errors = validate_html_visual_layout(content, {**metadata, "is_orientation": is_orientation})
    if not is_valid_vis:
        errors.extend(visual_errors)

    # 8. Từ cấm (nhé, làm chủ, giải mã, ...): danh sách duy nhất ở core/harness/text_rules.py, được
    #    core/validators/visual_linter.py kiểm trên văn bản hiển thị ở bước 7 nên không lặp lại ở đây.

    # 9. Requirement Callout Box Check Before Code Sandboxes
    if not is_orientation and not is_non_code and ("code-sb-" in content or "language-python" in content):
        if not ("Yêu cầu bài toán" in content or "Yêu cầu" in content or "font-bold text-sky-900" in content or "border-sky-200" in content):
            errors.append("Bài đọc vi phạm quy chuẩn: Trước mỗi code sandbox cần có khối thông tin Yêu cầu bài toán thực hành rõ ràng.")


    # 10. Kiểm bổ sung (href="#", nút thiếu type, ảnh thiếu chú thích, chữ HOA, thẻ [NOTE], chỗ giữ chỗ):
    #     cổng harness gọi riêng nên có thể tắt bằng enforce_extra_checks=False; mặc định bật cùng giới hạn số từ,
    #     tức là trong đường reviewer của pipeline lúc sinh bài.
    if metadata.get("enforce_extra_checks", bool(metadata.get("enforce_word_budget"))):
        from core.validators.reading_checks import extra_checks

        extra_errors, _ = extra_checks(content)
        errors.extend(extra_errors)

    return len(errors) == 0, errors
