# agents/reviewer_agents.py
import json
from typing import Dict, Any
from core.state import AgentState
from core.memory_context import memory_prompt_block
from core.utils.text_match import has_any_term
from config.settings import get_agent_prompt
from core.llm import call_llm
from core.reading_budget import MAX_SANDBOXES, MAX_SIMULATORS, SELF_TEST_COUNT
import re

from core.scope_calculator import validate_text_against_scope
from core.validators.syntax_linter import lint_html_syntax
from core.validators.master_validator import validate_resource

def _unreadable_review(reviewer: str, detail: str = "") -> Dict[str, Any]:
    """
    Kết quả khi không đọc được phán quyết của reviewer: TỪ CHỐI, không phải duyệt.

    Bản trước trả APPROVED trong nhánh này, nên mỗi lần mô hình trả JSON hỏng thì
    bản chưa ai kiểm tra lại được đóng dấu "đạt chuẩn" kèm câu giải thích nghe như
    đã kiểm tra thật.
    """
    return {
        "status": "REJECTED",
        "score": 0,
        "feedback": (
            f"{reviewer} không trả về phán quyết đọc được ({detail or 'JSON không hợp lệ'}); "
            "chưa thể xác nhận đạt chuẩn. Cần kiểm định lại."
        ),
        "critical_errors": [],
    }


def _normalize_review(result: Any, reviewer: str) -> Dict[str, Any]:
    """Chuẩn hóa phán quyết: status viết hoa, phải là APPROVED/REJECTED, luôn có feedback."""
    if not isinstance(result, dict):
        return _unreadable_review(reviewer, "kết quả không phải đối tượng JSON")
    status = str(result.get("status", "")).strip().upper()
    if status not in ("APPROVED", "REJECTED"):
        return _unreadable_review(reviewer, f"status không hợp lệ: {result.get('status')!r}")
    result["status"] = status
    if not isinstance(result.get("feedback"), str):
        result["feedback"] = "" if status == "APPROVED" else "Reviewer từ chối nhưng không nêu lý do."
    return result


# Số lỗi tối đa gửi lại cho mô hình ở mỗi lần thử. Trước đây chỉ 2 lỗi đầu nên mỗi vòng sửa được rất ít;
# 8 đủ để sửa một lượt mà không làm loãng phản hồi.
MAX_FEEDBACK_ERRORS = 8
_ALWAYS_SHOWN_PREFIXES = ("Bài đọc quá dài", "Bài đọc quá ngắn")


def select_feedback_errors(errors, limit: int = MAX_FEEDBACK_ERRORS) -> list:
    """Tối đa `limit` lỗi đầu; lỗi độ dài (thường nằm cuối danh sách) luôn được giữ để mô hình biết phải cắt/thêm bao nhiêu."""
    errors = list(errors)
    shown = errors[:limit]
    shown += [e for e in errors[limit:] if str(e).startswith(_ALWAYS_SHOWN_PREFIXES)]
    return shown


def check_syntax_errors(html_text: str) -> str:
    """
    Programmatically lints HTML and JS syntax to prevent Unexpected Token
    or unclosed tag errors prior to reviewer approval.
    """
    if not html_text:
        return ""
    is_valid, errors = lint_html_syntax(html_text)
    if not is_valid:
        return f"Lỗi cú pháp HTML/JS không hợp lệ (Linter Error): {'; '.join(select_feedback_errors(errors))}"
    return ""

def check_forbidden_keywords(text: str, tech_stack: str, forbidden_scope: set = None) -> str:
    """
    Checks for out-of-scope keywords or concepts based on dynamic syllabus contracts
    or stack isolation rules to prevent cognitive overload.
    """
    if not text:
        return ""
        
    # 1. Dynamic Syllabus Contract Check if forbidden_scope provided
    if forbidden_scope:
        violations = validate_text_against_scope(text, forbidden_scope)
        if violations:
            return f"Nội dung bài học vi phạm ranh giới kiến thức: phát hiện từ khóa vượt cấp '{', '.join(violations[:3])}' chưa được học trong phạm vi này."

    # 2. Stack Category Check (Generic matching based on provided tech_stack)
    if tech_stack:
        tech_lower = tech_stack.lower()
        if "core" in tech_lower and any(kw in text.lower() for kw in ["fastapi", "uvicorn", "pydantic", "sqlalchemy", "express", "springboot"]):
            return f"Nội dung môn {tech_stack.upper()} bị lẫn khái niệm framework/database nâng cao không thuộc phạm vi core."

    # 3. Dynamic Multi-Stack Syntax Scope Check (Zero-Hardcode Policy)
    if forbidden_scope and tech_stack:
        from core.domain_adapters import get_forbidden_syntax_for_scope
        forbidden_syntax = get_forbidden_syntax_for_scope(tech_stack, forbidden_scope)
        if forbidden_syntax:
            code_blocks = re.findall(r'```(?:[a-zA-Z0-9_\-]+)?\n(.*?)```', text, re.DOTALL)
            code_corpus = "\n".join(code_blocks) if code_blocks else ""
            if code_corpus:
                found_tokens = []
                for token in forbidden_syntax:
                    tok_clean = token.rstrip('(').rstrip('.').strip()
                    if tok_clean:
                        tok_pattern = r'\b' + re.escape(tok_clean) + r'\b'
                        if re.search(tok_pattern, code_corpus):
                            found_tokens.append(token)
                if found_tokens:
                    return f"Mã nguồn chứa cú pháp vượt cấp '{', '.join(found_tokens[:3])}' chưa được học trong phạm vi buổi này ({tech_stack})."

    return ""

def check_forbidden_emojis(text: str) -> str:
    """
    Checks if text contains actual emoji characters.
    Emojis are strictly forbidden across all educational content.
    Standard typographical bullet points '•' and pedagogical directional arrows are allowed.
    """
    if not text:
        return ""
    # Normalize allowable pedagogical and directional arrows before scanning for emojis
    text_clean = re.sub(r'[\u2794\u279C\u27A1\u27A4\u2190-\u2199\u27F5-\u27FF]', '->', text)

    emoji_pattern = re.compile(
        "[\u2600-\u26FF"          # Warning ⚠️, symbols
        "\u2700-\u2793\u2795-\u27BF" # Dingbats (excluding technical arrows)
        "\u2139"                 # Info ℹ️
        "\u25B6"                 # Play ▶
        "\U0001F600-\U0001F64F" # Emoticons
        "\U0001F300-\U0001F5FF" # Misc Symbols and Pictographs (🐍, 🚀, 🔥)
        "\U0001F680-\U0001F6FF" # Transport and Map
        "\U0001F1E0-\U0001F1FF" # Flags
        "\U0001F900-\U0001F9FF" # Supplemental Symbols
        "\U0001FA70-\U0001FAFF" # Symbols and Pictographs Extended-A
        "]+", flags=re.UNICODE
    )
    match = emoji_pattern.search(text_clean)
    if match:
        return f"Nội dung vi phạm quy tắc: TUYỆT ĐỐI CẤM sử dụng icon/biểu tượng cảm xúc (emoji). Ký tự vi phạm: '{match.group(0)}'. Hãy thay bằng văn bản nhãn [NOTE], [TIP], [WARNING] hoặc Phosphor Icons <i class='ph-...'>."
    return ""

