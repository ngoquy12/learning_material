"""
core/renderers/reading_renderer.py
Enterprise Reading Material Renderer Engine (Jinja2 + Domain Component Registry)
Converts structured LLM JSON payloads into 100% gold-standard HTML matching templates/reading.html.
"""

import os
import json
import re
import html
from pathlib import Path
from typing import Dict, Any, List, Optional
import jinja2

from core.renderers.reading.code_guard import escape_inline
from core.renderers.reading.html_sanitizer import strip_wrapping_fence
from core.renderers.reading.ks26_blocks import render_example_cards, render_learn_with_ai, render_orientation
from core.renderers.reading.ks26_design import apply_ks26_design, eyebrow_text
from core.tech_language import is_script_framework_only, normalize_stack, primary_language
from core.utils.text_match import has_any_term

# Directory containing templates
TEMPLATES_HTML_DIR = Path(__file__).resolve().parent.parent.parent / "templates" / "html"
TEMPLATES_ROOT_DIR = Path(__file__).resolve().parent.parent.parent / "templates"

def load_code_editor_indent_js() -> str:
    """Ma JS thut le (Tab/Enter/Backspace) dung chung cho trinh soan code trong trang (templates/html/code_editor_indent.js)."""
    return (TEMPLATES_HTML_DIR / "code_editor_indent.js").read_text(encoding="utf-8")

class ReadingTemplateRenderer:
    """Master Jinja2 Renderer for Reading Materials."""

    def __init__(self):
        self.env = jinja2.Environment(
            loader=jinja2.FileSystemLoader([str(TEMPLATES_HTML_DIR), str(TEMPLATES_ROOT_DIR)]),
            autoescape=jinja2.select_autoescape(['html', 'xml']),
            trim_blocks=True,
            lstrip_blocks=True
        )
        self.env.globals["code_editor_indent_js"] = load_code_editor_indent_js()

    def render(self, context: Dict[str, Any]) -> str:
        template = self.env.get_template("reading_master.html.j2")
        return template.render(**context)

# Bộ chạy trong trình duyệt theo ngôn ngữ; ngôn ngữ khác chỉ hiển thị tĩnh.
_BROWSER_ENGINES = {"python": "pyodide", "javascript": "js_worker"}

# Nhóm công nghệ không nêu ngôn ngữ nào, xét lần lượt, khớp theo từ nguyên vẹn.
_STACK_GROUPS = (
    (("database", "cơ sở dữ liệu"),
     {"engine_type": "sql_sim", "hljs_languages": ["sql"], "visualizer_type": "sql", "name": "SQL"}),
    (("git", "vcs", "github", "gitlab", "terminal", "bash", "shell", "cli", "cmd", "powershell", "docker", "kubernetes", "devops",
      "linux", "unix"),
     {"engine_type": "static", "hljs_languages": ["bash"], "visualizer_type": "cli"}),
    (("web interface", "frontend", "front-end", "web"),
     {"engine_type": "static", "hljs_languages": ["html", "css"], "visualizer_type": "concept"}),
    (("agile", "scrum", "diagram", "uml", "design", "figma", "figjam", "ui", "ux", "wireframe", "prototype", "heuristics", "canva",
      "copywriting", "word", "excel", "powerpoint", "office", "phân tích", "thiết kế", "kiến trúc", "system analysis",
      "software architecture", "management", "theory", "concept", "process", "tin học", "marketing", "business", "testing", "qa",
      "kiểm thử", "software engineering", "công nghệ phần mềm", "kỹ thuật phần mềm", "programming", "lập trình", "algorithm",
      "algorithms", "data structures", "thuật toán", "ai", "prompting", "prompt", "machine learning", "data science", "nosql",
      "mongodb", "cloud", "aws", "azure", "network", "networking", "mạng máy tính", "security", "embedded", "mobile", "backend"),
     {"engine_type": "static", "hljs_languages": ["plaintext", "markdown"], "visualizer_type": "concept"}),
)


