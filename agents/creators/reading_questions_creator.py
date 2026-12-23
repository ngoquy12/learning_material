import os
import json
from pathlib import Path
import jinja2
from core.course_layout import folder_name
from core.state import AgentState, require_tech_stack
from core.reading_budget import READING_CONTEXT_CHARS
from core.llm import call_llm
from core.utils.text_sanitizer import extract_and_parse_json, strip_markdown_fence
from agents.creators.common_utils import get_lesson_content, get_lesson_dir, log_agent_tokens

from core.prompts import render_prompt
from core.harness.reading_questions_rules import (
    HINT_MAX_BULLETS,
    HINT_MIN_BULLETS,
    QUESTION_COUNT,
    READING_MD_CLASS,
    extract_quotes,
    needs_review_path,
    reading_as_html,
    validate_reading_questions_md,
)
from core.domain_knowledge import get_domain_for_session, format_domain_rules_for_prompt


def _load_reading_html(state: AgentState) -> str:
    """Bài đọc thật: `state["html_content"]` nếu vừa sinh trong lượt chạy, không thì tệp trên đĩa, ưu tiên
    `reading/reading.md` (bản đưa lên LMS) rồi mới tới `reading.html`. Cổng reading_questions đối chiếu cùng nguồn."""
    html_content = state.get("html_content", "")
    if not html_content:
        try:
            lesson_dir = get_lesson_dir(state)
            for name in ("reading.md", "reading.html"):
                reading_file = lesson_dir / folder_name("reading") / name
                if reading_file.exists():
                    html_content = reading_as_html(reading_file)
                    break
        except Exception:
            html_content = ""
    return html_content or ""


def _extract_real_reading_content(state: AgentState) -> tuple:
    """
    Trích xuất TRỰC TIẾP nội dung + code từ file `reading.html` THẬT của lesson này — thay vì dùng
    blueprint trung gian (`master_content`), vốn có thể lệch domain/nội dung so với bài đọc thật đã
    hoàn thiện (đã xác nhận thực tế: blueprint dùng domain khác hẳn reading.html cùng lesson).
    Ưu tiên `state["html_content"]` (nếu đã sinh trong cùng lượt chạy tuần tự), fallback đọc file
    `reading/reading.html` trên đĩa (đã tồn tại từ lần chạy trước). Trả về (plain_text, code_snippets).
    """
    html_content = _load_reading_html(state)

    if not html_content:
        return "", []

    try:
        from bs4 import BeautifulSoup
    except ImportError:
        return "", []

    soup = BeautifulSoup(html_content, "html.parser")
    article = soup.find("article") or soup
    if READING_MD_CLASS in (article.get("class") or []):
        # Bài đọc là reading.md bọc sẵn (reading_as_html): văn bản là chính markdown, mã là các khối ```.
        md_text = article.get_text()
        return md_text.strip(), extract_quotes(md_text)[0]

    # Trích code THẬT trong các sandbox (thuộc tính data-original giữ nguyên bản gốc chưa qua
    # highlight.js) và các block code tĩnh (hljs, không có sandbox) — đây là code sinh viên thực sự
    # nhìn thấy trong bài đọc.
    code_snippets = []
    for code_el in article.find_all("code", attrs={"data-original": True}):
        raw = code_el.get("data-original", "").strip()
        if raw and raw not in code_snippets:
            code_snippets.append(raw)
    for pre_el in article.find_all("pre"):
        code_el = pre_el.find("code")
        if code_el and not code_el.get("data-original"):
            text = code_el.get_text().strip()
            if text and text not in code_snippets:
                code_snippets.append(text)

    for tag in article.find_all(["script", "style"]):
        tag.decompose()
    plain_text = article.get_text(separator="\n", strip=True)

    return plain_text, code_snippets

def _load_system_prompt(
    tech_stack: str,
    session_id: str = "",
    session_title: str = "",
    chosen_domain: str = "",
    forbidden_scope: str = "",
    allowed_scope: str = ""
) -> str:
    """Loads system prompt from Jinja2 template via PromptManager."""
    session_domain_data = get_domain_for_session(session_id, session_title, chosen_domain or "")
    active_domain = chosen_domain or session_domain_data.get("name_vi", "")
    domain_prompt_block = format_domain_rules_for_prompt(session_domain_data) if active_domain else ""
    return render_prompt("reading_questions_system.j2", {
        "tech_stack": tech_stack,
        "chosen_domain": active_domain,
        "domain_prompt_block": domain_prompt_block,
        "forbidden_scope": forbidden_scope,
        "allowed_scope": allowed_scope
    })

