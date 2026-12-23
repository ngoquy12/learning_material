"""
agents/creators/reading_creator.py
AI Reading Creator & Single Source of Truth (SSOT) Master HTML Generator.
Delegates specialized rendering, sanitizing, and visualizer building to core.renderers.reading package.
Uses Jinja2 template templates/prompts/reading_master_prompt.j2 for LLM orchestration.
"""

import html
import json
import re
from pathlib import Path
from typing import Dict, Any, List

from core.state import AgentState, require_tech_stack
from core.llm import call_llm
from core.skills import load_skill_content
from core.prompts import render_prompt
from core.course_layout import folder_name
from core.renderers.reading_renderer import assemble_reading_html
from core.artifact_status import ArtifactStatus
from core.reading_budget import (
    READING_MINUTES_FIRST,
    READING_TARGET_MINUTES,
    READING_WORD_CAP,
    READING_WORD_CAP_FIRST,
    READING_WORD_MAX,
    READING_WORD_MIN,
    SELF_TEST_COUNT,
    SELF_TEST_QUESTION_WORD_LIMIT,
    section_budget_instruction,
    section_word_budgets,
)
from core.retry_feedback import retry_feedback_block
from core.memory_context import memory_prompt_block

from core.renderers.reading.code_guard import remove_active_content

# Re-export modular components for 100% backward compatibility
from core.renderers.reading import (
    convert_markdown_to_html,
    ensure_sentence_ending_period,
    slugify_id,
    guard_svg_syntax,
    sanitize_mermaid_code,
    guard_mermaid_syntax,
    LANGUAGE_MAPPING_REGISTRY,
    resolve_language_info,
    get_clean_language_name,
    highlight_code_syntax,
    convert_code_to_live_sandbox,
    label_mistake_code,
    generate_fallback_visualizer_steps,
    build_domain_adaptive_visualizer,
    validate_scope_boundary,
    sanitize_llm_json_text,
    sanitize_references,
    sanitize_html_tags_and_italics,
    inject_subheading_ids,
    clean_stray_chars,
    ensure_html,
    strip_ai_cliches_from_title,
    extract_2tier_toc,
    classify_reading_type
)

# Tiêu đề mặc định TỔNG QUÁT (không mang tên bài): dùng làm giá trị mẫu trong prompt và khi mô hình không trả tiêu đề.
DEFAULT_SECTION1_TITLE = "Đặt vấn đề thực tế"
DEFAULT_SECTION2_TITLE = "Cú pháp và cơ chế hoạt động"


