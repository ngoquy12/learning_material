# core/prompts.py
"""
Unified Prompt Management Engine for Elearning Content Factory.
Provides robust Jinja2 template loading, caching, versioning, and context injection
to decouple massive prompt strings from agent business logic.
"""

import os
from pathlib import Path
from typing import Dict, Any, Optional
import jinja2

from core.skills import load_pipeline_rules, rules_block

# Base directories
BASE_DIR = Path(__file__).resolve().parent.parent
TEMPLATES_PROMPT_DIR = BASE_DIR / "templates" / "prompts"
TEMPLATES_PROMPT_DIR.mkdir(parents=True, exist_ok=True)

# Prompt sinh ra mã nguồn: được gắn thêm chuẩn đặt tên / thụt lề / fence (core/code_style.py).
CODE_PRODUCING_PROMPTS = frozenset({
    "reading_master_prompt.j2",
    "homework_creator.j2",
    "exercise_package.j2",
    "mini_project_package.j2",
    "practical_lab_creator.j2",
    "classroom_lecture_section.j2",
    "quiz_creator.j2",
    "reading_questions_system.j2",
})


# Prompt -> skill có khối PIPELINE-RULES được gắn vào cuối prompt (core/skills.py). Mỗi nhóm tài nguyên thêm
# dòng của mình khi skill tương ứng đã có khối quy tắc; test chống lệch kiểm mọi skill trong bảng này.
SKILL_RULES_FOR_PROMPT = {
    "reading_master_prompt.j2": "reading_generator",
    "reading_questions_system.j2": "reading_questions_generator",
    "quiz_creator.j2": "quiz_generator",
    "exercise_package.j2": "exercise_generator",
    "mini_project_package.j2": "mini_project_generator",
    "homework_creator.j2": "exercise_generator",
    "practical_lab_creator.j2": "lab_generator",
    "video_script_system.j2": "video_script_generator",
}


class PromptManager:
    """
    Centralized Prompt Manager that loads, caches, and renders Jinja2 prompt templates.
    """
    _instance: Optional["PromptManager"] = None

    def __init__(self, templates_dir: Optional[Path] = None):
        self.templates_dir = templates_dir or TEMPLATES_PROMPT_DIR
        search_paths = [
            str(TEMPLATES_PROMPT_DIR),
            str(BASE_DIR / "templates"),
            str(BASE_DIR / "templates" / "html"),
            str(BASE_DIR)
        ]
        self._env = jinja2.Environment(
            loader=jinja2.FileSystemLoader(search_paths),
            autoescape=False,  # Prompts are raw text / markdown / JSON specifications
            trim_blocks=True,
            lstrip_blocks=True,
            undefined=jinja2.ChainableUndefined
        )
        self._cache: Dict[str, jinja2.Template] = {}

    @classmethod
    def get_instance(cls) -> "PromptManager":
        """Singleton accessor for PromptManager."""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def render(self, template_name: str, context: Optional[Dict[str, Any]] = None, fallback_text: str = "") -> str:
        """
        Renders a template by its filename (e.g. 'reading_system.j2') with the provided context.
        If the template file is not found, falls back to rendering fallback_text with Jinja2 if provided.
        """
        context = context or {}
        
        # Check cache
        if template_name not in self._cache:
            try:
                template = self._env.get_template(template_name)
                self._cache[template_name] = template
            except jinja2.TemplateNotFound:
                # Try normalized names (e.g. prompts/foo.j2 -> foo.j2 or vice versa)
                alt_name = template_name.replace("prompts/", "") if template_name.startswith("prompts/") else f"prompts/{template_name}"
                try:
                    template = self._env.get_template(alt_name)
                    self._cache[template_name] = template
                except jinja2.TemplateNotFound:
                    if fallback_text:
                        template = self._env.from_string(fallback_text)
                        self._cache[template_name] = template
                    else:
                        raise FileNotFoundError(
                            f"Prompt template '{template_name}' not found in '{self.templates_dir}' and no fallback provided."
                        )
            except Exception as e:
                if fallback_text:
                    template = self._env.from_string(fallback_text)
                    self._cache[template_name] = template
                else:
                    raise e

        rendered = self._cache[template_name].render(**context)
        if os.path.basename(template_name) in CODE_PRODUCING_PROMPTS and context.get("tech_stack"):
            from core.code_style import code_style_prompt_block
            block = code_style_prompt_block(str(context["tech_stack"]))
            if block:
                rendered = f"{rendered}\n\n{block}\n"
        skill = SKILL_RULES_FOR_PROMPT.get(os.path.basename(template_name))
        if skill:
            rules = load_pipeline_rules(skill)
            if rules:
                rendered = f"{rendered}" + chr(10) * 2 + rules_block(skill, rules)
        return rendered

    def render_from_string(self, template_string: str, context: Optional[Dict[str, Any]] = None) -> str:
        """Renders an arbitrary string as a Jinja2 template."""
        context = context or {}
        template = self._env.from_string(template_string)
        return template.render(**context)


def render_prompt(template_name: str, context: Optional[Dict[str, Any]] = None, fallback_text: str = "", **kwargs) -> str:
    """Convenience function to render a prompt template via the default PromptManager singleton."""
    ctx = dict(context or {})
    ctx.update(kwargs)
    if "neutral_domain" not in ctx:
        # --domain none: các mẫu prompt bỏ khối "bám UNIFIED BUSINESS DOMAIN" khi cờ này bật.
        from core.domain_knowledge import is_neutral_domain
        ctx["neutral_domain"] = is_neutral_domain(ctx.get("chosen_domain"))
    return PromptManager.get_instance().render(template_name, ctx, fallback_text)