def check_unaccented_vietnamese(text: str) -> str:
    """
    Kiem tra va phat hien van ban Tieng Viet khong dau (unaccented Vietnamese text).
    Tat ca noi dung giang day phai dung Tieng Viet co dau chuan xac.
    """
    if not text or len(text) < 100:
        return ""
    
    unaccented_patterns = [
        r"\bphan mem\b", r"\bthuc te\b", r"\bdoanh nghiep\b", r"\bky su\b",
        r"\bdong thoi\b", r"\bphien ban\b", r"\bthu vien\b", r"\btren mot\b",
        r"\bneu nguoi\b", r"\btoan cuc\b", r"\bngon ngu\b", r"\bdu an\b",
        r"\bnghiem trong\b", r"\bgiai quyet\b", r"\btriet de\b", r"\bnha phat trien\b",
        r"\bnam ro\b", r"\bco che\b", r"\bvan hanh\b", r"\bhe thong\b",
        r"\bbien path\b", r"\bcommand line\b", r"\bhe dieu hanh\b", r"\bkhong tim\b",
        r"\btu choi\b", r"\bmoi truong ao\b", r"\bnhan ban\b", r"\bthu nho\b",
        r"\buu tien\b", r"\bbang so sanh\b", r"\bthiet lap\b", r"\bquy trinh\b",
        r"\bdieu kien\b", r"\btien quyet\b", r"\btrinh cai dat\b", r"\bphu hop\b",
        r"\btu dong\b", r"\bmo command\b", r"\bkich hoat\b", r"\bthoat khoi\b",
        r"\bquen kich\b", r"\bthuc hanh\b", r"\bcai dat\b", r"\bkhoi tao\b",
        r"\bmay tinh\b", r"\bca nhan\b", r"\brieng biet\b", r"\bvua tao\b",
        r"\bduoc tao\b", r"\bbao trang thai\b", r"\btra cuu\b", r"\bthay doi\b",
        r"\bduong dan\b", r"\bso sanh\b", r"\bnguyen nhan\b", r"\bkhac phuc\b"
    ]
    
    matches = []
    for pat in unaccented_patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            matches.append(m.group(0))
            if len(matches) >= 3:
                return (f"Nội dung vi phạm quy tắc nghiêm trọng: Phát hiện văn bản Tiếng Việt KHÔNG DẤU "
                        f"(các cụm từ không dấu: {', '.join(matches)}). "
                        f"Tất cả nội dung bài học, diễn giải, bài tập và câu hỏi BẮT BUỘC phải viết bằng TIẾNG VIỆT CÓ DẤU CHUẨN XÁC.")
    return ""

def check_knowledge_scope_violations(text: str, session_id: str = "", state: Dict[str, Any] = None) -> str:
    """
    Dynamically checks if content incorporates concepts or CLI commands from FUTURE lessons
    without hardcoding any specific language, framework, or lesson numbers.
    """
    if not text or not state:
        return ""

    future_lessons = state.get("future_lessons", [])
    if not future_lessons:
        return ""

    text_lower = text.lower()
    
    # Common stop words to exclude from keyword comparison
    stop_words = {
        "nguon", "dieu", "trong", "chuan", "thong", "chua", "khong", "danh", "trinh",
        "about", "where", "after", "before", "which", "there", "their", "other", "first",
        "setup", "basic", "lesson", "session", "overview", "intro", "tong", "quan"
    }

    prev_text = " ".join([f"{p.get('title','')} {p.get('details','')}" for p in state.get("previous_lessons", [])]).lower()
    curr_title = state.get("lesson_title", "").lower()
    curr_details = state.get("lesson_details", "").lower()
    combined_current_context = f"{prev_text} {curr_title} {curr_details}"

    for fut in future_lessons:
        fut_title = fut.get("title", "").strip().lower()
        fut_details = fut.get("details", "").strip().lower()
        
        # Extract technical tokens (length >= 3) from future lesson title & details
        import re
        tokens = re.findall(r'\b[a-zA-Z0-9_\-]{3,}\b', f"{fut_title} {fut_details}")
        
        for kw in tokens:
            if kw in stop_words:
                continue
            # If the keyword is explicitly in future details but missing in current scope
            if kw not in combined_current_context and len(kw) >= 3:
                # Check for explicit code/CLI usage of future command/term
                command_pattern = rf"\b{re.escape(kw)}\b"
                if re.search(command_pattern, text_lower):
                    return f"Cảnh báo vi phạm phạm vi kiến thức động: Bài học xuất hiện lệnh/thuật ngữ '{kw}' thuộc bài học tương lai '{fut.get('title')}' chưa được học."
    return ""

def check_structural_completeness(html_text: str, tech_stack: str = "", is_non_code: bool | None = None) -> str:
    """
    Programmatically verifies that promised content structures (Comparison Tables, Code Containers)
    are present in the HTML output to prevent truncated or incomplete lessons.
    """
    if not html_text:
        return ""
    
    text_lower = html_text.lower()
    
    # Check table completeness if table introduction exists
    if ("bảng so sánh" in text_lower or "so sánh các đặc tính" in text_lower) and "<table" not in text_lower:
        return "Nội dung bài đọc xuất hiện câu dẫn 'Bảng so sánh' nhưng bị thiếu hoàn toàn cấu trúc HTML <table>. Bắt buộc phải bổ sung Bảng so sánh chi tiết."
        
    # Check code container completeness if code introduction exists (only for programming/coding courses)
    tech_lower = (tech_stack or "").lower()
    is_non_code_course = is_non_code if is_non_code is not None else any(k in tech_lower for k in [
        "figma", "figjam", "ux", "ui/ux", "wireframe", "agile", "scrum", "product management", "heuristics", "design thinking"
    ])
    
    if not is_non_code_course:
        code_intro_patterns = [
            "dưới đây là mã nguồn",
            "chi tiết mã nguồn như sau",
            "mã nguồn thực thi",
            "đoạn mã nguồn sau",
            "xem mã nguồn bên dưới",
            "cú pháp và mã nguồn"
        ]
        has_code_promise = any(p in text_lower for p in code_intro_patterns)
        if has_code_promise and ("<code" not in text_lower and "code-container" not in text_lower):
            return "Nội dung bài đọc xuất hiện câu dẫn 'chi tiết mã nguồn' nhưng bị thiếu khối hiển thị mã nguồn (code container / live playground)."
        
    # Check that syntax blocks in non-interactive sections (like Section 2 and Section 4) do not contain interactive play buttons or editors
    import re
    # Extract all <section> elements along with their opening tag
    sections = re.findall(r'(<section\b[^>]*>)(.*?)</section>', html_text, re.DOTALL)
    for start_tag, sec_content in sections:
        # Section 2 (Knowledge & Examples) and Section 3 (Practical Demos) allow Live Code Sandboxes for runnable examples!
        if any(sec_id in start_tag for sec_id in ['id="interactive-demo"', 'id="interactive_demo"', 'id="section-2"', 'id="section-3"']):
            continue
        # Section 4 (Gotchas & Anti-patterns) must keep static code cards
        if 'onclick="runPythonCode' in sec_content or 'contenteditable="true"' in sec_content or 'sandbox-editor' in sec_content:
            return (
                "Phát hiện block code trong mục Lưu ý / Gotchas (Phần 4) đang hiển thị ở dạng editor chạy thử (IDE sandbox). "
                "Mục Gotchas bắt buộc phải sử dụng block code tĩnh (static block code) có màu sắc giống VS Code (không có nút Chạy/Play và Reset)."
            )
        
    # Check for double-wrapped code cards (nested macOS header structures)
    if re.search(
        r'<div[^>]*class="[^"]*(?:bg-slate-50|rounded-xl|border-slate-200)[^"]*"[^>]*>\s*'
        r'(?:<div[^>]*>(?:(?!</div>).){0,200}</div>\s*)?'
        r'<div[^>]*class="[^"]*(?:my-5|rounded-xl|border-slate-200)[^"]*"[^>]*>\s*'
        r'<div[^>]*class="[^"]*(?:px-3\.5|bg-slate-100/90)[^"]*"', 
        html_text, 
        re.DOTALL
    ):
        return "Phát hiện khối code bị lồng khung kép (nested double-wrapped code containers). Vui lòng unwrap khung ngoài và chỉ giữ lại khung macOS bên trong."

    # Check for dummy placeholder code cards inside the visualizer
    if "Mã nguồn thi hành" in html_text or "Màn hình Console" in html_text or "Màn hình in kết quả" in html_text:
        # Only trigger if the label is wrapped in a <pre><code> block or a macOS title span
        if re.search(r'<pre[^>]*>\s*<code[^>]*>[^<]*(?:Mã nguồn thi hành|Màn hình Console|Màn hình in kết quả)', html_text) or \
           re.search(r'<span[^>]*class="[^"]*font-semibold[^"]*"[^>]*>(?:Mã nguồn thi hành|Màn hình Console|Màn hình in kết quả)</span>', html_text):
            return "Phát hiện nhãn mô tả của Visualizer (Mã nguồn thi hành / Màn hình Console) đang bị biến thành hộp code macOS giả. Vui lòng sử dụng thẻ div thông thường và không bọc chúng bằng thẻ pre/code."

    # Check for wrong button colors (like bg-sky-600 or bg-blue-600) in visualizer
    if "bg-sky-600" in html_text or "bg-blue-600" in html_text or "bg-sky-500" in html_text or "bg-blue-500" in html_text:
        return "Phát hiện nút bấm trong phần mô phỏng (Visualizer) sử dụng class màu không đúng tông Rikkei Red (ví dụ: bg-sky-600, bg-blue-600). Hãy dùng màu Rikkei Red bg-[#be111c] cho nút bấm chính và bg-slate-200 cho các nút phụ."

    # Check for double class attributes in any HTML tag
    if re.search(r'class="[^"]*"\s+class="[^"]*"', html_text):
        return "Phát hiện lỗi cú pháp HTML: một thẻ chứa thuộc tính class kép (double class attributes class=... class=...)."
        
    # Check for SVG overlapping text in middle column
    if "<svg" in html_text:
        svg_matches = re.findall(r'<svg\b[^>]*>(.*?)</svg>', html_text, re.DOTALL)
        for svg_content in svg_matches:
            if "Tối ưu" in svg_content or "Tự động" in svg_content:
                if 'text-anchor="middle"' not in svg_content:
                    return (
                        "Phát hiện hình ảnh so sánh SVG có văn bản ở giữa cột (Tối ưu mã nguồn, Tự động hóa) bị lệch tọa độ hoặc thiếu thuộc tính text-anchor=\"middle\". "
                        "Yêu cầu đặt text-anchor=\"middle\" tại tọa độ x=\"400\" để tránh chồng chéo lên các hộp mã nguồn."
                    )

    return ""