def robust_parse_llm_json(raw: str) -> dict:
    """
    Parser JSON cho output HTML-nặng của LLM, có tầng cứu vãn riêng cho schema bài đọc.

    Tier 1-2 (bóc code fence, escape ký tự điều khiển thô trong chuỗi, sửa dấu phẩy
    thừa) dùng chung bộ parser trung tâm — trước đây phần này là bản cài đặt riêng
    trùng lặp với core/utils/json_sanitizer.py.

    Tier 3 thì KHÔNG tổng quát hoá được nên giữ tại đây: nó quét ký tự để vớt lại từng
    field theo đúng tên trong schema bài đọc (problem_html, knowledge_html,
    interactive_visualizer...). Đây là cứu vãn đặc thù cho một schema, không phải logic
    parse JSON dùng chung.
    """
    from core.utils.llm_parser import extract_json_from_response

    raw_clean = sanitize_llm_json_text(raw)
    cleaned = raw_clean.strip()
    for prefix in ["```json\n", "```json", "```\n", "```"]:
        if cleaned.startswith(prefix):
            cleaned = cleaned[len(prefix):]
            break
    if cleaned.endswith("```"):
        cleaned = cleaned[:-3]
    cleaned = cleaned.strip()

    # Tier 1-2: bộ parser trung tâm
    parsed = extract_json_from_response(cleaned, default=None)
    if isinstance(parsed, dict):
        return parsed

    # Tier 3: quét ký tự vớt từng field theo schema bài đọc
    def scan_json_value(text: str, start: int):
        """Scans a balanced {...} or [...] JSON value starting at `start`, correctly handling
        nested brackets and string literals (so brackets inside string values don't
        miscount) — needed for nested fields, unlike the flat string fields
        scan_string_value() handles."""
        if start >= len(text) or text[start] not in '{[':
            return None, start
        depth = 0
        i = start
        in_string = False
        while i < len(text):
            c = text[i]
            if in_string:
                if c == '\\' and i + 1 < len(text):
                    i += 2
                    continue
                if c == '"':
                    in_string = False
                i += 1
                continue
            if c == '"':
                in_string = True
            elif c in '{[':
                depth += 1
            elif c in '}]':
                depth -= 1
                if depth == 0:
                    return text[start:i + 1], i + 1
            i += 1
        return None, i

    def scan_string_value(text: str, start: int):
        if start >= len(text) or text[start] != '"':
            return None, start
        i = start + 1
        buf = []
        while i < len(text):
            c = text[i]
            if c == '\\' and i + 1 < len(text):
                nc = text[i + 1]
                if nc == 'n': buf.append('\n')
                elif nc == 't': buf.append('\t')
                elif nc == '"': buf.append('"')
                elif nc == '\\': buf.append('\\')
                else: buf.append(nc)
                i += 2
            elif c == '"':
                return ''.join(buf), i + 1
            elif c == '\n':
                buf.append('\n')
                i += 1
            else:
                buf.append(c)
                i += 1
        return ''.join(buf), i

    result = {}
    str_fields = [
        'section1_title', 'section2_title', 'problem_html', 'diagram_svg',
        'knowledge_html', 'example_code', 'example_html', 'notes_html'
    ]
    for field in str_fields:
        search_key = f'"{field}"'
        idx = cleaned.find(search_key)
        if idx == -1:
            continue
        pos = idx + len(search_key)
        while pos < len(cleaned) and cleaned[pos] in ' \t\r\n': pos += 1
        if pos < len(cleaned) and cleaned[pos] == ':': pos += 1
        while pos < len(cleaned) and cleaned[pos] in ' \t\r\n': pos += 1
        if pos < len(cleaned) and cleaned[pos] == '"':
            val, _ = scan_string_value(cleaned, pos)
            if val is not None:
                result[field] = val

    # Biểu thức `\[.*?\]` dừng ở dấu ] đầu tiên nên không lấy được mảng lồng (options, html): quét theo cặp ngoặc.
    for field in ('references', 'self_test_questions', 'orientation_parts', 'learn_with_ai', 'example_summaries'):
        field_match = re.search(rf'"{field}"\s*:\s*', cleaned)
        raw_value = scan_json_value(cleaned, field_match.end())[0] if field_match else None
        if raw_value:
            try:
                result[field] = json.loads(raw_value)
            except Exception:
                pass

    # `interactive_visualizer` is a nested OBJECT (not a plain string field), so it was
    # previously dropped silently by Tier 3 (not in str_fields, no dedicated regex like
    # references/self_test_questions above) — this was the root cause of the visualizer
    # silently disappearing whenever the LLM's JSON needed the Tier-3 fallback to parse.
    for viz_key in ('interactive_visualizer', 'visualizer_spec'):
        search_key = f'"{viz_key}"'
        idx = cleaned.find(search_key)
        if idx == -1:
            continue
        pos = idx + len(search_key)
        while pos < len(cleaned) and cleaned[pos] in ' \t\r\n': pos += 1
        if pos < len(cleaned) and cleaned[pos] == ':': pos += 1
        while pos < len(cleaned) and cleaned[pos] in ' \t\r\n': pos += 1
        if pos < len(cleaned) and cleaned[pos] == '{':
            raw_obj, _ = scan_json_value(cleaned, pos)
            if raw_obj:
                try:
                    result[viz_key] = json.loads(raw_obj)
                except Exception:
                    pass
        if viz_key in result:
            break
    if 'interactive_visualizer' not in result and 'visualizer_spec' not in result:
        print("  [Reading Creator Warning] Tier-3 JSON recovery could not extract 'interactive_visualizer' — Section 2.4 visualizer will be omitted for this lesson.")

    return result

def _strip_stray_images(html_str: str) -> str:
    """Removes any LLM-inserted <img> tags (with or without the my-6/text-center wrapper div).
    Section 1 already had this governance; Sections 2-4 previously had none at all, letting the
    LLM freely insert unlimited/redundant images there (confirmed real bug: orphaned duplicate
    PNGs and an unused SVG twin found in real generated lessons)."""
    if not html_str or "<img" not in html_str:
        return html_str
    html_str = re.sub(r'<div\s+class="[^"]*my-6[^"]*text-center[^"]*">\s*<img\b.*?</p>\s*</div>', '', html_str, flags=re.DOTALL | re.IGNORECASE)
    html_str = re.sub(r'<img\b[^>]*>', '', html_str, flags=re.IGNORECASE)
    return html_str


