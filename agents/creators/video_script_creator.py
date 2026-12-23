import os
from core.exceptions import GenerationError
from core.reading_budget import READING_CONTEXT_CHARS
from core.lesson_summary import approved_reading_text
from core.state import AgentState, require_tech_stack
from core.llm import call_llm
from core.utils.text_sanitizer import strip_markdown_fence
from agents.creators.common_utils import get_lesson_content, log_agent_tokens

from core.prompts import render_prompt
from core.retry_feedback import retry_feedback_block
from core.session_types import is_orientation_lesson
from core.domain_knowledge import get_domain_for_session, format_domain_rules_for_prompt
from core.validators.video_script_validator import (
    VIDEO_IDEAL_MAX_MINUTES,
    VIDEO_MAX_MINUTES,
    VIDEO_MIN_MINUTES,
)

# Dạng bài của kịch bản video (skills/video_script_generator): một trong ba, do mã quyết định, model không tự đoán.
LESSON_TYPE_INTRO = "Giới thiệu"
LESSON_TYPE_THEORY = "Lý thuyết"
LESSON_TYPE_PRACTICE = "Thực hành"
_PRACTICE_SIGNALS = ("thực hành", "bài toán thực tế", "practice", "hands-on", "lab")


def classify_video_lesson_type(
    lesson_title: str, lesson_details: str = "", session_kind="", is_first_lesson: bool = False
) -> str:
    """Giới thiệu nếu là bài định hướng (cùng nguồn với bài đọc), Thực hành nếu tiêu đề nêu thực hành, còn lại Lý thuyết."""
    if is_orientation_lesson(lesson_title, lesson_details, session_kind, is_first_lesson):
        return LESSON_TYPE_INTRO
    title = (lesson_title or "").lower()
    if any(sig in title for sig in _PRACTICE_SIGNALS):
        return LESSON_TYPE_PRACTICE
    return LESSON_TYPE_THEORY


def _load_system_prompt(
    tech_stack: str,
    session_id: str = "",
    session_title: str = "",
    chosen_domain: str = "",
    forbidden_scope: str = "",
    allowed_scope: str = "",
    lesson_type: str = LESSON_TYPE_THEORY,
) -> str:
    """Loads system prompt from Jinja2 template via PromptManager."""
    session_domain_data = get_domain_for_session(session_id, session_title, chosen_domain or "")
    active_domain = chosen_domain or session_domain_data.get("name_vi", "")
    domain_prompt_block = format_domain_rules_for_prompt(session_domain_data) if active_domain else ""
    # Khối quy tắc của skill video_script_generator được render_prompt gắn vào cuối prompt (core/prompts.py).
    return render_prompt("video_script_system.j2", {
        "tech_stack": tech_stack,
        "chosen_domain": active_domain,
        "domain_prompt_block": domain_prompt_block,
        "forbidden_scope": forbidden_scope,
        "allowed_scope": allowed_scope,
        "lesson_type": lesson_type,
    })


def video_script_creator_agent(state: AgentState) -> AgentState:
    """
    Video Script Creator Agent:
    Soạn kịch bản quay video cấp Lesson (kết hợp lời thoại teleprompter + chú thích hình ảnh/hành
    động theo từng phân cảnh), neo theo skill `video_script_generator`, xuất Markdown lưu vào
    state['video_script_markdown'].
    """
    session_id = state.get("session_id", "Session 01")
    lesson_id = state.get("lesson_id", "")
    tech_stack = require_tech_stack(state, "video_script_creator_agent")

    core_ssot = state.get("core_ssot", {})
    lesson_title = core_ssot.get("session_title") or core_ssot.get("lesson_title") or lesson_id or session_id
    lesson_details = core_ssot.get("lesson_details", "")
    expected_output = core_ssot.get("expected_output", "")

    print(f"\n[Video_Script_Agent] Soạn kịch bản quay video cho {session_id} - {lesson_id}: {lesson_title}")

    content = state.get("lesson_content")
    if not content:
        content = get_lesson_content(
            session_id=session_id,
            lesson_id=lesson_id,
            lesson_title=lesson_title,
            lesson_details=lesson_details,
            expected_output=expected_output,
            attempt_num=1,
            core_ssot=core_ssot,
            state=state
        )

    problem_text = content.get("problem", "") if isinstance(content, dict) else ""
    analysis_text = content.get("analysis", "") if isinstance(content, dict) else ""
    solution_text = content.get("solution", "") if isinstance(content, dict) else ""
    example_text = content.get("example", "") if isinstance(content, dict) else ""
    summary_text = content.get("summary", "") if isinstance(content, dict) else ""

    _reading = approved_reading_text(state)
    full_article_context = _reading or f"{problem_text}\n\n{analysis_text}\n\n{solution_text}\n\n{example_text}\n\n{summary_text}".strip()

    chosen_domain = state.get("chosen_domain", "")
    forbidden_scope = state.get("forbidden_scope", "")
    allowed_scope = state.get("allowed_scope", "")

    lesson_type = classify_video_lesson_type(
        lesson_title, lesson_details, state.get("session_kind", ""), state.get("is_first_lesson", False)
    )
    print(f"  [Video_Script_Agent] Dạng bài: {lesson_type}")

    system_prompt = _load_system_prompt(
        tech_stack,
        session_id=session_id,
        session_title=lesson_title,
        chosen_domain=chosen_domain,
        forbidden_scope=forbidden_scope,
        allowed_scope=allowed_scope,
        lesson_type=lesson_type,
    )

    user_prompt = f"""Write the complete Video Shooting Script for:
- Session: {session_id}
- Lesson: {lesson_id} - {lesson_title}
- Target Tech Stack: {tech_stack}
- Lesson type: {lesson_type}
- Expected Learning Outcome: {expected_output or 'N/A'}

=== LESSON READING ARTICLE CONTENT (source material to base narration on) ===
{full_article_context[:READING_CONTEXT_CHARS]}

Follow the exact SCRIPT.md structure and all mandatory rules from the skill rules block at the end of
the system prompt (duration: ideal {VIDEO_MIN_MINUTES}-{VIDEO_IDEAL_MAX_MINUTES} minutes, never above {VIDEO_MAX_MINUTES}).
{retry_feedback_block(state, "video_script")}"""

    response_str = call_llm(
        system_prompt,
        user_prompt,
        json_mode=False,
        agent_name="Video_Script_Agent",
        session_id=session_id,
        lesson_id=lesson_id
    )

    if not (response_str and response_str.strip()):
        # Không ghi câu báo lỗi vào SCRIPT.md: pipeline sẽ coi file đó là kịch bản đã duyệt.
        raise GenerationError(f"Không sinh được kịch bản video cho {lesson_id or lesson_title}.")
    video_script_markdown = strip_markdown_fence(response_str)

    state["video_script_markdown"] = video_script_markdown
    log_agent_tokens("Video_Script_Agent", state, video_script_markdown)
    return state