def _ux_review_criteria(tech_stack: str, *, is_non_code: bool, is_orientation: bool, first_lesson: bool,
                        simulator_optional: bool) -> str:
    """Tiêu chí mô hình soát bài đọc, khớp khối PIPELINE-RULES của skill reading_generator và bộ kiểm KS26.
    Một tiêu chí trái với prompt sinh bài sẽ từ chối bài đúng, và sinh lại không sửa được."""
    if is_orientation:
        structure = f"""        1. Structure of a session declared as Orientation:
           - One lesson with three parts of content spread across the five sections of the page: course overview and roadmap, learning method and prerequisites, demo of the final product. Do not expect a page of three sections.
           - Section 1 has why the course matters and the roadmap; Section 2 has 2.1, 2.2, 2.3 (concepts, learning method, AI-usage policy); Section 3 has 3.1, 3.2, 3.3 (final product and milestones, with tables, timelines or flowcharts); Section 4 has key takeaways and common study mistakes; Section 5 has reference links, possibly a short block "Học cùng AI", and {SELF_TEST_COUNT} self-test questions: all of these are expected.
           - It has NO code, NO sandbox and NO simulator; never ask for them.
           - The roadmap names topics of later sessions: that is its purpose, not a digression and not a scope breach."""
    else:
        if is_non_code:
            code_rules = """           - Non-code subject: NO programming code and NO simulator. Never ask for code or a simulator. Content is shown with Mermaid or UML diagrams, tables and scenarios (Gherkin, user stories); a Gherkin block is not programming code."""
        else:
            simulator = (
                "The simulator is optional for this lesson: reject neither its presence nor its absence."
                if simulator_optional else
                "Reject a missing simulator only when the lesson teaches executable code."
            )
            code_rules = f"""           - Section 2 has a static code card in each of 2.1, 2.2 and 2.3, each adding one increment on the same scenario; never ask for a sandbox in Section 2 (one already there is not a fault).
           - Runnable code belongs only to Section 3: at most {MAX_SANDBOXES} runnable sandboxes on the page, one code block per example. Code of a technology that does not run in the browser stays static.
           - The page has at most {MAX_SIMULATORS} step-by-step simulator (2.4, or the end of Section 3) with the code lines, the variable state, a log and controls to step and reset. {simulator} Never ask for sliders, input fields or other controls."""
        wrong_code = (
            " The deliberately wrong code of a mistake is shown on purpose: do not reject it as an error."
            if not is_non_code else ""
        )
        orientation_block = (
            """
           - First lesson of the course: a separate block "Định hướng môn học" with three parts stands before Section 1. It has no code and no lesson scenario, and it names topics of later sessions: that is not a digression and not a scope breach."""
            if first_lesson else ""
        )
        structure = f"""        1. Structure:
           - Five sections: problem, syntax and mechanism, practical examples, summary and common mistakes, references and self-test.{orientation_block}
{code_rules}
           - Section 3 has three examples 3.1, 3.2, 3.3, each with the sentence "Áp dụng mục 2.x" and a requirement box.
           - Section 4 has key takeaways, a decision table and 1 or 2 common mistakes, each with the four labels Tình huống, Chạy thử, Vì sao, Cách sửa. Never ask for more mistakes or for good-versus-bad code pairs.{wrong_code}
           - Section 5 has reference links, one short block "Học cùng AI" (not a digression, not a stack mismatch) and exactly {SELF_TEST_COUNT} self-test questions."""

    scenario = "" if is_orientation else """
           - Section 1 is concise: at most 4 short paragraphs and one image with a caption. Reject if it is long-winded or academic.
           - One real-world scenario runs through Sections 1 to 4 and the self-test."""
    return f"""
        IMPORTANT CRITERIA TO INSPECT (word count, reading time and block counts are already checked by a program: do not count them again, and never ask for longer content or extra blocks):
{structure}
        2. Lesson focus:
           - Reading content MUST follow the lesson title and PM Lesson Details above, with no digression into other lessons.
        3. Technology stack and knowledge scope (CRITICAL):
           - Cross-check strictly with Target Technology Stack: "{tech_stack}". Any technology confusion or stack mismatch MUST BE REJECTED.
           - Reject code, data structures, libraries or concepts that go beyond PM Lesson Details and Previous Lessons Info, for example a List in an introductory `for` loop lesson before List is taught. State it in the feedback: "REJECTED: Vượt phạm vi kiến thức - Sử dụng cấu trúc dữ liệu / kiến thức chưa học (List/Dict/Method...) trong bài học này."
           - One closing sentence that only names a later session is allowed.
        4. Presentation:
           - Light page, balanced and pedagogical layout. Reject dark section or card backgrounds; dark code cards and a dark console are allowed.
           - Reject unfinished work that is visible in the page: a placeholder in the text or in a page script (such as `// todo`), or the script of a simulator that is missing or cut off. Do not judge JavaScript logic.
        5. Scenario and language:{scenario}
           - Clear, practical, plain developer Vietnamese. Reject dry academic jargon, unverified formulas or hyperbolic fluff ("khám phá", "vô cùng", "bậc nhất", "tuyệt vời").

        If the content fails any of these criteria, you MUST reject it! Reject for nothing else, except a known recurring defect listed below (if any).

        Response MUST be a valid JSON matching this schema:
        {{
            "status": "APPROVED" or "REJECTED",
            "feedback": "Detailed feedback in Vietnamese highlighting the exact reason (e.g. stack mismatch, digression, unscientific layout, etc.) to help the creator fix it."
        }}
        Return only raw JSON. Do not wrap in markdown code blocks.
"""