def _guard_inline_svgs(html_str: str) -> str:
    """Applies guard_svg_syntax() to each individual <svg>...</svg> block found inside a larger
    HTML blob, without touching the surrounding prose. guard_svg_syntax() assumes its ENTIRE
    input IS the diagram (it wraps the whole string in <div class="my-6">...</div>), so it must
    never be called on a mixed blob — only on each extracted <svg> fragment. Previously only
    Section 1's diagram_svg was ever guarded; Sections 2-4 let raw/unsanitized inline SVG the
    LLM might emit pass through untouched."""
    if not html_str or "<svg" not in html_str:
        return html_str
    return re.sub(r'<svg\b.*?</svg>', lambda m: guard_svg_syntax(m.group(0)), html_str, flags=re.DOTALL | re.IGNORECASE)


def _ks26_payload_fields(data: dict, has_orientation_block: bool) -> Dict[str, Any]:
    """Ba trường KS26 của câu trả lời, đã làm sạch cho bộ dựng trang. Câu trả lời cũ hoặc sai kiểu cho giá trị rỗng;
    khối định hướng chỉ giữ ở lesson đầu môn."""
    def clean_html(value) -> str:
        return _guard_inline_svgs(_strip_stray_images(clean_stray_chars(ensure_html(value))))

    def text(value) -> str:
        return value.strip() if isinstance(value, str) else ""

    parts = data.get("orientation_parts") if has_orientation_block else None
    learn = data.get("learn_with_ai")
    summaries = data.get("example_summaries")
    return {
        "orientation_parts": [
            {"title": text(p.get("title")), "summary": text(p.get("summary")), "html": clean_html(text(p.get("html")))}
            for p in (parts if isinstance(parts, list) else []) if isinstance(p, dict)
        ],
        "learn_with_ai": {k: text(learn.get(k)) for k in ("prompt", "verify")} if isinstance(learn, dict) else {},
        "example_summaries": [text(s) for s in summaries] if isinstance(summaries, list) else [],
    }