def format_reading_questions_to_markdown(data, tech_stack: str = "") -> str:
    """
    Format bộ câu hỏi bài đọc đa trường hợp (Multi-case Code Tracing) theo chuẩn Markdown.
    KHÔNG có section "Tình huống & Mã nguồn kiểm tra" riêng — mỗi câu hỏi tự chứa code/dữ liệu
    liên quan trực tiếp trong nội dung câu hỏi (nếu cần), bám sát đúng bài đọc thật.
    """
    if isinstance(data, dict):
        questions = data.get("questions") or data.get("cases") or []
    elif isinstance(data, list):
        questions = data
    else:
        questions = []

    md_lines = ["# Bộ câu hỏi kiểm tra bài đọc (Reading Comprehension Questions)\n"]

    for idx, q in enumerate(questions, 1):
        if isinstance(q, dict):
            q_text = q.get("question") or q.get("content") or f"Câu hỏi kiểm tra trường hợp {idx}"
            explanation = q.get("explanation") or q.get("answer_guide") or "Phân tích và giải thích chi tiết dựa trên nội dung bài đọc."
        else:
            q_text = str(q)
            explanation = "Phân tích và giải thích chi tiết dựa trên nội dung bài đọc."

        clean_text = q_text.strip()
        heading = f"Câu {idx}: {clean_text}"

        md_lines.append(f"### {heading}")
        exp_lines = explanation.strip().split("\n")
        formatted_exp = "\n> ".join(exp_lines)
        md_lines.append(f"> **Gợi ý trả lời & Định hướng đáp án:**\n> {formatted_exp}\n")
        md_lines.append("---\n")

    return "\n".join(md_lines).strip()

READING_QUESTIONS_MAX_ATTEMPTS = 3
READING_QUESTIONS_COUNT = QUESTION_COUNT
# Số lỗi tối đa gửi lại cho mô hình ở mỗi lần thử (đủ để sửa một lượt, không làm loãng lời nhắc).
MAX_FEEDBACK_ISSUES = 10


def _check_questions_payload(data) -> str:
    """Mô tả lỗi của JSON câu hỏi bài đọc (chuỗi rỗng nếu đạt): đúng 3 câu, mỗi câu có nội dung và lời gợi ý."""
    if not isinstance(data, dict):
        return "Phản hồi không phải JSON hợp lệ có khóa `questions`."
    questions = data.get("questions") or data.get("cases")
    if not isinstance(questions, list) or len(questions) != READING_QUESTIONS_COUNT:
        got = len(questions) if isinstance(questions, list) else 0
        return f"Cần đúng {READING_QUESTIONS_COUNT} câu hỏi trong `questions`, nhận được {got}."
    for i, q in enumerate(questions, 1):
        if not isinstance(q, dict) or not str(q.get("question") or "").strip() or not str(q.get("explanation") or "").strip():
            return f"Câu {i} thiếu `question` hoặc `explanation`."
    return ""