def html_ux_reviewer(state: AgentState) -> Dict[str, Any]:
    """
    Pedagogical & UX Reviewer:
    Vets HTML formatting, responsiveness, and page-load time.
    Only rejects Session 02 on the first attempt due to actual high cognitive load (verbose theory).
    """
    session_id = state.get("session_id", "Session 01")
    lesson_id = state.get("lesson_id", "")
    html_content = state.get("html_content", "")
    
    print(f"\n[Pedagogical_UX_Reviewer] Evaluating {session_id} HTML layout...")
    
    from core.state import require_tech_stack
    tech_stack = require_tech_stack(state, "html_ux_reviewer")
    
    # 1. Programmatic Master Resource Validator (HTML DOM, JS Linter, 5-Step Walkthrough)
    from core.session_types import is_orientation_lesson

    _ssot = state.get("core_ssot") or {}
    _lesson_title = state.get("lesson_title") or _ssot.get("session_title", "")
    _lesson_details = _ssot.get("lesson_details", "") or state.get("lesson_details", "")
    _session_kind = state.get("session_kind") or state.get("lesson_type", "")
    _is_first = bool(state.get("is_first_lesson"))
    from core.course_nature import course_name_of_state, non_code_of_state

    _course_name = course_name_of_state(state)
    is_non_code = non_code_of_state({"technology_stack": tech_stack, **state}, _lesson_title)
    # Cùng nguồn quyết định với bộ sinh bài đọc và validator chạy sau. Trước đây chỉ truyền
    # lesson_type = session_kind ("THEORY") nên bài định hướng bị chấm như bài lập trình
    # (5 section, khối mã, giới hạn số từ) trong vòng thử lại.
    _is_orientation = is_orientation_lesson(_lesson_title, _lesson_details, _session_kind, _is_first)
    is_valid_master, master_errs = validate_resource(
        "READING",
        html_content,
        {
            "tech_stack": tech_stack,
            "enforce_word_budget": True,
            "enforce_code_style": True,
            "lesson_title": _lesson_title,
            "lesson_details": _lesson_details,
            "lesson_type": _session_kind,
            "course_name": _course_name,
            "is_first_lesson": _is_first,
            "is_orientation": _is_orientation,
            "is_non_code": is_non_code,
        },
    )
    if not is_valid_master:
        shown = select_feedback_errors(master_errs)
        master_fb = f"Lỗi kiểm định lập trình tự động (Master Validator Error): {'; '.join(shown)}"
        print(f"  - Result: REJECTED (Master Validator check failed). Feedback: '{master_fb}'")
        return {"status": "REJECTED", "feedback": master_fb}

    # 1.1 Structural completeness check (Table & Code Containers)
    struct_feedback = check_structural_completeness(html_content, tech_stack=tech_stack, is_non_code=is_non_code)
    if struct_feedback:
        print(f"  - Result: REJECTED (Structural Completeness check failed). Feedback: '{struct_feedback}'")
        return {"status": "REJECTED", "feedback": struct_feedback}

    # 2. Programmatic unaccented Vietnamese check
    unaccented_feedback = check_unaccented_vietnamese(html_content)
    if unaccented_feedback:
        print(f"  - Result: REJECTED (Unaccented Vietnamese check failed). Feedback: '{unaccented_feedback}'")
        return {"status": "REJECTED", "feedback": unaccented_feedback}

    # 2. Programmatic emoji check
    emoji_feedback = check_forbidden_emojis(html_content)
    if emoji_feedback:
        print(f"  - Result: REJECTED (Emoji Prohibition check failed). Feedback: '{emoji_feedback}'")
        return {"status": "REJECTED", "feedback": emoji_feedback}

    import re
    # Strip HTML tags, CSS and JS for strict textual knowledge checks
    def visible_text(page: str) -> str:
        page = re.sub(r'<style[^>]*>.*?</style>', ' ', page, flags=re.DOTALL | re.IGNORECASE)
        page = re.sub(r'<script[^>]*>.*?</script>', ' ', page, flags=re.DOTALL | re.IGNORECASE)
        return re.sub(r'<[^>]+>', ' ', page)

    # Khối định hướng của lesson đầu môn nêu chủ đề của các buổi sau theo đúng thiết kế.
    from core.scope_gate import without_orientation_block
    text_for_scope = visible_text(without_orientation_block(html_content, state))

    # 2. Programmatic Knowledge Scope Boundary Check
    scope_feedback = check_knowledge_scope_violations(text_for_scope, session_id, state=state)
    if scope_feedback:
        print(f"  - Result: REJECTED (Knowledge Scope Check Failed). Feedback: '{scope_feedback}'")
        return {"status": "REJECTED", "feedback": scope_feedback}

    # 3. Programmatic stack isolation & dynamic forbidden scope check
    forbidden_scope = state.get("forbidden_scope") if state else None
    forbidden_feedback = (check_forbidden_keywords(text_for_scope, tech_stack, forbidden_scope)
                          or check_forbidden_keywords(visible_text(html_content), tech_stack))
    if forbidden_feedback:
        print(f"  - Result: REJECTED (Programmatic Stack Isolation check failed). Feedback: '{forbidden_feedback}'")
        return {"status": "REJECTED", "feedback": forbidden_feedback}

    # 4. Programmatic Non-Code Subject Zero-Code Check
    pm_lesson_details = state.get("core_ssot", {})
    lesson_title = str(state.get("lesson_title", "") or pm_lesson_details.get("session_title", ""))

    if is_non_code:
        has_python_code = bool(
            re.search(r'\bdef\s+[a-zA-Z_]\w*\s*\(', html_content) or
            re.search(r'class="language-python"', html_content) or
            "pyodide-editor" in html_content or
            re.search(r'\bimport\s+(?:math|sys|os|json|requests|numpy|pandas)\b', html_content)
        )
        if has_python_code:
            code_reject_msg = (
                "Nội dung bài học vi phạm quy chuẩn nghiêm ngặt: Môn học thuộc khối Phân tích thiết kế / Agile Scrum "
                "là môn lý thuyết/quy trình, TUYỆT ĐỐI CẤM chứa mã nguồn code Python (def, return, pyodide-editor). "
                "Yêu cầu 100% sử dụng sơ đồ Mermaid/UML, bảng quy tắc, hoặc kịch bản đặc tả nghiệp vụ thay vì code lập trình!"
            )
            print(f"  - Result: REJECTED (Non-Code Subject Violation). Feedback: '{code_reject_msg}'")
            return {"status": "REJECTED", "feedback": code_reject_msg}
        
    import os
    gemini_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    openai_key = os.getenv("OPENAI_API_KEY") or os.getenv("LLM_API_KEY")
    
    # Fail fast when offline
    if not (gemini_key or openai_key):
        raise RuntimeError("ERROR: API key for LLM is missing. Pedagogical UX Reviewer requires an active LLM.")

    previous_rejects = [log for log in state.get("review_logs", []) if log["source"] == "UX_Reviewer"]
    attempt_num = len(previous_rejects) + 1
    
    # Try LLM-based review first
    if gemini_key or openai_key:
        agent_prompt = get_agent_prompt("Pedagogical_UX_Reviewer")
        system_prompt = f"{agent_prompt.get('Persona', '')}\n{agent_prompt.get('Task', '')}"
        
        prev_lessons = state.get("previous_lessons", [])
        
        t_lower = lesson_title.lower()
        # Tiêu đề kiểu giới thiệu, cài đặt: bộ sinh vẫn có thể vẽ mô phỏng, nên có hay không đều được.
        simulator_optional = has_any_term(t_lower, [
            "giới thiệu", "cài đặt", "môi trường", "ide", "tổng quan", "khái niệm cơ bản", "lý thuyết", "bản chất", "tìm hiểu", "khái quát",
            "lộ trình", "phương pháp", "hướng dẫn", "chuẩn bị", "tài liệu", "đánh giá", "roadmap", "method", "methodology", "study plan",
            "kế hoạch", "milestone", "milestones", "kỹ năng", "tự học"
        ]) or not lesson_id

        _prompt_header = (
            f"        Review the following HTML reading content for Session: {session_id}, Lesson: {lesson_id}.\n"
            f"        Attempt Number: {attempt_num}\n"
            f"        Target Technology Stack: {tech_stack}\n"
            f"        Is Non-Code Subject (Pure diagrams and process modeling): {is_non_code}\n"
            f"        \n"
            f"        PM Lesson Details: {json.dumps(pm_lesson_details, ensure_ascii=False)}\n"
            f"        Previous Lessons Info: {json.dumps(prev_lessons, ensure_ascii=False)}\n"
            f"        \n"
            f"        HTML Content:\n"
        )
        _prompt_footer = _ux_review_criteria(
            tech_stack, is_non_code=is_non_code, is_orientation=_is_orientation, first_lesson=_is_first,
            simulator_optional=simulator_optional,
        )
        user_prompt = _prompt_header + html_content + _prompt_footer
        _memory = memory_prompt_block(state)
        if _memory:
            user_prompt += "\nKnown recurring defects from past runs (reject if present):" + _memory

        
        response_text = call_llm(
            system_prompt,
            user_prompt,
            json_mode=True,
            agent_name="UX_Reviewer",
            session_id=session_id,
            lesson_id=lesson_id
        )
        if response_text:
            try:
                cleaned = response_text.strip()
                if cleaned.startswith("```json"):
                    cleaned = cleaned[7:]
                if cleaned.endswith("```"):
                    cleaned = cleaned[:-3]
                cleaned = cleaned.strip()
                
                result = json.loads(cleaned)
                print("  - UX Reviewer successfully invoked LLM dynamically.")
                return _normalize_review(result, "UX_Reviewer")
            except Exception as e:
                print(f"  [LLM Error] Failed to parse UX review JSON: {e}. Falling back to default rules.")
                
    # Không đọc được phán quyết của LLM: từ chối thay vì tự duyệt.
    return _unreadable_review("UX_Reviewer")