def resolve_domain_engine(tech_stack: str) -> Dict[str, str]:
    """
    Determines engine type, hljs languages, and visualizer type based on tech_stack.
    STRICTLY FORBIDS hardcoded fallback defaults (no fallback to python, java, etc.).
    """
    if not tech_stack or not str(tech_stack).strip():
        raise ValueError("❌ [LỖI THIẾU TECHNOLOGY STACK] resolve_domain_engine: 'tech_stack' bị trống. Hệ thống TUYỆT ĐỐI KHÔNG fallback/hardcode ngầm bất kỳ công nghệ nào. Vui lòng truyền --tech-stack chính xác từ PM.")
    
    lang = primary_language(tech_stack)
    if lang and lang.key == "sql":
        return {"engine_type": "sql_sim", "hljs_languages": ["sql"], "visualizer_type": "sql", "name": "SQL"}
    if lang and lang.key == "html":
        return {"engine_type": "static", "hljs_languages": ["html", "css"], "visualizer_type": "concept", "name": tech_stack}
    if lang:
        # Ngôn ngữ chưa có bộ chạy trong trình duyệt: hiển thị tĩnh đúng ngôn ngữ, không có khung chạy.
        engine = "static" if is_script_framework_only(tech_stack) else _BROWSER_ENGINES.get(lang.key, "static")
        return {"engine_type": engine, "hljs_languages": [lang.key],
                "visualizer_type": "programming", "name": lang.name}

    text = normalize_stack(tech_stack)
    for terms, info in _STACK_GROUPS:
        if has_any_term(text, terms):
            return {**info, "hljs_languages": list(info["hljs_languages"]), "name": info.get("name") or tech_stack}

    # Không âm thầm mặc định về một ngôn ngữ: mọi tech_stack lạ từng bị dựng bằng bộ chạy Python.
    raise ValueError(
        f"❌ [LỖI TECH_STACK CHƯA ĐƯỢC ĐĂNG KÝ] Không nhận ra công nghệ '{tech_stack}'. Hãy truyền --tech-stack nêu rõ ngôn ngữ "
        "hoặc lĩnh vực của môn (ví dụ python/core, java/oop, database/sql, vcs/git, software_testing/qa), hoặc thêm công nghệ mới "
        "vào core/tech_language.py."
    )


def extract_h3_subsections(html_content: str) -> List[Dict[str, str]]:
    """
    Extracts all <h3> subheadings with IDs for TOC generation.
    """
    if not html_content:
        return []
    
    matches = re.findall(r'<h3\s+id="([^"]+)"[^>]*>(.*?)</h3>', html_content, re.DOTALL)
    subsections = []
    for anchor_id, title in matches:
        clean_title = re.sub(r'<[^>]+>', '', title).strip()
        subsections.append({"id": anchor_id, "title": clean_title})
    return subsections


def sanitize_and_repair_dom(raw_html: str) -> str:
    """
    Sanitizes and repairs common HTML structure flaws.
    """
    if not raw_html:
        return ""
    
    return strip_wrapping_fence(raw_html)