def sync_needs_review_marker(state: AgentState, issues: list) -> None:
    """Còn lỗi: ghi `reading_questions.needs_review.json` cạnh reading_questions.md; hết lỗi: xóa tệp đánh dấu cũ.

    Cùng cơ chế với quiz (`<tên>.needs_review.json`); cổng reading_questions đọc tệp này và báo cảnh báo.
    Không ghi được thì chỉ in cảnh báo, cờ vẫn nằm trong `state["reading_questions_needs_review"]`.
    """
    try:
        lesson_dir = get_lesson_dir(state)
        if not lesson_dir.is_dir():  # bài đọc chưa nằm trên đĩa thì chưa có chỗ đặt tệp đánh dấu
            return
        marker = needs_review_path(lesson_dir / folder_name("reading_questions") / "reading_questions.md")
        if not issues:
            marker.unlink(missing_ok=True)
            return
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.write_text(
            json.dumps({"needs_review": True, "reasons": [str(m) for m in issues]}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except Exception as exc:  # noqa: BLE001 - không để lỗi ghi tệp đánh dấu làm mất bộ câu hỏi vừa sinh
        print(f"  [Reading_Questions_Agent] Không ghi được tệp đánh dấu cần duyệt tay: {exc}")


def reading_questions_creator_agent(state: AgentState) -> AgentState:
    """
    Reading Questions Creator Agent:
    Tạo bộ câu hỏi kiểm tra bài đọc đa trường hợp (Multi-Case Practical Code Tracing Questions)
    neo trực tiếp trên mã nguồn/kịch bản thực tế từ bài đọc (reading.html),
    xuất file Markdown (reading_questions.md) lưu vào state['reading_questions_markdown'].
    """
    session_id = state.get("session_id", "Session 01")
    lesson_id = state.get("lesson_id", "")
    tech_stack = require_tech_stack(state, "reading_questions_creator_agent")

    core_ssot = state.get("core_ssot", {})
    lesson_title = core_ssot.get("session_title") or core_ssot.get("lesson_title") or "Lập trình Ứng dụng Doanh Nghiệp"
    lesson_details = core_ssot.get("lesson_details", "")
    expected_output = core_ssot.get("expected_output", "")

    print(f"\n[Reading_Questions_Agent] Formulating Multi-Case Code Tracing Reading Questions for {session_id} - {lesson_id}: {lesson_title}")

    # Ưu tiên tuyệt đối: trích xuất TRỰC TIẾP từ reading.html THẬT (state["html_content"] hoặc file
    # trên đĩa) — không dùng blueprint trung gian (master_content), vì đã xác nhận thực tế blueprint
    # có thể lệch hẳn domain/nội dung so với bài đọc đã hoàn thiện.
    full_article_context, real_code_snippets = _extract_real_reading_content(state)

    if not full_article_context:
        # Không dùng blueprint thay thế: bộ câu hỏi chỉ có nghĩa khi neo vào mã THẬT của reading.html (xem skill
        # reading_questions_generator). Chưa có bài đọc thì phải sinh bài đọc trước.
        raise RuntimeError(
            f"Không thể sinh câu hỏi bài đọc cho {session_id} - {lesson_id}: chưa có reading.html của bài này "
            f"(không có html_content trong state và không có tệp {folder_name('reading')}/reading.html trên đĩa). "
            "Hãy sinh bài đọc trước rồi mới sinh câu hỏi bài đọc."
        )

    code_snippets_block = "\n\n".join(
        f"--- Code snippet #{i} (nguyên văn từ bài đọc) ---\n{snippet}"
        for i, snippet in enumerate(real_code_snippets[:6], 1)
    ) if real_code_snippets else "Không có code snippet riêng biệt — bài học thiên lý thuyết/khái niệm."

    chosen_domain = state.get("chosen_domain", "")
    forbidden_scope = state.get("forbidden_scope", "")
    allowed_scope = state.get("allowed_scope", "")

    system_prompt = _load_system_prompt(
        tech_stack,
        session_id=session_id,
        session_title=lesson_title,
        chosen_domain=chosen_domain,
        forbidden_scope=forbidden_scope,
        allowed_scope=allowed_scope
    )

    from core.course_nature import non_code_of_state
    is_non_code = non_code_of_state({"technology_stack": tech_stack, **state}, lesson_title)

    if is_non_code:
        schema_questions_block = """[
    {
      "id": 1,
      "question": "Trích nguyên văn một bước quy trình, dòng của bảng đặc tả hoặc thành phần của sơ đồ trong bài đọc rồi hỏi thẳng vai trò hoặc ý nghĩa của nó.",
      "explanation": "- Giải thích vai trò của thành phần đó, bám sát đúng nội dung vừa trích.\\n- Nêu kết quả hoặc kết luận rút ra từ đoạn vừa trích."
    },
    {
      "id": 2,
      "question": "Giữ nguyên phần vừa trích, đổi ĐÚNG MỘT điều kiện hoặc yêu cầu cụ thể trong đó rồi hỏi kết quả hoặc tác động mới.",
      "explanation": "- Phân tích tác động của thay đổi dựa trên đúng nội dung bài đọc.\\n- Nêu kết quả hoặc kết luận rút ra từ đoạn vừa trích."
    },
    {
      "id": 3,
      "question": "Nêu một trường hợp thiếu sót, ngoại lệ hoặc giá trị biên của chính phần vừa trích rồi hỏi hậu quả và cách khắc phục.",
      "explanation": "- Phân tích nguyên nhân và cách khắc phục đúng chuẩn của môn học.\\n- Nêu kết quả hoặc kết luận rút ra từ đoạn vừa trích."
    }
  ]"""
    else:
        schema_questions_block = """[
    {
      "id": 1,
      "question": "Trích nguyên văn một dòng hoặc đoạn mã (hoặc câu lệnh) THẬT từ bài đọc rồi hỏi thẳng chức năng hoặc cơ chế của nó.",
      "explanation": "- Giải thích cơ chế của đoạn vừa trích, bám sát đúng mã thật.\\n- Nêu kết quả hoặc kết luận rút ra từ đoạn vừa trích."
    },
    {
      "id": 2,
      "question": "Giữ nguyên đoạn đã trích ở câu 1, đổi ĐÚNG MỘT giá trị hoặc tham số cụ thể trong đó rồi hỏi kết quả mới.",
      "explanation": "- Phân tích sự thay đổi và kết quả mới, dựa trên đúng mã thật đã trích.\\n- Nêu kết quả hoặc kết luận rút ra từ đoạn vừa trích."
    },
    {
      "id": 3,
      "question": "Dùng giá trị biên hoặc lỗi thường gặp trên CHÍNH đoạn đã trích rồi hỏi hiện tượng xảy ra và cách sửa.",
      "explanation": "- Phân tích nguyên nhân và cách khắc phục đúng chuẩn.\\n- Nêu kết quả hoặc kết luận rút ra từ đoạn vừa trích."
    }
  ]"""

    user_prompt = f"""Full Lesson Reading Article Content (trích trực tiếp từ reading.html thật):
=== LESSON READING ARTICLE CONTENT ===
{full_article_context[:READING_CONTEXT_CHARS]}

=== REAL CODE SNIPPETS EXTRACTED FROM reading.html (dùng chính xác nguyên văn các đoạn này, KHÔNG bịa code mới) ===
{code_snippets_block[:4000]}

Lesson Metadata:
- Session: {session_id}
- Lesson: {lesson_id} - {lesson_title}
- Target Tech Stack: {tech_stack}

OUTPUT JSON SCHEMA (mỗi câu hỏi PHẢI tự chứa dữ liệu/tình huống liên quan ngay trong "question" bằng
markdown code span/block — KHÔNG có field "code_snippet" hay "title" riêng, KHÔNG dùng nhãn kiểu
"(Xung hướng...)"/"(Nghịch hướng...)" — câu hỏi phải rõ ràng, trực tiếp, đi thẳng vào trọng tâm):
{{
  "questions": {schema_questions_block}
}}
Mỗi phần tử trong schema trên chỉ mô tả vai trò của câu hỏi; hãy thay bằng nội dung thật lấy từ bài đọc.
`explanation` có {HINT_MIN_BULLETS}-{HINT_MAX_BULLETS} dòng, mỗi dòng mở bằng "- " và kết thúc bằng dấu chấm.
"""

    # Sinh -> kiểm bằng chính cổng reading_questions của harness -> trả TOÀN BỘ lỗi cụ thể cho mô hình -> thử lại
    # tối đa 3 lần. Hết lượt vẫn lỗi thì giữ bản cuối, ghi tệp đánh dấu cần duyệt tay (không xuất bản im lặng);
    # chưa từng có JSON dùng được thì báo lỗi, không có bộ câu hỏi dự phòng dựng sẵn (xem skill).
    reading_html = _load_reading_html(state)
    reading_data = None
    rq_md = ""
    issues: list = []
    for _attempt in range(READING_QUESTIONS_MAX_ATTEMPTS):
        prompt = user_prompt
        if issues:
            shown = issues[:MAX_FEEDBACK_ISSUES]
            prompt = (
                f"{user_prompt}\nLỗi của lần sinh trước, hãy sửa hết rồi trả lại đủ {READING_QUESTIONS_COUNT} câu:\n"
                + "\n".join(f"- {m}" for m in shown) + "\n"
            )
        response_str = call_llm(
            system_prompt,
            prompt,
            json_mode=True,
            agent_name="Reading_Questions_Agent",
            session_id=session_id,
            lesson_id=lesson_id
        )
        data = extract_and_parse_json(response_str, default=None)
        if isinstance(data, list):
            data = {"code_snippet": "", "questions": data}
        problem = _check_questions_payload(data)
        if problem:
            issues = [problem]
            continue
        reading_data = data
        rq_md = format_reading_questions_to_markdown(data, tech_stack)
        issues, _warnings = validate_reading_questions_md(rq_md, reading_html or None)
        if not issues:
            break
    if reading_data is None:
        raise RuntimeError(
            f"Không sinh được câu hỏi bài đọc cho {session_id} - {lesson_id} sau {READING_QUESTIONS_MAX_ATTEMPTS} lần: {issues[0]} "
            "Không dùng bộ câu hỏi dự phòng dựng sẵn; hãy chạy lại bước câu hỏi bài đọc."
        )

    sync_needs_review_marker(state, issues)
    if issues:
        print(f"  [Reading_Questions_Agent] Còn {len(issues)} lỗi sau {READING_QUESTIONS_MAX_ATTEMPTS} lần sinh; "
              "đánh dấu cần giảng viên duyệt tay.")
    state["reading_questions_json"] = reading_data
    state["reading_questions_markdown"] = rq_md
    state["reading_questions_needs_review"] = list(issues)
    log_agent_tokens("Reading_Questions_Agent", state, rq_md)
    return state