def academic_reviewer(state: AgentState) -> Dict[str, Any]:
    """
    Academic Reviewer:
    Vets pedagogical and technical accuracy against the SSOT.
    Rejects Session 02 on the first attempt to flag sync/async errors.
    """
    session_id = state.get("session_id", "Session 01")
    lesson_id = state.get("lesson_id", "")
    slide_markdown = state.get("slide_markdown", "")
    core_ssot = state.get("core_ssot", {})
    
    print(f"\n[Academic_Reviewer] Checking academic correctness for {session_id}...")
    
    from core.state import require_tech_stack
    tech_stack = require_tech_stack(state, "academic_reviewer")
    
    # 1. Programmatic emoji check
    emoji_feedback = check_forbidden_emojis(slide_markdown)
    if emoji_feedback:
        print(f"  - Result: REJECTED (Emoji Prohibition check failed). Feedback: '{emoji_feedback}'")
        return {
            "status": "REJECTED",
            "score": 1,
            "feedback": emoji_feedback,
            "critical_errors": ["Emoji prohibition violation"]
        }

    # 2. Programmatic Knowledge Scope Boundary Check
    scope_feedback = check_knowledge_scope_violations(slide_markdown, session_id, state=state)
    if scope_feedback:
        print(f"  - Result: REJECTED (Knowledge Scope Check Failed). Feedback: '{scope_feedback}'")
        return {
            "status": "REJECTED",
            "score": 1,
            "feedback": scope_feedback,
            "critical_errors": ["Knowledge scope boundary violation"]
        }

    # 3. Programmatic stack isolation & dynamic forbidden scope check
    forbidden_scope = state.get("forbidden_scope") if state else None
    forbidden_feedback = check_forbidden_keywords(slide_markdown, tech_stack, forbidden_scope)
    if forbidden_feedback:
        print(f"  - Result: REJECTED (Programmatic Stack Isolation check failed). Feedback: '{forbidden_feedback}'")
        return {
            "status": "REJECTED",
            "score": 1,
            "feedback": forbidden_feedback,
            "critical_errors": ["Technology stack isolation violation"]
        }
        
    import os
    gemini_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    openai_key = os.getenv("OPENAI_API_KEY") or os.getenv("LLM_API_KEY")
    
    # Fail fast when offline
    if not (gemini_key or openai_key):
        raise RuntimeError("ERROR: API key for LLM is missing. Academic Reviewer requires an active LLM.")

    previous_rejects = [log for log in state.get("review_logs", []) if log["source"] == "Academic_Reviewer"]
    attempt_num = len(previous_rejects) + 1
    
    # Try LLM-based review first
    if gemini_key or openai_key:
        agent_prompt = get_agent_prompt("Academic_Reviewer")
        system_prompt = f"{agent_prompt.get('Persona', '')}\n{agent_prompt.get('Task', '')}"
        
        prev_lessons = state.get("previous_lessons", [])
        user_prompt = f"""
        Review the following slide Markdown content against the SSOT knowledge base.
        Attempt Number: {attempt_num}
        Target Technology Stack: {tech_stack}
        
        SSOT Knowledge Base:
        {json.dumps(core_ssot, ensure_ascii=False)}
        
        Previous Lessons Info: {json.dumps(prev_lessons, ensure_ascii=False)}
        
        Slide Markdown/HTML:
        {slide_markdown}
        
        IMPORTANT RULES TO INSPECT:
        1. Lesson Focus & No Digression:
           - Slide Markdown/HTML MUST adhere strictly to session outcomes and SSOT definitions. FORBIDDEN to digress or write about other lessons or unrequested topics.
        2. Technology Stack, Scope Isolation & Knowledge Prerequisite flow:
           - Strictly cross-check against Target Technology Stack: "{tech_stack}".
           - ANY technology confusion, stack mismatch, or alien library imports MUST BE REJECTED.
           - Ensure the slides do not introduce advanced concepts, external libraries, or complex syntax exceeding the SSOT or Previous Lessons Info. If unlearned, out-of-scope, or overly complex concepts/code snippets appear, REJECT immediately to avoid cognitive overload.
        3. Scientific Layout & Presentation Standards:
           - Markdown/HTML slides must be concise, scannable, cleanly structured, and avoid overly long text blocks.
        4. Academic Accuracy:
           - Verify technical terminology accuracy with zero hallucinations.
           
        If the content fails any of these criteria, or if there is a severe mismatch/hallucination, reject it!
        
        Response MUST be a valid JSON matching this schema:
        {{
            "status": "APPROVED" or "REJECTED",
            "score": 1-10,
            "feedback": "Detailed feedback in Vietnamese highlighting the exact reason (e.g. stack mismatch, digression, unscientific layout, etc.) to help the creator fix it.",
            "critical_errors": ["Error 1", "Error 2"]
        }}
        Return only raw JSON. Do not wrap in markdown code blocks.
        """
        
        response_text = call_llm(
            system_prompt,
            user_prompt,
            json_mode=True,
            agent_name="Academic_Reviewer",
            session_id=session_id,
            lesson_id=lesson_id
        )
        if response_text:
            try:
                cleaned = response_text.strip()
                if cleaned.startswith("```json"):
                    cleaned = cleaned[7:]
                if cleaned.endswith("```"):
                    cleaned = cleaned[:-3]
                cleaned = cleaned.strip()
                
                result = json.loads(cleaned)
                print("  - Academic Reviewer successfully invoked LLM dynamically.")
                return _normalize_review(result, "Academic_Reviewer")
            except Exception as e:
                print(f"  [LLM Error] Failed to parse Academic review JSON: {e}. Falling back to default rules.")
                
    return _unreadable_review("Academic_Reviewer")