def assemble_reading_html(json_payload: Dict[str, Any], metadata: Dict[str, Any]) -> str:
    """
    Master Assembly Function: Combines structured JSON payload + domain visualizers + Jinja2 template.
    STRICTLY FORBIDS hardcoded fallback defaults for tech_stack.
    """
    tech_stack = (metadata.get("tech_stack") if isinstance(metadata, dict) else None) or (json_payload.get("tech_stack") if isinstance(json_payload, dict) else None)
    if not tech_stack or not str(tech_stack).strip():
        raise ValueError("❌ [LỖI THIẾU TECHNOLOGY STACK] assemble_reading_html: 'tech_stack' bị trống trong metadata/payload. Hệ thống TUYỆT ĐỐI KHÔNG fallback/hardcode ngầm bất kỳ công nghệ nào.")
    
    domain_info = resolve_domain_engine(tech_stack)

    lesson_title = metadata.get("lesson_title") or json_payload.get("lesson_title") or "Bài đọc học liệu"
    # Giữ nguyên hành vi cũ (lấy phần sau " - ", bỏ tiền tố "Session 01 - ") rồi mới bỏ tiền tố
    # "Lesson 01"/"Bài 1" nếu còn. Bản chỉ bỏ "Lesson N" làm tiêu đề lộ nguyên "Session 01 - ...".
    lesson_clean_title = lesson_title.split(" - ")[-1] if " - " in lesson_title else lesson_title
    lesson_clean_title = re.sub(r'^(?:Lesson|Bài)\s*\d+[\s:.-]+\s*', '', lesson_clean_title).strip() or lesson_clean_title

    # Section Titles
    sec_titles = json_payload.get("section_titles") or {}

    # Check if sec2_html already contains Section 2.4 visualizer (prevent duplicate injection)
    sec2_raw = json_payload.get("sec2_html", "")
    has_existing_viz = (
        'id="sec-2-4' in sec2_raw
        or 'viz-step-badge' in sec2_raw
        or 'viz-code-display' in sec2_raw
        or 'Mô phỏng cơ chế vận hành từng bước' in sec2_raw
    )

    # Visualizer — the real per-lesson visualizer is built upstream (reading_creator.py via
    # build_domain_adaptive_visualizer) and already inlined into sec2_html by the time it
    # reaches here; this hook only forwards an externally-supplied component, if any, instead
    # of calling the removed generic/hardcoded-Python-fallback generator.
    viz_html = json_payload.get("visualizer_component_html", "") if not has_existing_viz else ""
    show_viz = bool(viz_html) and not has_existing_viz

    # Subsections for TOC navigation (auto-extract from HTML if not provided)
    sec2_subs = json_payload.get("sec2_subsections") or extract_h3_subsections(sec2_raw)
    sec3_subs = json_payload.get("sec3_subsections") or extract_h3_subsections(json_payload.get("sec3_html", ""))

    # Self-test questions JSON serialization for JS handler
    self_test = json_payload.get("self_test_questions") or []
    st_answers = {}
    st_explanations = {}
    for idx, q in enumerate(self_test, 1):
        st_answers[idx] = q.get("correct_idx", 0)
        st_explanations[idx] = escape_inline(q.get("explanation", ""))
    # Mẫu trang không tự thoát ký tự, nên chữ của mô hình phải được thoát ở đây.
    self_test = [q | {"question": escape_inline(q.get("question", "")), "options": [escape_inline(o) for o in q.get("options") or []]}
                 for q in self_test]
    sec_titles = {key: escape_inline(value) for key, value in sec_titles.items()}
    lesson_title, lesson_clean_title = escape_inline(lesson_title), escape_inline(lesson_clean_title)

    # References: chỉ liên kết do mô hình cung cấp; không bịa URL dự phòng (validator đòi liên kết thật ở Mục 5).
    references = [r | {"title": escape_inline(r.get("title", "")), "url": re.sub(r"[\s\"'<>]", "", str(r.get("url", "")))}
                  for r in json_payload.get("reference_links") or []]

    # Buổi khai báo Định hướng giữ trang 5 mục riêng: Mục 3 là sản phẩm cuối môn, không phải 3 ví dụ để tách thẻ.
    sec3_html = json_payload.get("sec3_html", "<p>Ví dụ thực hành đang được cập nhật...</p>")
    if not metadata.get("is_orientation"):
        other_parts = "".join(str(json_payload.get(key) or "") for key in ("sec1_html", "sec1_visual_html", "sec2_html", "sec4_html"))
        taken_ids = re.findall(r'\sid="([^"{]+)"', other_parts + (TEMPLATES_HTML_DIR / "reading_master.html.j2").read_text(encoding="utf-8"))
        sec3_html = render_example_cards(sec3_html, json_payload.get("example_summaries"), taken_ids)

    # Cổng kiểm không có PM: loại trang do nơi sinh ghi lại, không để cổng đoán theo tên thư mục.
    page_kind = "orientation" if metadata.get("is_orientation") else "first-lesson" if metadata.get("is_first_lesson") else "normal"

    context = {
        "tech_stack": tech_stack,
        "page_kind": page_kind + (" non-code" if metadata.get("is_non_code") else ""),
        "lesson_title": lesson_title,
        "lesson_clean_title": lesson_clean_title,
        "engine_type": domain_info["engine_type"],
        "hljs_languages": domain_info["hljs_languages"],
        "section_titles": sec_titles,
        "sec2_subsections": sec2_subs,
        "sec3_subsections": sec3_subs,
        "show_visualizer": show_viz,
        "visualizer_component_html": viz_html,
        "sec1_html": json_payload.get("sec1_html", "<p>Nội dung đang được cập nhật...</p>"),
        "sec1_visual_html": json_payload.get("sec1_visual_html"),
        "sec2_html": sec2_raw or "<p>Nội dung cú pháp đang được cập nhật...</p>",
        "sec3_html": sec3_html,
        "orientation_html": render_orientation(json_payload.get("orientation_parts")),
        "learn_with_ai_html": render_learn_with_ai(json_payload.get("learn_with_ai")),
        "sec4_html": json_payload.get("sec4_html", "<p>Tổng kết đang được cập nhật...</p>"),
        "context_image_url": json_payload.get("context_image_url"),
        "reference_links": references,
        "self_test_questions": self_test,
        "self_test_answers_json": json.dumps(st_answers, ensure_ascii=False),
        # Dấu < viết dạng \\u003c: "</script>" trong lời giải không đóng script của trang.
        "self_test_explanations_json": json.dumps(st_explanations, ensure_ascii=False).replace("<", "\\u003c"),
    }

    renderer = ReadingTemplateRenderer()
    raw_html = renderer.render(context)
    eyebrow = eyebrow_text(metadata.get("course_name", ""), metadata.get("session_id", ""), metadata.get("lesson_id", ""))
    return apply_ks26_design(sanitize_and_repair_dom(raw_html), eyebrow)
