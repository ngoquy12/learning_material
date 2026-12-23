# agents/creators/blueprint_creator.py
from core.llm import call_llm
from core.state import AgentState, require_tech_stack
from agents.creators.common_utils import fix_raw_newlines_in_json_strings, robust_json_parse
from agents.creators.common_utils import get_lesson_dir
import json
import os

def blueprint_creator_agent(state: AgentState) -> AgentState:
    """
    Blueprint Creator Agent:
    Generates a structured intermediate JSON "Blueprint" containing:
    1. A unified real-world scenario (business context)
    2. Explanations and raw snippets of key concepts
    3. Three progressive hands-on coding/scripting examples (3.1, 3.2, 3.3)
    4. Anti-patterns and gotchas (common errors, bad vs good code samples)
    
    This Blueprint serves as the SSOT for derived creator agents (HTML, Quiz, Lab).
    """
    session_id = state.get("session_id", "Session")
    lesson_id = state.get("lesson_id", "")
    core_ssot = state.get("core_ssot", {})
    tech_stack = require_tech_stack(state, "blueprint_creator_agent")
    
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

    lesson_title = core_ssot.get("session_title", "Course Session")
    lesson_details = core_ssot.get("lesson_details", "")
    expected_output = core_ssot.get("expected_output", "")

    # CRITICAL FIX: this agent runs BEFORE the parallel HTML/Lab/Quiz production and its
    # "real_world_scenario" is what those downstream agents anchor on via blueprint_context —
    # previously this agent never received chosen_domain/session_domain at all, so the LLM freely
    # invented a NEW unrelated business scenario for every lesson (confirmed real bug: within the
    # same session, Lesson 01 ended up "Hotel Booking", Lesson 02 "Digital Banking", Lesson 03
    # "Warehouse Management System" — a different domain per lesson instead of one continuous
    # session-wide storyline). Resolving the SAME deterministic session domain here, exactly like
    # reading_creator.py/practical_lab_creator.py do, and forcing the LLM to anchor its scenario on
    # it closes the gap at the earliest point in the pipeline instead of only patching consumers.
    from core.domain_knowledge import get_domain_for_session, format_domain_rules_for_prompt, is_neutral_domain
    session_domain_data = state.get("session_domain") or get_domain_for_session(session_id)
    chosen_domain = state.get("chosen_domain") or session_domain_data.get("name_vi", "Hệ thống Doanh nghiệp")
    domain_prompt_block = format_domain_rules_for_prompt(session_domain_data)

    # Retrieve previous memories from KMA if available to prevent repeating bugs
    try:
        from agents.knowledge_memory_agent import get_relevant_memories_for_creator
        memories_context = get_relevant_memories_for_creator(tech_stack, scope="all", limit=5)
    except Exception:
        memories_context = ""

    from core.course_nature import non_code_of_state
    is_non_code = non_code_of_state({"technology_stack": tech_stack, **state}, lesson_title)

    if is_non_code:
        code_instruction = """CRITICAL NON-CODE / PROCESS & MODELING DIRECTIVE:
- This is a 100% NON-CODING course (Agile/Scrum, Systems Analysis & Design, UML, SDLC, BPMN, ERD, SRS).
- ABSOLUTELY FORBIDDEN to generate ANY programming code (NO Python, NO JavaScript, NO C/Java, NO `def `, NO `print()`, NO code demo functions)!
- All examples, concepts, and gotchas MUST be modeled using:
  * Mermaid Diagrams (flowchart TD, sequenceDiagram, classDiagram, erDiagram)
  * Gherkin Scenarios (Given-When-Then) or User Stories (As a / I want / So that)
  * UML Specifications, Data Flow steps, or Parameter comparison tables
- "raw_code_snippet" and "raw_code" MUST contain ONLY Mermaid syntax (```mermaid ... ```) or Gherkin/Markdown specifications, NEVER programming code!
- "code_bad" and "code_good" MUST describe Anti-pattern Process vs Best Practice Process (e.g. Bad User Story vs Good User Story, or Flawed Sequence Flow vs Correct Sequence Flow)."""
        code_example_guide = "Mã Mermaid biểu đồ luồng/quy trình (```mermaid\\ngraph TD...\\n```) hoặc kịch bản Gherkin/đặc tả Markdown."
        bad_good_guide_bad = "Quy trình/kịch bản/sơ đồ sai (Anti-pattern)"
        bad_good_guide_good = "Quy trình/kịch bản/sơ đồ đúng chuẩn (Best Practice)"
    else:
        code_instruction = f"- Tech Stack: {tech_stack} (Use clean, PEP 8/industry-standard English variable/function naming, Vietnamese comments)."
        code_example_guide = "Mã nguồn đầy đủ có comment tiếng Việt."
        bad_good_guide_bad = "Mã nguồn sai lỗi"
        bad_good_guide_good = "Mã nguồn đúng khắc phục"

    if is_neutral_domain(session_domain_data):
        # --domain none: không có domain doanh nghiệp chung, ví dụ bám nội dung của chính lesson.
        domain_contract = f"""=== EXAMPLE CONTEXT (NO FIXED BUSINESS DOMAIN) ===
{domain_prompt_block}
================================================="""
        scenario_directive = "1. LESSON-GROUNDED SCENARIO: Establish exactly ONE concrete, everyday scenario taken from this lesson's own examples/description in the PM. All progressive examples (3.1, 3.2, 3.3), syntax templates, and gotchas must revolve around this exact scenario and use consistent naming conventions."
    else:
        domain_contract = f"""=== UNIFIED SESSION BUSINESS DOMAIN CONTRACT ===
{domain_prompt_block}
CRITICAL DOMAIN CONSISTENCY MANDATE:
- "real_world_scenario" MUST be a concrete module/feature of this UNIFIED BUSINESS DOMAIN ({chosen_domain}) — NOT a new, independently invented business idea.
- This domain is fixed for the ENTIRE SESSION (all lessons), not just this lesson — every other lesson in this same session anchors on the exact same domain, so this blueprint must read as one more chapter of that same continuous storyline.
- ABSOLUTELY FORBIDDEN to switch to an unrelated domain (e.g. do not invent "digital banking" or "warehouse management" if the unified domain above is hotel booking / e-commerce / etc.).
================================================="""
        scenario_directive = "1. UNIFIED BUSINESS SCENARIO: Establish exactly ONE concrete real-world scenario that is a specific module of the UNIFIED BUSINESS DOMAIN above. All progressive examples (3.1, 3.2, 3.3), syntax templates, and gotchas must revolve around this exact scenario and use consistent naming conventions."

    sys_prompt = f"""You are a Lead Curriculum Architect & Senior Engineer at Rikkei Education.
Your task is to draft a comprehensive, unified learning resource blueprint (Bản phác thảo học liệu) for a single lesson.
This blueprint serves as the single source of truth for the entire lesson's resources (HTML Reading material, Quiz questions, and Hands-on Practical Labs).

{domain_contract}

STRICT DIRECTIVES:
{scenario_directive}
2. PROGRESSIVE DIFFICULTY CONTRACT (BEGINNER-FIRST, SIMPLE -> ADVANCED): "progressive_examples" MUST escalate gradually — 3.1 genuinely minimal, 3.2 adds exactly ONE new layer of complexity, 3.3 is the only one allowed full enterprise complexity. Never invert this order.
3. STRICT KNOWLEDGE SCOPE BOUNDARIES:
   - ALLOWED KNOWLEDGE (Concepts already taught or in current lesson details): {allowed_scope or 'Basic fundamentals up to current lesson'}
   - FORBIDDEN KNOWLEDGE (Future lessons / unlearned advanced concepts): {forbidden_scope or 'Advanced frameworks, DOM, APIs, Async, or classes if not taught yet'}
   - ZERO SCOPE LEAKAGE CONTRACT: ABSOLUTELY FORBIDDEN to use or introduce ANY concept, syntax, function, API, or library from the FORBIDDEN KNOWLEDGE list in the examples, gotchas, or concepts!
   {code_instruction}
4. 100% Vietnamese Explanations: All explanatory texts, requirements, descriptions, and comments must be in 100% Accented Vietnamese (Tiếng Việt có dấu chuẩn sản xuất).
{memories_context}

Generate ONLY a raw JSON object containing the following structure:
{{
  "lesson_slug": "lowercase-hyphen-slug",
  "lesson_title": "Clean Lesson Title (No 'Lesson 0X' prefix)",
  "real_world_scenario": {{
    "name": "Tên kịch bản (ví dụ: Hệ thống Giỏ hàng E-commerce)",
    "description": "Mô tả chi tiết kịch bản doanh nghiệp và bài toán thực tế cần giải quyết xuyên suốt bài học."
  }},
  "key_concepts": [
    {{
      "concept_name": "Tên khái niệm",
      "description": "Giải thích trực quan ngắn gọn về cơ chế hoạt động của khái niệm này.",
      "raw_code_snippet": "{code_example_guide}"
    }}
  ],
  "progressive_examples": [
    {{
      "example_id": "3.1",
      "title": "Ví dụ 3.1: Cơ bản",
      "requirement": "Yêu cầu bài toán thực hành nhỏ.",
      "raw_code": "{code_example_guide}"
    }},
    {{
      "example_id": "3.2",
      "title": "Ví dụ 3.2: Nâng cấp nghiệp vụ",
      "requirement": "Yêu cầu nghiệp vụ bổ sung để nâng cấp độ khó.",
      "raw_code": "{code_example_guide}"
    }},
    {{
      "example_id": "3.3",
      "title": "Ví dụ 3.3: Ứng dụng thực tế doanh nghiệp",
      "requirement": "Yêu cầu nghiệp vụ phức tạp hơn xử lý lỗi/edge cases cấp doanh nghiệp.",
      "raw_code": "{code_example_guide}"
    }}
  ],
  "gotchas_and_errors": [
    {{
      "error_name": "Lỗi thường gặp",
      "explanation": "Giải thích chi tiết tại sao lỗi xảy ra và ảnh hưởng thế nào.",
      "code_bad": "{bad_good_guide_bad}",
      "code_good": "{bad_good_guide_good}"
    }}
  ]
}}
Return only raw JSON.
"""

    user_prompt = f"""Author a structured lesson blueprint for:
Lesson Topic: {lesson_id} - {lesson_title}
Curriculum Details: {lesson_details}
Expected Outcomes / Deliverables: {expected_output}
Allowed Scope: {allowed_scope or 'Fundamentals'}
Forbidden Scope (DO NOT USE): {forbidden_scope or 'Future advanced concepts'}
"""

    print(f"\n[Blueprint Creator] ✏️ Đang sinh bản phác thảo JSON Blueprint cho {session_id} - {lesson_id}...")

    try:
        res = call_llm(
            sys_prompt, user_prompt,
            json_mode=True,
            agent_name="Blueprint_Creator",
            session_id=session_id,
            lesson_id=lesson_id
        )
        if res:
            cleaned = res.strip()
            f_b = cleaned.find("{")
            l_b = cleaned.rfind("}")
            if f_b != -1 and l_b != -1:
                cleaned = cleaned[f_b:l_b+1].strip()
            cleaned = fix_raw_newlines_in_json_strings(cleaned)
            parsed = robust_json_parse(cleaned)
            
            if parsed.get("real_world_scenario") and parsed.get("progressive_examples"):
                state["lesson_blueprint"] = parsed
                print(f"  [Blueprint Creator] ✅ Đã tạo xong Blueprint cho {lesson_id}!")
                
                # Write to disk as draft
                try:
                    lesson_dir = get_lesson_dir(state)
                    blueprint_sub = lesson_dir / "Blueprint"
                    blueprint_sub.mkdir(parents=True, exist_ok=True)
                    with open(blueprint_sub / "lesson_blueprint.json", "w", encoding="utf-8") as f:
                        json.dump(parsed, f, ensure_ascii=False, indent=2)
                except Exception as disk_err:
                    print(f"  [Blueprint Creator Warning] Không ghi được blueprint nháp lên đĩa: {disk_err}")
                
                return state
    except Exception as e:
        print(f"  [Blueprint Creator Error] Tạo blueprint bằng LLM lỗi: {e}")

    # LLM không trả được blueprint hợp lệ: KHÔNG tạo blueprint giả (ví dụ "# Fallback code").
    # Bài đọc và quiz đều chạy được khi không có blueprint (rơi về master_content), nên để
    # trống và ghi nhật ký còn tốt hơn đưa ví dụ rỗng vào bài.
    state.pop("lesson_blueprint", None)
    state.setdefault("review_logs", []).append(
        {"source": "Blueprint_Creator", "feedback": "Không sinh được blueprint hợp lệ; các bước sau dùng master_content."}
    )
    return state