def sandbox_testing_agent(state: AgentState) -> Dict[str, Any]:
    """
    Sandbox Testing Agent:
    Validates code snippets and quiz answer indices in an isolated environment.
    Runs the code snippet in a Docker container or local subprocess sandbox.
    Rejects Session 02 on the first attempt due to a wrong index key for the postgresql answer.
    """
    session_id = state.get("session_id", "Session 01")
    lesson_id = state.get("lesson_id", "")
    quiz_json = state.get("quiz_json", {})
    html_content = state.get("html_content", "")
    
    print(f"\n[Sandbox_Testing_Agent] Validating sandbox execution for {session_id}...")
    
    import os
    gemini_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    openai_key = os.getenv("OPENAI_API_KEY") or os.getenv("LLM_API_KEY")
    
    # 1. Run actual code sandbox check on the HTML code block if present
    import re
    from core.sandbox import execute_code_safely
    
    # Extract code between code block tags (capturing language)
    # Chỉ lấy khối thuộc ngôn ngữ có bộ chạy: sandbox chạy mọi ngôn ngữ lạ như Python, nên khối plaintext của môn không có
    # mã (hoặc khối kết quả) từng làm quiz bị từ chối cả ba lần.
    from core.sandbox.polyglot_runner import _RUNNERS, normalize_language
    from core.tech_language import is_script_framework_only

    code_blocks = list(re.finditer(r'<code[^>]*class="[^"]*language-([a-zA-Z0-9_\-]+)[^"]*"[^>]*>(.*?)</code>', html_content, re.DOTALL))
    # Mã của React, Node... cần dự án riêng: chạy như JavaScript rời thì luôn hỏng, nên báo là chưa chạy thử thay vì từ chối quiz.
    needs_project = ("javascript", "typescript") if is_script_framework_only(str(state.get("technology_stack") or "")) else ()
    code_match = next((m for m in code_blocks if normalize_language(m.group(1)) in _RUNNERS
                       and normalize_language(m.group(1)) not in needs_project), None)
    code = ""
    if code_match:
        # Decode HTML entities
        code = code_match.group(2).replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&").replace("&quot;", '"').replace("&#x27;", "'")
    # Determine if there's actual code logic (at least some minimum length/content)
    will_run = len(code.strip()) > 10 and bool(gemini_key or openai_key)

    # Khối kết quả và nội dung chữ không phải mã; mã của công nghệ chưa có bộ tô màu mang nhãn plaintext kèm data-code.
    # Chỉ code_match được chạy thử (nếu đủ dài): mọi khối mã còn lại phải được nói ra, không để hiểu nhầm là đã kiểm.
    no_runner, not_run = [], []
    for block in code_blocks:
        if block is code_match and will_run:
            continue
        language = block.group(1).lower()
        if language in ("plaintext", "text", "txt", "output"):
            if 'data-code="1"' not in block.group(0).split(">", 1)[0]:
                continue
            language = str(state.get("technology_stack", "")) or language
        (not_run if normalize_language(language) in _RUNNERS else no_runner).append(language)
    unchecked = []
    if no_runner:
        unchecked.append(f"không có bộ chạy cho {', '.join(dict.fromkeys(no_runner))}")
    if not_run:
        unchecked.append(f"{len(not_run)} khối chưa được chạy thử ({', '.join(dict.fromkeys(not_run))})")
    if unchecked:
        ran = int(will_run)
        print(f"  [Sandbox] Kiểm chạy mã bị bỏ qua, chưa được tính là đạt. Chỉ {ran}/{ran + len(no_runner) + len(not_run)} "
              f"khối mã được chạy thử: {'; '.join(unchecked)}.")
    if code_match:
        detected_lang = code_match.group(1).lower().strip()
        if will_run:
            print(f"  [Sandbox] Found code block ({detected_lang}). Running compilation and execution check...")
            sandbox_result = execute_code_safely(code, language=detected_lang)
            if sandbox_result["status"] == "FAILED":
                feedback = f"Mã nguồn ({detected_lang}) chạy thử thất bại trên Sandbox thực tế ({sandbox_result['engine']}):\n{sandbox_result['error']}"
                print(f"  - Result: REJECTED. Real sandbox failed: {sandbox_result['error'][:100]}...")
                return {
                    "status": "REJECTED",
                    "feedback": feedback
                }
            else:
                print(f"  - Result: Sandbox execution PASSED (Engine: {sandbox_result['engine']}, Language: {detected_lang})")
        else:
            print(f"  - Result: Sandbox execution SKIPPED (not enough actual code or offline fallback template)")

    from core.state import require_tech_stack
    tech_stack = require_tech_stack(state, "sandbox_testing_agent")
    
    # 1. Programmatic stack isolation & dynamic forbidden scope check first!
    forbidden_scope = state.get("forbidden_scope") if state else None
    # Quét VĂN BẢN hiển thị, không quét HTML thô: thuộc tính class="..." và mã JS của trang
    # (this, class...) khiến mọi bài của môn cấm "class"/"this" bị từ chối oan (đã gặp thật).
    # Khối định hướng của lesson đầu môn nêu chủ đề các buổi sau theo thiết kế (html_ux_reviewer cũng bỏ qua).
    from core.scope_gate import _strip_markup, without_orientation_block

    forbidden_feedback = check_forbidden_keywords(
        _strip_markup(without_orientation_block(html_content, state)) + " " + json.dumps(quiz_json, ensure_ascii=False),
        tech_stack, forbidden_scope
    )
    if forbidden_feedback:
        print(f"  - Result: REJECTED (Programmatic Stack Isolation check failed). Feedback: '{forbidden_feedback}'")
        return {"status": "REJECTED", "feedback": forbidden_feedback}

    # 1.1 Programmatic Quiz Referral Violations Audit
    from core.quiz_engine import check_quiz_referral_violations
    ref_violations = check_quiz_referral_violations(json.dumps(quiz_json, ensure_ascii=False))
    if ref_violations:
        ref_feedback = f"Quiz JSON contains forbidden intermediate context referral terms ({', '.join(ref_violations)}). Re-formulate questions, options, and explanations 100% objectively."
        print(f"  - Result: REJECTED (Quiz Referral Audit failed). Feedback: '{ref_feedback}'")
        return {"status": "REJECTED", "feedback": ref_feedback}

    # Fail fast when offline
    if not (gemini_key or openai_key):
        raise RuntimeError("ERROR: API key for LLM is missing. Sandbox Testing Agent requires an active LLM.")

    previous_rejects = [log for log in state.get("review_logs", []) if log["source"] == "Sandbox_Agent"]
    attempt_num = len(previous_rejects) + 1
    
    # Try LLM-based review first
    if gemini_key or openai_key:
        agent_prompt = get_agent_prompt("Sandbox_Testing_Agent")
        system_prompt = f"{agent_prompt.get('Persona', '')}\n{agent_prompt.get('Task', '')}"
        user_prompt = f"""
        Review the following Quiz JSON object. Verify the correct option index maps to the correct answer option.
        Attempt Number: {attempt_num}
        
        Quiz JSON:
        {json.dumps(quiz_json, ensure_ascii=False)}
        
        Verify the technology facts in each question match the target technology stack.
        
        Response MUST be a valid JSON matching this schema:
        {{
            "status": "APPROVED" or "REJECTED",
            "feedback": "Detailed feedback in Vietnamese"
        }}
        Return only raw JSON. Do not wrap in markdown code blocks.
        """
        
        response_text = call_llm(
            system_prompt,
            user_prompt,
            json_mode=True,
            agent_name="Sandbox_Agent",
            session_id=session_id,
            lesson_id=lesson_id
        )
        if response_text:
            try:
                cleaned = response_text.strip()
                if cleaned.startswith("```json"):
                    cleaned = cleaned[7:]
                if cleaned.endswith("```"):
                    cleaned = cleaned[:-3]
                cleaned = cleaned.strip()
                
                result = json.loads(cleaned)
                print("  - Sandbox Agent successfully invoked LLM dynamically.")
                return _normalize_review(result, "Sandbox_Agent")
            except Exception as e:
                print(f"  [LLM Error] Failed to parse Sandbox review JSON: {e}. Falling back to default rules.")
                
    print("  - Sandbox Agent không đọc được phán quyết: từ chối thay vì tự duyệt.")
    return _unreadable_review("Sandbox_Agent")