def generate_reading_html(
    session_id: str,
    lesson_id: str,
    lesson_title: str,
    lesson_details: str,
    expected_output: str,
    tech_stack: str,
    state: AgentState
) -> str:
    """Generate reading.html file adhering to 5-section pedagogical structure."""
    print(f"\n  ---> [Reading Creator SSOT] Authoring reading.html for {session_id} - {lesson_id}: {lesson_title}...")
    
    allowed_scope_raw = state.get("allowed_scope") or state.get("previous_lessons") or []
    if isinstance(allowed_scope_raw, list):
        allowed_scope = ", ".join(str(x) for x in allowed_scope_raw if str(x).strip())
    else:
        allowed_scope = str(allowed_scope_raw).strip()

    forbidden_scope_raw = state.get("forbidden_scope") or []
    if isinstance(forbidden_scope_raw, list):
        forbidden_scope = ", ".join(str(x) for x in forbidden_scope_raw if str(x).strip())
    else:
        forbidden_scope = str(forbidden_scope_raw).strip()

    image_skill = load_skill_content("image_prompt_standard")
    
    from core.domain_knowledge import get_domain_for_session, format_domain_rules_for_prompt
    session_domain_data = state.get("session_domain") or get_domain_for_session(session_id)
    chosen_domain = state.get("chosen_domain") or session_domain_data.get("name_vi", "Hệ thống Doanh nghiệp")
    domain_prompt_block = format_domain_rules_for_prompt(session_domain_data)

    from core.course_nature import course_name_from_dir, is_non_code_subject
    # Cùng tên môn với reviewer và cổng, để prompt không xin mã cho trang mà bộ kiểm coi là môn không có mã.
    course_name = course_name_from_dir(state.get("course_dir_name", ""))
    is_non_code = is_non_code_subject(tech_stack=tech_stack, course_name=course_name, lesson_title=lesson_title)

    # Cùng nguồn quyết định với reviewer và validator (core.session_types). Trước đây
    # hàm này không hỏi gì cả nên bài định hướng luôn được sinh như bài lập trình.
    from core.session_types import is_orientation_lesson
    from core.renderers.reading.lesson_classifier import orientation_prompt_guideline
    is_orientation = is_orientation_lesson(
        lesson_title, lesson_details, (state or {}).get("session_kind", ""), (state or {}).get("is_first_lesson", False)
    )
    if is_orientation:
        print(f"  [Reading Creator SSOT] {lesson_id} là bài ĐỊNH HƯỚNG: dùng prompt định hướng, không code demo, không mô phỏng 2.4.")
    # Bài định hướng không có mã để chạy: mọi khối mã (nếu LLM vẫn viết) chỉ hiển thị tĩnh.
    static_code = is_non_code or is_orientation
    # Lesson đầu môn là bài đọc thường cộng khối định hướng; buổi khai báo Định hướng thì không có khối này.
    has_orientation_block = bool(state.get("is_first_lesson")) and not is_orientation
    word_cap = READING_WORD_CAP_FIRST if has_orientation_block else READING_WORD_CAP
    reading_minutes = READING_MINUTES_FIRST if has_orientation_block else READING_TARGET_MINUTES

    from core.course_profiles import resolve_profile
    # Mã môn có thể nằm ở tên thư mục hoặc ở khóa môn (tên tệp PM).
    profile = None if is_orientation else resolve_profile(tech_stack, f"{course_name} {state.get('course_key') or ''}")

    system_prompt = render_prompt("prompts/reading_master_prompt.j2", {
        "section1_title": DEFAULT_SECTION1_TITLE,
        "section2_title": DEFAULT_SECTION2_TITLE,
        "tech_stack": tech_stack,
        "image_skill": image_skill,
        "allowed_scope": allowed_scope,
        "forbidden_scope": forbidden_scope,
        "chosen_domain": chosen_domain,
        "domain_prompt_block": domain_prompt_block,
        "is_non_code_subject": is_non_code,
        "is_orientation_lesson": is_orientation,
        "orientation_guideline": orientation_prompt_guideline(lesson_title) if is_orientation else "",
        "is_first_lesson": has_orientation_block,
        "course_profile": profile,
        "reading_minutes": reading_minutes,
        "word_min": READING_WORD_MIN,
        "word_max": READING_WORD_MAX,
        "word_cap": word_cap,
        "section_budgets": section_word_budgets(),
        "self_test_word_limit": SELF_TEST_QUESTION_WORD_LIMIT,
    })
    # Giới hạn từng mục cũng nằm trong hợp đồng của prompt người dùng (cả nhánh định hướng,
    # không-code và lập trình): chỉ nói tổng số từ thì LLM vẫn viết dài gấp rưỡi.
    budget_instruction = section_budget_instruction()

    blueprint = state.get("lesson_blueprint")
    if blueprint and is_orientation:
        # Blueprint dùng chung với quiz/lab nên vẫn mang ví dụ code lũy tiến và lỗi code;
        # bài định hướng chỉ lấy kịch bản và tên/giải thích khái niệm, bỏ mọi đoạn mã.
        concepts = [
            {"concept_name": c.get("concept_name", ""), "description": c.get("description", "")}
            for c in (blueprint.get("key_concepts") or [])
            if isinstance(c, dict)
        ]
        blueprint_context = f"""Dữ liệu phác thảo bài học (Lesson Blueprint, chỉ phần khái niệm — KHÔNG dùng mã nguồn):
- Kịch bản thống nhất: {json.dumps(blueprint.get('real_world_scenario', {}), ensure_ascii=False)}
- Các khái niệm cốt lõi: {json.dumps(concepts, ensure_ascii=False)}
"""
    elif blueprint:
        blueprint_context = f"""Dữ liệu phác thảo bài học (Lesson Blueprint):
- Kịch bản thống nhất: {json.dumps(blueprint.get('real_world_scenario', {}), ensure_ascii=False)}
- Các khái niệm cốt lõi: {json.dumps(blueprint.get('key_concepts', []), ensure_ascii=False)}
- Các ví dụ thực tế lũy tiến: {json.dumps(blueprint.get('progressive_examples', []), ensure_ascii=False)}
- Lỗi thường gặp: {json.dumps(blueprint.get('gotchas_and_errors', []), ensure_ascii=False)}
"""
    else:
        blueprint_context = ""

    orientation_contract = f"""ORIENTATION LESSON MANDATE (this is NOT a programming lesson):
{orientation_prompt_guideline(lesson_title)}
PM CONTENT TO COVER (every point, none skipped): {lesson_details}
1. Map the content onto the 5 rendered sections: Section 1 = why this course matters and the roadmap; Section 2 = the PM concepts above explained conceptually (2.1, 2.2, 2.3) plus learning method and AI-usage policy; Section 3 = the final product of the course and learning milestones (3.1, 3.2, 3.3) using tables, timelines or flowcharts; Section 4 = key takeaways and common study mistakes.
2. ABSOLUTELY NO code blocks, NO code demo, NO sandbox. "interactive_visualizer" MUST be {{"is_applicable": false}} and "example_code" MUST be empty.
3. Stay within {READING_WORD_MIN}-{READING_WORD_MAX} words: one main message, no side examples.
4. COURSE ROADMAP FROM THE PM (the ONLY source for session numbers, session types, milestones and the final product; never invent a product, a schedule, grading weights or sessions that are not listed; if the PM says a topic is decided later, say so):
{state.get("course_roadmap") or "(không có danh sách session: không nêu số buổi cụ thể)"}"""

    first_lesson_contract = f"""
FIRST LESSON OF THE COURSE: also write "orientation_parts" (exactly 3 parts). Course-orientation points of the Curriculum Details belong only there; Sections 1-5 teach the technical topic of the lesson.
COURSE ROADMAP FROM THE PM (the only source for course stages, session numbers, outcomes and the final product; never invent any of them):
{state.get("course_roadmap") or "(không có danh sách session: không nêu số buổi cụ thể)"}
""" if has_orientation_block else ""

    user_prompt = f"""{blueprint_context}
Author focused reading material content (Sections 1-5 together {READING_WORD_MIN}-{READING_WORD_MAX} words of prose, code not counted; {reading_minutes} minutes of reading) for:
Session: {session_id}
Lesson: {lesson_id} - {lesson_title}
Curriculum Details: {lesson_details}
Expected Output: {expected_output}
Target Technology Stack: {tech_stack}
Allowed Knowledge Scope: {allowed_scope or 'Fundamentals up to current lesson'}
Forbidden Knowledge Scope (STRICTLY PROHIBITED): {forbidden_scope or 'Future unlearned tech/syntax'}

{first_lesson_contract}
MANDATORY STRUCTURE & PEDAGOGY CONTRACT (keep every part concise to fit the word budget):
{orientation_contract if is_orientation else '''CRITICAL NON-CODE MANDATE:
This course is 100% NON-CODING (Theory, Process, Modeling, Methodology).
ABSOLUTELY FORBIDDEN to include ANY programming code (NO Python, NO JavaScript, NO C/Java, NO `def `, NO `print()`, NO code demo functions).
Section 2 MUST use Mermaid flowcharts, SVG diagrams, and parameter tables under each sub-heading (2.1, 2.2, 2.3).
Section 3 MUST present 3 progressive business workflows / scenarios with Mermaid flowcharts, Gherkin specs, or specification cards (NO executable Python code!).
Section 4 mistakes MUST be procedural mistakes written in the four-label form (Tình huống, Chạy thử, Vì sao, Cách sửa), NOT code!
"interactive_visualizer" MUST be {"is_applicable": false}.''' if is_non_code else '''1. Section 2 MUST contain 3 full sub-sections (2.1, 2.2, 2.3) detailing syntax variants and mechanisms. Each sub-section adds exactly ONE increment of complexity on top of the previous one (2.1 simplest, 2.3 most advanced) — do not re-introduce the full domain scenario from scratch in every sub-section.
2. Section 3 MUST contain 3 progressive examples (3.1 Minimal syntax — genuinely minimal, 1-2 lines, no branching; 3.2 Business logic — adds ONE new layer only; 3.3 Enterprise scenario — the only sub-section allowed full enterprise complexity). Never invert this difficulty order.
3. STRICT KNOWLEDGE SCOPE: 100% of code examples and explanations MUST ONLY use concepts from Allowed Knowledge Scope.'''}
4. Section 5 MUST contain exactly {SELF_TEST_COUNT} interactive self-test MCQ questions under self_test_questions.
5. {budget_instruction}
6. Return ONLY raw pure JSON strictly adhering to the schema.
{retry_feedback_block(state, 'html')}{memory_prompt_block(state)}"""

    llm_resp = call_llm(
        system_prompt,
        user_prompt,
        json_mode=True,
        agent_name="Reading_Creator_SSOT",
        session_id=session_id,
        lesson_id=lesson_id
    )

    data = {}
    try:
        data = robust_parse_llm_json(llm_resp)
        if not data:
            raise ValueError("Empty parse result")
    except Exception as e:
        print(f"  [Reading Creator Warning] All JSON parse tiers failed: {e}. Using minimal fallback.")
        data = {}

    section1_title = strip_ai_cliches_from_title((data.get("section1_title") or DEFAULT_SECTION1_TITLE).strip())
    section2_title = strip_ai_cliches_from_title((data.get("section2_title") or DEFAULT_SECTION2_TITLE).strip())

    # Apply Diagram & Syntax Guards
    prob_html = clean_stray_chars(guard_mermaid_syntax(ensure_html(data.get("problem_html") or data.get("problem_text", ""))))
    prob_html = re.sub(r'<div\s+class="[^"]*my-6[^"]*text-center[^"]*">\s*<img\b.*?</p>\s*</div>', '', prob_html, flags=re.DOTALL | re.IGNORECASE)
    prob_html = re.sub(r'<img\b[^>]*>', '', prob_html, flags=re.IGNORECASE)
    diagram_svg = guard_svg_syntax(remove_active_content(data.get("diagram_svg") or ""))
    
    clean_lesson_slug = slugify_id(lesson_title)
    dynamic_img_name = f"scene_{clean_lesson_slug}.png"
    
    has_image_on_disk = False
    if state:
        try:
            from agents.creator_agents import get_lesson_dir
            from agents.creators.common_utils import generate_image_api
            lesson_dir = get_lesson_dir(state)
            images_dir = lesson_dir / folder_name("reading") / "images"
            images_dir.mkdir(parents=True, exist_ok=True)
            image_file = images_dir / dynamic_img_name
            if image_file.exists() and image_file.stat().st_size > 1000:
                has_image_on_disk = True
            else:
                scene = data.get("image_prompt") or f"people facing the real-world problem of the lesson '{lesson_title}'"
                # Chữ, số, mã và biểu đồ trong ảnh sinh ra hay sai (nhãn đường cong, mã vô nghĩa): ảnh chỉ vẽ cảnh của Mục 1,
                # được model đọc ảnh kiểm và sinh lại tối đa 3 lần (core/image_check.py); không đạt thì không dùng ảnh.
                from core.image_check import generate_checked_image

                checked = generate_checked_image(scene, image_file, generate=generate_image_api)
                if checked["ok"]:
                    has_image_on_disk = True
                else:
                    print(f"  [Image Gate] Ảnh minh họa chưa đạt sau {checked['attempts']} lần: {checked['problems']}; bỏ ảnh.")
        except Exception as e:
            print(f"  [Image Generator Notice] Skipped scene image generation: {e}")

    if has_image_on_disk:
        sec1_visual_html = f"""<div class="my-6 text-center">
  <img src="images/{dynamic_img_name}" alt="Sơ đồ bối cảnh thực tế: {html.escape(lesson_title)}" class="w-full max-w-3xl h-auto mx-auto rounded-xl shadow-sm border border-slate-200" onerror="this.closest('.my-6').style.display='none';" />
  <p class="text-center text-sm text-slate-500 italic mt-3">Hình 1.1: Sơ đồ bối cảnh thực tế bài học: {html.escape(lesson_title)}</p>
</div>"""
        context_img_url = f"images/{dynamic_img_name}"
    elif diagram_svg and len(diagram_svg.strip()) > 50:
        sec1_visual_html = f"""<div class="my-6 text-center">
  <div class="max-w-3xl mx-auto">{diagram_svg}</div>
  <p class="text-center text-sm text-slate-500 italic mt-3">Hình 1.1: Sơ đồ luồng bối cảnh thực tế bài học: {html.escape(lesson_title)}</p>
</div>"""
        context_img_url = None
    else:
        sec1_visual_html = ""
        context_img_url = None

    know_html = clean_stray_chars(inject_subheading_ids(guard_mermaid_syntax(ensure_html(data.get("knowledge_html") or data.get("knowledge_text", "")))))
    know_html = _guard_inline_svgs(_strip_stray_images(know_html))

    has_existing_viz_in_know = (
        'id="sec-2-4' in know_html
        or 'viz-step-badge' in know_html
        or 'viz-code-display' in know_html
        or 'Mô phỏng cơ chế vận hành từng bước' in know_html
    )
    if not has_existing_viz_in_know and not is_non_code and not is_orientation:
        viz_spec = data.get("interactive_visualizer") or data.get("visualizer_spec")
        raw_sec2_4 = data.get("section2_4_html") or ""
        if viz_spec and isinstance(viz_spec, dict):
            section2_4 = build_domain_adaptive_visualizer(lesson_title, tech_stack, viz_spec)
        elif raw_sec2_4 and len(raw_sec2_4.strip()) > 30:
            section2_4 = raw_sec2_4
        else:
            section2_4 = ""
            print(f"  [Reading Creator Warning] No usable visualizer data (interactive_visualizer/visualizer_spec/section2_4_html all empty) for {session_id} - {lesson_id}: Section 2.4 will be omitted.")

        if section2_4:
            # clean_stray_chars xóa mọi <script> (chặn script do model viết); script `window.vizSteps` do bộ dựng tạo từ dữ liệu
            # đã làm sạch phải giữ lại, nếu không khối mô phỏng chỉ chạy chế độ dự phòng, không có trạng thái biến.
            viz_scripts = re.findall(r"<script>window\.vizSteps = .*?</script>", section2_4, flags=re.DOTALL) if viz_spec else []
            know_html = know_html + "\n" + clean_stray_chars(inject_subheading_ids(section2_4)) + "".join(viz_scripts)

    ex_text = clean_stray_chars(inject_subheading_ids(guard_mermaid_syntax(ensure_html(data.get("example_html") or data.get("example_text", "")))))
    ex_text = _guard_inline_svgs(_strip_stray_images(ex_text))
    notes_html = clean_stray_chars(ensure_html(data.get("notes_html") or data.get("notes_text", "")))
    notes_html = _guard_inline_svgs(_strip_stray_images(notes_html))

    prob_html = re.sub(r'^\s*<(?:h1|h2)\b[^>]*>.*?</(?:h1|h2)>\s*', '', prob_html, flags=re.DOTALL | re.IGNORECASE).strip()
    know_html = re.sub(r'^\s*<(?:h1|h2)\b[^>]*>.*?</(?:h1|h2)>\s*', '', know_html, flags=re.DOTALL | re.IGNORECASE).strip()
    ex_text = re.sub(r'^\s*<(?:h1|h2)\b[^>]*>.*?</(?:h1|h2)>\s*', '', ex_text, flags=re.DOTALL | re.IGNORECASE).strip()
    notes_html = re.sub(r'^\s*<(?:h1|h2)\b[^>]*>.*?</(?:h1|h2)>\s*', '', notes_html, flags=re.DOTALL | re.IGNORECASE).strip()

    lang_info = resolve_language_info(tech_stack)
    if lang_info.get("engine") == "pyodide":
        # Khối kết quả in ra không được thành sandbox chạy được (bấm Chạy sẽ báo SyntaxError).
        from core.renderers.reading.output_blocks import protect_output_blocks

        know_html, ex_text, notes_html = (protect_output_blocks(t) for t in (know_html, ex_text, notes_html))
    # Mục 2 chỉ hiển thị mã tĩnh: trần 3 khung chạy của trang dành cho 3 ví dụ ở Mục 3.
    know_html = convert_code_to_live_sandbox(know_html, lang_info, force_static=True, sb_prefix="sec2")
    ex_text = convert_code_to_live_sandbox(ex_text, lang_info, force_static=static_code, sb_prefix="sec3")
    notes_html = convert_code_to_live_sandbox(notes_html, lang_info, force_static=True, sb_prefix="sec4")
    if not is_orientation:
        notes_html = label_mistake_code(notes_html)
    know_html = re.sub(r'(<div[^>]*id="line-\d+"[^>]*>)\s*\d+\.\s*', r'\1', know_html)

    refs_items = sanitize_references(data.get("references", []), tech_stack)
    
    ks26_fields = _ks26_payload_fields(data, has_orientation_block)
    if has_orientation_block and not ks26_fields["orientation_parts"]:
        print(f"  [Reading Creator Warning] {lesson_id} là lesson đầu môn nhưng câu trả lời thiếu khối định hướng (orientation_parts).")

    json_payload = {
        "section_titles": {
            "sec1": section1_title,
            "sec2": section2_title,
            "sec3": "Sản phẩm cuối môn & Lộ trình học tập" if is_orientation else "Các ví dụ ứng dụng thực tiễn",
            "sec4": "Tổng kết & Lưu ý khi bắt đầu môn học" if is_orientation else "Tổng kết bài học & Các lỗi thường gặp",
            "sec5": "Tài liệu tham khảo & Câu hỏi ôn tập"
        },
        "sec1_html": prob_html,
        "sec1_visual_html": sec1_visual_html,
        "sec2_html": know_html,
        "sec3_html": ex_text,
        "sec4_html": notes_html,
        "context_image_url": context_img_url,
        "reference_links": refs_items,
        "show_visualizer": False,
        "self_test_questions": data.get("self_test_questions", []),
        **ks26_fields,
    }
    metadata = {
        "lesson_title": lesson_title,
        "tech_stack": tech_stack,
        "session_id": session_id,
        "lesson_id": lesson_id,
        "course_name": course_name,
        "is_orientation": is_orientation,
    }
    full_html = assemble_reading_html(json_payload, metadata)

    # Kiểm định phạm vi kiến thức nay do core/scope_gate.py đảm nhiệm, gọi từ
    # pipeline_html_production — nơi có thể SINH LẠI bài đọc khi vi phạm. Bản audit cũ
    # nằm ở đây chỉ in cảnh báo ra console rồi vẫn xuất bản như thường.

    print(f"  [Success] Compiled SSOT Master Reading HTML via Jinja2 Engine for {session_id} - {lesson_id}")
    return full_html

