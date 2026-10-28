"""
core/validators/reading_validator.py
Programmatic Validation Layer for Reading Materials.
Checks HTML structure, JS syntax, Mermaid diagram syntax, and pedagogical standards using BeautifulSoup AST.
"""

import html
import re
from typing import Tuple, List, Dict, Any, Union
from bs4 import BeautifulSoup
from core.validators.syntax_linter import lint_html_syntax
from core.validators.master_validator import register_validator
from core.reading_budget import (
    READING_TARGET_MINUTES,
    READING_WORD_MAX,
    READING_WORD_MIN,
    measure_section_words,
    section_word_budgets,
)

READING_WORD_TOLERANCE_HIGH = 1.2   # vượt trần tối đa 20% mới bị từ chối
READING_WORD_TOLERANCE_LOW = 0.5    # dưới nửa mức tối thiểu mới bị từ chối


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


def count_visible_words(html: str) -> int:
    """Số từ hiển thị (bỏ script, style, nav, footer) - cùng cách đếm với giới hạn 15 phút."""
    try:
        soup = BeautifulSoup(html, "html.parser")
    except Exception:
        return len(re.sub(r"<[^>]+>", " ", html).split())
    for tag in soup(["script", "style", "nav", "footer"]):
        tag.extract()
    return len(soup.get_text(separator=" ").split())


def shrink_feedback(word_count: int, html: str = "") -> str:
    """
    Phản hồi rút gọn có SỐ cụ thể. Bản cũ chỉ nói "hãy rút gọn" nên LLM cắt quá ít
    (lần chạy thật: 3133 -> 2597 -> 2772 từ, hết lượt thử vẫn vượt).

    Nếu truyền `html` (bài đã biên dịch) và tách được các `<section id="section-N">`, thông
    điệp nêu thêm số từ đo được của từng mục so với giới hạn và chỉ mục vượt nhiều nhất.
    """
    cut = max(word_count - READING_WORD_MAX, 0)
    msg = (
        f"Bài đọc quá dài (đang {word_count} từ, cần <= {READING_WORD_MAX} từ, cắt khoảng {cut} từ) "
        f"so với giới hạn {READING_TARGET_MINUTES} phút ({READING_WORD_MIN}-{READING_WORD_MAX} từ). "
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

    is_orientation = bool(metadata.get("is_orientation")) or is_orientation_lesson(
        str(metadata.get("lesson_title", "") or ""),
        str(metadata.get("lesson_details", "") or ""),
        metadata.get("lesson_type", ""),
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

    # 5b. Giới hạn thời lượng đọc (nguồn: core/reading_budget.py)
    # Chỉ áp dụng khi người gọi bật (reviewer của pipeline): các lời gọi kiểm tra cấu trúc
    # với đoạn HTML mẫu ngắn không bị coi là bài đọc hoàn chỉnh.
    if metadata.get("enforce_word_budget"):  # bài định hướng cũng đọc trong 15 phút nên cùng một giới hạn
        word_count = count_visible_words(content)
        upper = int(READING_WORD_MAX * READING_WORD_TOLERANCE_HIGH)
        lower = int(READING_WORD_MIN * READING_WORD_TOLERANCE_LOW)
        if word_count > upper:
            errors.append(shrink_feedback(word_count, content))
        elif word_count < lower:
            errors.append(
                f"Bài đọc quá ngắn ({word_count} từ), thiếu chiều sâu so với mức {READING_WORD_MIN}-{READING_WORD_MAX} từ."
            )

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