def pm_reviewer_agent(pm_input: str, tech_stack: str) -> str:
    """
    PM Reviewer Agent:
    Reviews the PM input (the curriculum program) for logical flow, prerequisite progression,
    and adequate detail before the generation pipeline starts.
    Outputs a Markdown report.
    """
    print(f"\n[PM_Reviewer_Agent] Đang phân tích chuyên sâu file chương trình PM (PM input)...")
    import os
    gemini_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    openai_key = os.getenv("OPENAI_API_KEY") or os.getenv("LLM_API_KEY")
    
    if not (gemini_key or openai_key):
        raise RuntimeError("ERROR: API key for LLM is missing. PM Reviewer Agent requires an active LLM.")

    system_prompt = (
        "You are a Chief Learning Officer (CLO) and Principal Software Architect at a leading EdTech enterprise. "
        "Your mission is to perform a rigorous audit of the incoming Curriculum PM Input. If the curriculum is shallow, "
        "lacks logical cohesion, or violates pedagogical principles, the automated material generation pipeline will fail. "
        "Act as an unyielding, high-standard gatekeeper."
    )
    user_prompt = f"""
    Review the following curriculum syllabus framework (PM Input) for technology stack: {tech_stack}.
    
    Curriculum framework (PM Input):
    {pm_input}
    
    PERFORM A RIGOROUS AUDIT ACCORDING TO THE FOLLOWING PEDAGOGICAL CRITERIA. Output a detailed audit report in Markdown format requesting revisions from the Project Manager (PM) if necessary:
    
    1. Granularity & Resolution Audit:
       - Are the Lessons decomposed deeply enough? Vague/shallow lesson titles (e.g. "Learn about API") are UNACCEPTABLE.
       - Does each lesson clearly define measurable 'Expected Outcomes'? The resolution must be detailed enough to guide the downstream AI generator.
       - SPECIAL NOTE: For sessions designated as "Hackathon", "Project", "Mini Project", "Capstone", "General Practice", or "Lab Exam", skip the granularity check and DO NOT flag missing lessons (these sessions are student-driven coding sessions without generated lesson materials).
       
    2. Cognitive Flow & Cognitive Load Balancing:
       - Does lesson difficulty progress smoothly?
       - Does any single session cram too many complex concepts, risking student cognitive overload?
       
    3. Prerequisite Progression & Dependency Graphs (CRITICAL CRITERIA):
       - Prerequisite logic check: Does Lesson N build logically on concepts taught in Lesson N-1?
       - Are there any knowledge leaps (e.g., asking students to implement route middleware before teaching HTTP request-response basics)?
       
    4. Session Constraints for Practice Labs & Project Sessions:
       - Any session with a title containing 'practice', 'thực hành', 'project', 'mini project', or 'dự án' MUST NOT contain any child Lessons. The entire session is dedicated to hands-on exercises, SRS documents, and entry tests. If child lessons are found, raise a Critical Issue requesting their deletion.
       
    MANDATORY OUTPUT FORMAT: Return the audit evaluation report strictly in Markdown (.md) matching this template (in Vietnamese so Project Managers can read it):
    
    # 📑 BÁO CÁO THẨM ĐỊNH CHƯƠNG TRÌNH HỌC (PM REVIEW)
    **Công nghệ mục tiêu:** `{tech_stack}`
    
    ## 1. 📊 Tổng Quan & Điểm Đánh Giá
    - **Điểm sẵn sàng (Readiness Score):** [Score from 1-10]
    - **Nhận định chung:** [2-3 sentence summary of current curriculum quality]
    
    ## 2. 🧠 Phân Tích Dòng Chảy Nhận Thức & Kế Thừa
    - **Điểm sáng:** [Highlight well-structured lesson sequences]
    - **Lỗ hổng "Nhảy cóc" (Missing Prerequisites):** [Detailed analysis of missing prerequisites or logical gaps]
    
    ## 3. ⚠️ Các Điểm Yếu Cần Khắc Phục Khẩn Cấp (Critical Issues)
    - [Lesson number, Title, and exact issue description]
    - [Pedagogical consequence of this issue]
    
    ## 4. 🛠 Đề Xuất Chỉnh Sửa Cụ Thể Gửi PM
    - **Yêu cầu 1:** [Specific action item for Lesson X]
    - **Yêu cầu 2:** [Specific action item for sequence restructuring]
    
    ## 5. 🛑 Kết Luận (Verdict)
    - **[APPROVED / REJECTED]** (APPROVED only if Readiness Score >= 8/10 and no critical dependency leaps remain).
    """
    
    response_text = call_llm(
        system_prompt,
        user_prompt,
        json_mode=False,
        agent_name="PM_Reviewer_Agent"
    )
    
    return response_text if response_text else "# Báo Cáo Đánh Giá Chương Trình\n\nKhông có phản hồi từ LLM."