def html_writer_agent(state: AgentState) -> AgentState:
    """LangGraph Agent wrapper for Reading HTML SSOT generation."""
    session_id = state.get("session_id", "Session 01")
    lesson_id = state.get("lesson_id", "")
    core_ssot = state.get("core_ssot", {})
    lesson_title = core_ssot.get("session_title", "Course Session")
    lesson_details = core_ssot.get("lesson_details", "")
    expected_output = core_ssot.get("expected_output", "")
    tech_stack = require_tech_stack(state, "html_writer_agent")
    
    from agents.creator_agents import get_lesson_dir
    html_sub = None
    try:
        # KHÔNG ghi placeholder lên reading.html: nếu lần sinh này lỗi thì bản cũ (đã duyệt hoặc
        # chỉnh tay) đã mất. Tệp chỉ được ghi một lần, sau khi có nội dung mới hoàn chỉnh.
        lesson_dir = get_lesson_dir(state)
        html_sub = lesson_dir / folder_name("reading")
        html_sub.mkdir(parents=True, exist_ok=True)
    except Exception:
        pass

    html_content = generate_reading_html(
        session_id=session_id,
        lesson_id=lesson_id,
        lesson_title=lesson_title,
        lesson_details=lesson_details,
        expected_output=expected_output,
        tech_stack=tech_stack,
        state=state
    )
    
    try:
        from core.reading_html_sanitizer import sanitize_reading_html
        html_content, _ = sanitize_reading_html(html_content)
    except Exception as e:
        print(f"  [Reading Creator] Warning: could not sanitize reading HTML: {e}")

    state["html_content"] = html_content
    state["reading_material"] = html_content
    # Chỉ reviewer mới được chuyển sang APPROVED. Đặt APPROVED ngay khi sinh khiến
    # vòng duyệt coi bản vừa bị từ chối là "đã duyệt" và nhận nó không review lại.
    state.setdefault("artifacts_status", {})["html"] = ArtifactStatus.PENDING
    
    if html_sub:
        try:
            with open(html_sub / "reading.html", "w", encoding="utf-8") as f:
                f.write(html_content)
        except Exception:
            pass
            
    return state

