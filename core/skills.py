import os

def load_skill_content(skill_name: str) -> str:
    """
    Loads raw markdown content of a skill from the skills directory,
    stripping the YAML frontmatter if present.
    """
    # Try finding inside the local skills folder
    base_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    skill_path = os.path.join(base_path, "skills", skill_name, "SKILL.md")
    
    if not os.path.exists(skill_path):
        return ""
        
    try:
        with open(skill_path, "r", encoding="utf-8") as f:
            content = f.read()
            if content.startswith("---"):
                parts = content.split("---", 2)
                if len(parts) >= 3:
                    return parts[2].strip()
            return content.strip()
    except Exception as e:
        print(f"[Skills Warning] Failed to load skill {skill_name}: {e}")
        return ""


# Khối quy tắc dành cho model nằm ngay trong SKILL.md; phần còn lại của skill là quy trình cho người vận hành.
RULES_BEGIN = "<!-- PIPELINE-RULES:BEGIN -->"
RULES_END = "<!-- PIPELINE-RULES:END -->"
_REPO_SKILLS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "skills")


def _expand_placeholders(rules: str) -> str:
    """Thay {{BANNED_WORDS}} bằng danh sách từ cấm duy nhất của mã (core/harness/text_rules.py)."""
    if "{{BANNED_WORDS}}" in rules:
        from core.harness.text_rules import BANNED_WORDS
        rules = rules.replace("{{BANNED_WORDS}}", ", ".join(BANNED_WORDS))
    if "{{BANNED_PHRASES}}" in rules:
        from core.harness.text_rules import BANNED_PHRASES
        rules = rules.replace("{{BANNED_PHRASES}}", ", ".join(f'"{p}"' for p in BANNED_PHRASES))
    return rules


def load_pipeline_rules(skill_name: str, skills_dir=None) -> str:
    """Nội dung giữa RULES_BEGIN và RULES_END của skill; rỗng nếu skill hoặc khối không có/không đủ cặp dấu."""
    path = os.path.join(str(skills_dir) if skills_dir else _REPO_SKILLS, skill_name, "SKILL.md")
    try:
        with open(path, "r", encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return ""
    start = text.find(RULES_BEGIN)
    if start == -1:
        return ""
    end = text.find(RULES_END, start)
    if end == -1:
        return ""
    return _expand_placeholders(text[start + len(RULES_BEGIN):end].strip())


def rules_block(skill_name: str, rules: str) -> str:
    return f"=== QUY TẮC CỦA SKILL {skill_name} (BẮT BUỘC) ===\n{rules}\n=================================================="


def with_pipeline_rules(prompt: str, skill_name: str, skills_dir=None) -> str:
    """Gắn khối quy tắc của skill vào cuối prompt; không có khối thì trả prompt nguyên vẹn."""
    rules = load_pipeline_rules(skill_name, skills_dir=skills_dir)
    if not rules:
        return prompt
    return f"{prompt}\n\n{rules_block(skill_name, rules)}"