def apply_smart_pedagogical_rule_fixes(pm_json: str, tech_stack: str) -> str:
    """
    100% Technology-Agnostic Fallback Synthesizer:
    Dynamically generates expected_outcome, forbidden_scope, and allowed_scope according to Bloom's Taxonomy
    for ANY technology stack (Python, Java, React, Go, Flutter, DevOps, C#, etc.) based purely on
    lesson metadata (title, details, session index) without any hardcoded language-specific strings.
    """
    import json
    from core.utils.json_sanitizer import clean_and_parse_json
    try:
        curriculum = clean_and_parse_json(pm_json)
        if not isinstance(curriculum, list):
            return pm_json
            
        stack_name = tech_stack or "công nghệ khóa học"
        
        for s_idx, session in enumerate(curriculum, 1):
            if not isinstance(session, dict):
                continue
            s_title = session.get("session_title", session.get("title", f"Session {s_idx:02d}"))
            lessons = session.get("lessons", [])
            for l_idx, lesson in enumerate(lessons, 1):
                if not isinstance(lesson, dict):
                    continue
                l_title = lesson.get("lesson_title", lesson.get("title", f"Lesson {l_idx:02d}"))
                details = lesson.get("details", "").strip()
                clean_title = l_title.replace("Lesson", "").replace("Lesson:", "").strip()
                
                # Dynamic Bloom's Taxonomy Outcome Synthesis (Stack-Agnostic)
                if not lesson.get("expected_outcome") or str(lesson.get("expected_outcome")).strip() == "":
                    if details:
                        lesson["expected_outcome"] = f"Hiểu rõ khái niệm và cấu trúc {clean_title} ({details}); vận dụng tự viết và thực thi thành công mã nguồn/sản phẩm thực hành chuẩn kỹ thuật."
                    else:
                        lesson["expected_outcome"] = f"Nắm vững nền tảng & cú pháp {clean_title}; tự triển khai và làm chủ các bài tập thực hành của {stack_name}."
                
                # Dynamic Forbidden Scope Synthesis (Stack-Agnostic)
                if not lesson.get("forbidden_scope") or str(lesson.get("forbidden_scope")).strip() == "":
                    if s_idx <= 2:
                        lesson["forbidden_scope"] = f"CẤM: Kiến thức nâng cao, thư viện ngoài, framework và nội dung của các Session từ Session 03 trở đi."
                    else:
                        lesson["forbidden_scope"] = f"CẤM: Sử dụng kiến thức, hàm hoặc module thuộc phạm vi các Session phía sau (chưa đến buổi học)."
                    
                # Dynamic Allowed Scope Synthesis (Stack-Agnostic)
                if not lesson.get("allowed_scope") or str(lesson.get("allowed_scope")).strip() == "":
                    if s_idx == 1:
                        lesson["allowed_scope"] = "ĐÃ HỌC: Chưa có (Buổi mở đầu)."
                    else:
                        lesson["allowed_scope"] = f"ĐÃ HỌC: Công cụ & kiến thức đã tích lũy từ Session 01 đến Session {s_idx-1:02d}."
                    
        return json.dumps(curriculum, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"  [Smart Rule Fixer Warning] {e}")
        return pm_json

def pm_updater_agent(pm_json: str, review_report: str, tech_stack: str) -> str:
    """
    PM Updater Agent:
    Takes the original PM curriculum JSON and the AI review report,
    and returns an updated curriculum JSON containing the requested fixes in 10-column standard.
    Falls back to algorithmic smart rule fixer if LLM call is offline/empty.
    """
    print(f"\n[PM_Updater_Agent] Đang tự động cập nhật chương trình PM 10 cột dựa trên báo cáo...")
    
    system_prompt = (
        "You are a Lead Curriculum Updater Agent specializing in maintaining standard curriculum structure. "
        "Your task is to take the JSON curriculum syllabus of a course and an AI audit review report. "
        "Apply all corrections recommended in the review report to generate a fully updated curriculum JSON "
        "containing complete, measurable 'expected_outcome' fields for all lessons."
    )
    
    user_prompt = f"""
    Target Technology Stack: {tech_stack}
    
    Pedagogical Review Report:
    {review_report}
    
    Original PM JSON Curriculum:
    {pm_json}
    
    MANDATORY OUTPUT FORMAT RULES (CRITICAL):
    - Return ONLY a raw JSON array of sessions.
    - DO NOT wrap in markdown code blocks like ```json or include conversational text.
    - Each Session in the array MUST contain exactly these 4 keys:
        + "session_id": "Session 01" (e.g. Session 01, Session 02...)
        + "session_type_vn": "Bài lý thuyết + thực hành" or "Bài thực hành / Lab" or "Bài kiểm tra / Thi"
        + "session_code": "S01", "S02"...
        + "session_title": "Session Title"
    - Each Lesson within the `lessons` list of a Session MUST contain exactly these 6 keys:
        + "lesson_title": "Lesson title/name"
        + "details": "Detailed syllabus content scope for the lesson"
        + "expected_outcome": "Measurable outcome using Bloom's action verbs in Accented Vietnamese (MUST NOT BE EMPTY)"
        + "forbidden_scope": "Forbidden scope/concepts (concepts from future lessons or external frameworks) (MUST NOT BE EMPTY)"
        + "allowed_scope": "Prior taught concepts list (concepts inherited from previous sessions)"
        + "tech_stack": "{tech_stack}"
    - Fully update the target nodes mentioned in the review report (ensure 'expected_outcome' and 'forbidden_scope' are populated).
    """
    
    from core.llm import call_llm
    response_text = call_llm(
        system_prompt,
        user_prompt,
        json_mode=True,
        agent_name="PM_Updater_Agent"
    )
    
    if not response_text or response_text == pm_json:
        print("  [PM_Updater_Agent] LLM phản hồi rỗng hoặc lỗi -> Kích hoạt Smart Pedagogical Rule Fixer...")
        return apply_smart_pedagogical_rule_fixes(pm_json, tech_stack)
        
    try:
        from core.utils.json_sanitizer import clean_and_parse_json
        parsed = clean_and_parse_json(response_text)
        return apply_smart_pedagogical_rule_fixes(json.dumps(parsed, ensure_ascii=False), tech_stack)
    except Exception:
        return apply_smart_pedagogical_rule_fixes(pm_json, tech_stack)

def objective_reviewer_agent(learning_outcomes: dict, pm_input: str, tech_stack: str) -> dict:
    """
    Objective Reviewer Agent:
    Kiểm định chuẩn đầu ra (Learning Outcomes) do Objective Architect tạo ra xem có đạt chuẩn sư phạm không.
    """
    print("\n[Objective_Reviewer_Agent] Đang kiểm định chuẩn đầu ra sư phạm...")
    
    from config.settings import get_agent_prompt
    agent_prompt = get_agent_prompt("Objective_Reviewer_Agent")
    system_prompt = f"{agent_prompt.get('Persona', '')}\n{agent_prompt.get('Task', '')}"
    
    import json
    user_prompt = f"""
    Technology Stack: {tech_stack}
    
    Original PM Input:
    {pm_input}
    
    Learning Outcomes to Audit:
    {json.dumps(learning_outcomes, ensure_ascii=False, indent=2)}
    
    Mandatory Output Contract:
    Return ONLY a valid JSON object matching: {{"status": "APPROVED" | "REJECTED", "score": 1-10, "feedback": "Detailed feedback in Vietnamese if rejected"}}
    """
    
    from core.llm import call_llm
    response_text = call_llm(
        system_prompt,
        user_prompt,
        json_mode=True,
        agent_name="Objective_Reviewer_Agent"
    )
    
    if response_text:
        try:
            return _normalize_review(json.loads(response_text), "Objective_Reviewer_Agent")
        except (ValueError, TypeError):
            pass

    return _unreadable_review("Objective_Reviewer_Agent")