# Stub helpers for compatibility
def unwrap_svg_and_diagrams(html_str: str) -> str:
    return html_str

def render_table(headers: List[str], rows: List[List[str]]) -> str:
    return ""

def force_center_media(html_str: str) -> str:
    return html_str

def ensure_comparison_table(html_str: str) -> str:
    return html_str

def ensure_problem_scene_image(html_str: str) -> str:
    return html_str

__all__ = [
    "generate_reading_html",
    "html_writer_agent",
    "classify_reading_type",
    "convert_markdown_to_html",
    "ensure_sentence_ending_period",
    "slugify_id",
    "guard_svg_syntax",
    "sanitize_mermaid_code",
    "guard_mermaid_syntax",
    "LANGUAGE_MAPPING_REGISTRY",
    "resolve_language_info",
    "get_clean_language_name",
    "highlight_code_syntax",
    "convert_code_to_live_sandbox",
    "generate_fallback_visualizer_steps",
    "build_domain_adaptive_visualizer",
    "validate_scope_boundary",
    "sanitize_llm_json_text",
    "sanitize_references",
    "sanitize_html_tags_and_italics",
    "inject_subheading_ids",
    "clean_stray_chars",
    "ensure_html",
    "extract_2tier_toc",
    "unwrap_svg_and_diagrams",
    "render_table",
    "force_center_media",
    "ensure_comparison_table",
    "ensure_problem_scene_image"
]
