"""
core/renderers/reading/lesson_classifier.py
Reading Material Lesson Type Classifier and Pedagogical Routing Guidelines.
"""

from typing import Dict, Any

def orientation_prompt_guideline(lesson_title: str) -> str:
    """Hướng dẫn viết bài đọc định hướng, dùng chung cho mọi môn (không gắn công cụ/công nghệ cụ thể)."""
    return (
        f"Author an ORIENTATION LESSON reading for the lesson '{lesson_title}'.\n"
        "Cover, in this order and in plain language:\n"
        "1. Course overview & learning roadmap ('Tổng quan nội dung & Lộ trình môn học'): course modules and milestones as a timeline or a structured list.\n"
        "2. Learning method & prerequisites ('Phương pháp học tập & Kiến thức tiền đề'): how to study this course, the AI-usage policy stated in the PM details (if any), and prerequisite knowledge.\n"
        "3. Final product of the course ('Sản phẩm cuối môn'): what students will build/deliver, its features and evaluation outcomes.\n"
        "PM COVERAGE MANDATE: every concept listed in the PM 'Curriculum Details' (for example an introductory definition and why it matters) MUST be explained at a conceptual level with everyday examples, tables or diagrams — never skip a PM point.\n"
        "STRICT DIRECTIVES:\n"
        "- ABSOLUTELY FORBIDDEN to generate code demo snippets, executable sandboxes, step-by-step code execution visualizers (no Section 2.4 simulator), or empty code blocks for this lesson.\n"
        "- Flexible sub-headings allowed (do NOT force the 3 progressive code examples of a programming lesson).\n"
        "- Use 100% Accented Vietnamese for text and 2D Flat Vector Infographics/Timeline visual components."
    )


def classify_reading_type(
    lesson_title: str, lesson_details: str, session_kind: str = "", is_first_lesson: bool = False
) -> Dict[str, str]:
    """Classify a lesson's reading type and return metadata including prompt_guideline.
    Called by common_utils.py and generators to route LLM prompt generation.
    MUST always include: type, name, prompt_guideline.

    "Có phải bài định hướng không" do core.session_types.is_orientation_lesson quyết
    định — cùng nguồn với reviewer và validator. Không giữ bản sao danh sách tín hiệu
    riêng ở đây nữa: hai bản sao trôi khỏi nhau là cùng một bài bị sinh như bài lập
    trình nhưng lại bị kiểm như bài định hướng.
    """
    from core.session_types import is_orientation_lesson

    lesson_title = lesson_title or ""
    lesson_details = lesson_details or ""
    text_to_check = (lesson_title + " " + lesson_details).lower()

    if is_orientation_lesson(lesson_title, lesson_details, session_kind, is_first_lesson):
        return {
            "type": "ORIENTATION_LESSON",
            "name": lesson_title,
            "prompt_guideline": orientation_prompt_guideline(lesson_title),
        }

    coding_keywords = ["python", "javascript", "c++", "cpp", "java", "sql", "react", "html", "css", "c#", "typescript", "programming", "code", "syntax", "array", "variable", "loop", "function", "struct", "class", "pointer", "oop"]
    
    is_coding = any(kw in text_to_check for kw in coding_keywords)
    
    if is_coding:
        return {
            "type": "CODING_LESSON",
            "name": lesson_title,
            "prompt_guideline": (
                "Author a programming/code-based lesson. Focus on syntax anatomy, RAM/Stack diagrams, "
                "side-by-side good/bad practice code blocks, and executable code snippets that run in the interactive playground. "
                "Enforce case-sensitive naming conventions (camelCase/snake_case) in English, and clear Vietnamese output for explanation text."
            )
        }
    else:
        return {
            "type": "PROCESS_OR_THEORY_LESSON",
            "name": lesson_title,
            "prompt_guideline": (
                "Author a process, tool, setup, or theoretical/management lesson (e.g. Git, Agile/Scrum, Excel, System Design, UML). "
                "DO NOT force code sandboxes or code files if not applicable. Instead, focus on Mermaid process workflows (flowchart/sequence), "
                "comparison matrix tables, step-by-step UI guides, configuration file templates, or terminal command sequences. "
                "Ensure logical flowcharts and operational lifecycle diagrams are present."
            )
        }
