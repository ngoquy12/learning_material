import json
import re
from typing import Dict, Any, List
from core.exceptions import GenerationError
from core.reading_budget import READING_CONTEXT_CHARS
from core.retry_feedback import retry_feedback_block
from core.memory_context import memory_prompt_block
from core.lesson_summary import approved_reading_text
from core.state import AgentState
from core.llm import call_llm
from agents.creators.common_utils import get_lesson_content, log_agent_tokens

def extract_lang_tag(tech_stack: str, is_non_code: bool | None = None) -> str:
    """
    Trích xuất ngôn ngữ / công nghệ dạng slug (Markdown code fence tag) từ tech_stack linh hoạt,
    đảm bảo KHÔNG hardcode bất kỳ công nghệ cụ thể nào.

    Khớp theo TỪ nguyên vẹn: so khớp chuỗi con làm "go" khớp "mongodb" hay "algorithm",
    "ts" khớp "tests", "js" khớp "json".
    """
    from core.course_nature import lesson_is_non_code
    if lesson_is_non_code(tech_stack) if is_non_code is None else is_non_code:
        ts = tech_stack.lower()
        if "gherkin" in ts or "given-when-then" in ts:
            return "gherkin"
        elif any(k in ts for k in ["uml", "erd", "diagram", "bpmn"]):
            return "mermaid"
        return "markdown"

    if not tech_stack:
        return "markdown"
    from core.tech_language import primary_language

    lang = primary_language(tech_stack)
    if lang:
        return "css" if lang.key == "html" and "html" not in tech_stack.lower() else lang.key
    main_stack = tech_stack.split('/')[0].strip().lower()
    mapping = {
        "python": "python",
        "javascript": "javascript",
        "typescript": "typescript",
        "js": "javascript",
        "ts": "typescript",
        "node": "javascript",
        "java": "java",
        "cpp": "cpp",
        "c++": "cpp",
        "c#": "csharp",
        "csharp": "csharp",
        "sql": "sql",
        "html": "html",
        "css": "css",
        "php": "php",
        "go": "go",
        "golang": "go",
        "rust": "rust",
        "bash": "bash",
        "shell": "bash",
        "git": "bash",
        "docker": "dockerfile"
    }
    for token in re.findall(r"c\+\+|c#|[a-z0-9]+", main_stack):
        if token in mapping:
            return mapping[token]
    # Fallback to sanitized main_stack slug
    return re.sub(r'[^a-z0-9]', '', main_stack) or "markdown"

def normalize_quiz_markdown_code_formatting(quiz_items: List[Dict[str, Any]], lang_tag: str) -> List[Dict[str, Any]]:
    """
    Đảm bảo 100% các câu hỏi trắc nghiệm có chứa mã nguồn đều được định dạng Markdown chuẩn:
    - Khối code nhiều dòng có thẻ ngôn ngữ: ```{lang_tag}\n...\n```
    - Ký tự gạch xuống dòng \\n chuẩn trong chuỗi
    """
    processed = []
    for item in quiz_items:
        if not isinstance(item, dict):
            continue
        
        q_text = str(item.get("question") or item.get("question_content") or "")
        explanation = str(item.get("explanation") or "")
        options = item.get("options") or [
            item.get("answer_1", ""),
            item.get("answer_2", ""),
            item.get("answer_3", ""),
            item.get("answer_4", "")
        ]

        # Fix un-tagged fenced code blocks ```\n -> ```{lang_tag}\n
        def fix_code_fences(text: str) -> str:
            if not text:
                return text
            # Replace ```\n with ```lang_tag\n if missing lang tag
            text = re.sub(r'```\s*\n', f'```{lang_tag}\n', text)
            return text

        norm_q = fix_code_fences(q_text)
        norm_exp = fix_code_fences(explanation)
        norm_opts = [fix_code_fences(str(opt)) for opt in options]

        new_item = dict(item)
        new_item["question"] = norm_q
        new_item["explanation"] = norm_exp
        new_item["options"] = norm_opts
        processed.append(new_item)
    return processed


def build_item_rewriter(system_prompt: str, lang_tag: str, session_id: str, lesson_id: str):
    """Hàm `rewrite(item, messages)` cho core.quiz_repair: một lần gọi model nhỏ để sửa đúng một câu theo danh sách lỗi."""
    from core.utils.llm_parser import extract_json_from_response

    def rewrite_one(item, messages):
        repair_prompt = (
            "Fix ONLY the problems listed below in this one quiz question. Keep the question idea, the options' meaning, "
            "the correct option text and `correct_option_index` unchanged unless a listed problem requires a change. "
            "Return the corrected question as one JSON object with the same keys.\n\n"
            "Problems:\n" + "\n".join(f"- {m}" for m in messages) + "\n\nQuestion JSON:\n" + json.dumps(item, ensure_ascii=False)
        )
        raw = call_llm(system_prompt, repair_prompt, json_mode=True, agent_name="Quiz_Repair_Agent", session_id=session_id, lesson_id=lesson_id)
        fixed = extract_json_from_response(raw)
        return normalize_quiz_markdown_code_formatting([fixed], lang_tag)[0] if isinstance(fixed, dict) else fixed

    return rewrite_one


def quiz_agent(state: AgentState) -> AgentState:
    """
    Quiz Agent (Tuân thủ chuẩn RE_Tiêu chuẩn quizz.pdf & Định dạng Code Markdown):
    Tự động biên soạn Bộ 5 câu hỏi trắc nghiệm Lesson Quiz chuẩn 100% Ma trận 5 câu:
    - Môn có mã: SYNTAX, EXECUTION_FLOW, CODE_TRACE (trace với ```{lang_tag} và `inline_code`), COMPARISON, TRAP_PREDICTION
    - Môn không viết mã: CONCEPT, PROCESS_FLOW, SPEC_OR_DIAGRAM_TRACE, COMPARISON, ANTI_PATTERN_DETECTION
    (nhãn của từng loại môn nằm ở core/harness/quiz_rules.py, LESSON_TAGS_CODE và LESSON_TAGS_NON_CODE)
    Bổ sung instant_feedback (khái niệm cần ôn và hiểu lầm thường gặp, không nêu mục hay nguồn) & time_limit_sec (30s).
    """
    session_id = state.get("session_id", "Session 01")
    lesson_id = state.get("lesson_id", "")
    from core.state import require_tech_stack
    tech_stack = require_tech_stack(state, "quiz_agent")
    from core.course_nature import non_code_of_state

    is_non_code = non_code_of_state({"technology_stack": tech_stack, **state})
    lang_tag = extract_lang_tag(tech_stack, is_non_code)

    core_ssot = state.get("core_ssot", {})
    lesson_title = core_ssot.get("session_title") or core_ssot.get("lesson_title") or "Lập trình Doanh Nghiệp"
    lesson_details = core_ssot.get("lesson_details", "")
    expected_output = core_ssot.get("expected_output", "")

    sandbox_logs = [log for log in state.get("review_logs", []) if isinstance(log, dict) and log.get("source") == "Sandbox_Agent"]
    attempt_num = len(sandbox_logs) + 1
    feedback = sandbox_logs[-1]["feedback"] if sandbox_logs else ""

    print(f"\n[Quiz_Agent] Formulating Strict 5-Question Lesson Quiz with Enhanced Schema & Markdown Code (tech_stack: {tech_stack}, lang_tag: {lang_tag}) for {session_id} {lesson_id}: {lesson_title}")

    # Prioritize using lesson_blueprint for unified context, fallback to lesson_content
    blueprint = state.get("lesson_blueprint")
    if blueprint:
        article_context = f"""Kịch bản thực tế thống nhất: {json.dumps(blueprint.get('real_world_scenario', {}), ensure_ascii=False)}
Các khái niệm cốt lõi: {json.dumps(blueprint.get('key_concepts', []), ensure_ascii=False)}
Các ví dụ thực tế lũy tiến: {json.dumps(blueprint.get('progressive_examples', []), ensure_ascii=False)}
Lỗi thường gặp: {json.dumps(blueprint.get('gotchas_and_errors', []), ensure_ascii=False)}
"""
        content = state.get("lesson_content") or {}
    else:
        content = state.get("lesson_content")
        if not content:
            content = get_lesson_content(
                session_id=session_id,
                lesson_id=lesson_id,
                lesson_title=lesson_title,
                lesson_details=lesson_details,
                expected_output=expected_output,
                attempt_num=attempt_num,
                core_ssot=core_ssot,
                feedback=feedback,
                state=state
            )
        article_context = f"{content.get('problem', '')}\n\n{content.get('analysis', '')}\n\n{content.get('solution', '')}\n\n{content.get('example', '')}".strip()

    # Bài đọc đã duyệt là nguồn sự thật cho câu hỏi: blueprint/master_content là bản nháp
    # độc lập và có thể dùng domain, ví dụ khác với bài đọc học viên thực sự đọc.
    _reading = approved_reading_text(state)
    if _reading:
        article_context = _reading

    from core.prompts import render_prompt
    from core.utils.llm_parser import extract_json_from_response
    from core.domain_knowledge import get_domain_for_session, format_domain_rules_for_prompt

    session_domain_data = state.get("session_domain") or get_domain_for_session(session_id)
    chosen_domain = state.get("chosen_domain") or session_domain_data.get("name_vi", "Hệ thống Doanh nghiệp")
    domain_prompt_block = format_domain_rules_for_prompt(session_domain_data)

    system_prompt = render_prompt(
        "quiz_creator.j2",
        {
            "tech_stack": tech_stack,
            "lang_tag": lang_tag,
            "chosen_domain": chosen_domain,
            "domain_prompt_block": domain_prompt_block,
            "is_non_code_subject": is_non_code
        }
    )

    from core.harness.quiz_rules import LESSON_TAGS_CODE, LESSON_TAGS_NON_CODE

    tags = LESSON_TAGS_NON_CODE if is_non_code else LESSON_TAGS_CODE
    non_code_mandate = """
CRITICAL NON-CODE MANDATE:
This course does not write code. ABSOLUTELY FORBIDDEN to create questions asking to trace code or calculate code return values.
Questions must evaluate the concepts, processes, specifications, diagrams or designs taught in the lesson reading.""" if is_non_code else ""

    user_prompt = f"""Lesson Metadata:
- Session: {session_id}
- Lesson: {lesson_id} - {lesson_title}
- Target Tech Stack: {tech_stack}
- Target Code Markdown Tag: {lang_tag}
{non_code_mandate}

Reading Article Context (Extract real scenarios and diagrams/specs from this text to build quiz questions):
{article_context[:READING_CONTEXT_CHARS]}
{retry_feedback_block(state, 'quiz')}{memory_prompt_block(state)}

OUTPUT JSON SCHEMA (Array of EXACTLY 5 objects, one per question_type in STT order: {", ".join(tags)}):
[
  {{
    "stt": 1,
    "question_type": "{tags[0]}",
    "question": "Scenario-based question text; multi-line code goes in a fenced block tagged ```{lang_tag}",
    "options": ["Option text", "Option text", "Option text", "Option text"],
    "correct_option_index": "<integer 0-3: the index of the correct option in `options`>",
    "explanation": "Why the correct option is right, in terms of the concept (never cite option letters)",
    "instant_feedback": "Chưa chính xác! <the concept to review and the misconception that leads to the wrong pick>",
    "time_limit_sec": 30
  }}
]
Place the correct option at any index; the system rebalances positions after generation, so keep `correct_option_index` consistent with `options`.
"""

    response_str = call_llm(
        system_prompt,
        user_prompt,
        json_mode=True,
        agent_name="Quiz_Agent",
        session_id=session_id,
        lesson_id=lesson_id
    )

    quiz_data = extract_json_from_response(response_str)
    if isinstance(quiz_data, dict) and "quiz" in quiz_data:
        quiz_data = quiz_data["quiz"]
    if not isinstance(quiz_data, list) or len(quiz_data) != 5:
        # Không dùng bộ quiz mẫu chung: nó không bám bài đọc, đáp án luôn là phương án
        # đầu, và reviewer (chỉ đọc cấu trúc JSON) vẫn duyệt.
        raise GenerationError(
            f"Quiz_Agent cần đúng 5 câu hỏi hợp lệ nhưng nhận "
            f"{len(quiz_data) if isinstance(quiz_data, list) else 'dữ liệu không phải danh sách'}."
        )

    # Post-process quiz_data to normalize Markdown code blocks with dynamic lang_tag
    quiz_data = normalize_quiz_markdown_code_formatting(quiz_data, lang_tag)

    # Cùng bộ quy tắc với cổng quiz_lesson: lỗi cụ thể được trả lại cho model ở lần sinh kế tiếp (vòng lặp của graph).
    from core.validators.quiz_validator import validate_quiz_json

    is_valid, quiz_errors = validate_quiz_json(quiz_data, require_feedback=True)
    if not is_valid:
        # Sửa đúng những câu sai (một lần gọi nhỏ cho mỗi câu) thay vì bỏ cả bộ 5 câu rồi sinh lại từ đầu.
        from core.quiz_repair import repair_quiz

        rewrite_one = build_item_rewriter(system_prompt, lang_tag, session_id, lesson_id)

        print(f"  [Quiz_Agent] {len(quiz_errors)} lỗi ở các câu {sorted({int(e.split()[1].rstrip(':')) for e in quiz_errors if e.startswith('Câu ')})}: sửa riêng từng câu.")
        quiz_data, quiz_errors = repair_quiz(quiz_data, rewrite_one)
        is_valid = not quiz_errors
    if not is_valid:
        print("  [Quiz_Agent] Sau khi sửa theo câu vẫn còn lỗi:\n" + "\n".join(f"    - {e}" for e in quiz_errors[:10]))
        raise GenerationError("Quiz_Agent: bộ 5 câu vi phạm quy tắc quiz, sửa các lỗi sau:\n" + "\n".join(f"- {e}" for e in quiz_errors[:15]))

    # Dàn đều vị trí đáp án đúng sau khi sinh (mô hình hay đặt đáp án ở vài vị trí cố định).
    from core.quiz_engine import balance_lesson_answers

    quiz_data = balance_lesson_answers(quiz_data)

    state["quiz_json"] = quiz_data
    log_agent_tokens("Quiz_Agent", state, json.dumps(quiz_data, ensure_ascii=False))
    return state
