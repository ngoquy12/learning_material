"""Bộ kiểm kịch bản quay video (Video/SCRIPT.md) theo skills/video_script_generator.

Hàm thuần: nhận Markdown và tech_stack, trả danh sách lỗi cụ thể bằng tiếng Việt (rỗng nghĩa là đạt).
Pipeline (core/graph.py) gọi hàm này sau mỗi lần sinh và đưa các lỗi trả lại cho model.
Từ cấm, emoji, thẻ ngoặc vuông lấy từ core/harness/text_rules.py; chuẩn mã lấy từ core/code_style.py.
Không dùng find_all_caps: tiêu đề "PHẦN 1 — MỞ ĐẦU" viết hoa là bắt buộc của khung.
"""
from __future__ import annotations

import re
from typing import List, Optional

from core.code_style import find_code_style_issues, fence_language
from core.harness.text_rules import find_banned_words, find_bracket_tags, find_emoji

# Thời lượng: một quy tắc duy nhất cho skill, checklist, prompt và bộ kiểm này.
# Lý tưởng 3-7 phút; đo trên 32 kịch bản thật thì thời lượng nằm trong 5:15-9:30 nên trần cứng đặt 10 phút.
VIDEO_MIN_MINUTES = 3
VIDEO_IDEAL_MAX_MINUTES = 7
VIDEO_MAX_MINUTES = 10

OPENING_PREFIX = (
    "Chào mừng các em đã quay trở lại với hệ thống Elearning của Rikkei Education, "
    "trong nội dung bài học này, chúng ta sẽ cùng nhau tìm hiểu về"
)
CLOSING_LINE = "Cảm ơn các em đã theo dõi, hẹn gặp lại trong các bài học tiếp theo."

_PART_HEADINGS = (
    (r"^#{2,3}\s*PH[ẦA]N\s*1\b", "PHẦN 1 — MỞ ĐẦU"),
    (r"^#{2,3}\s*PH[ẦA]N\s*2\b", "PHẦN 2 — NỘI DUNG CHÍNH"),
    (r"^#{2,3}\s*PH[ẦA]N\s*3\b", "PHẦN 3 — KẾT LUẬN"),
)
_SCENE_HEADING = re.compile(r"^#{2,4}\s*Phân cảnh\b.*$", re.M | re.I)
_TIME_RANGE = re.compile(r"(\d{1,2}):(\d{2})\s*[-–—]\s*(\d{1,2}):(\d{2})")
_FENCE_BLOCK = re.compile(r"^[ \t]*```([^\n`]*)\n(.*?)\n[ \t]*```[ \t]*$", re.M | re.S)
_NON_PROGRAM_FENCES = {"", "text", "txt", "plain", "bash", "shell", "sh", "console", "mermaid", "markdown", "md", "output"}
_SOURCE_REFERENCE = re.compile(
    r"slide\s*(?:số\s*)?\d+|slide\s+(?:trước|tiếp|này|vừa rồi)|như đã thấy ở|theo tài liệu|trong bài đọc|"
    r"theo bài đọc|bài đọc (?:trước|vừa rồi)|dựa vào đoạn văn|trong video (?:trước|trên)|đã đề cập ở",
    re.I,
)


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _strip_fences(markdown: str) -> str:
    return _FENCE_BLOCK.sub(" ", markdown)


def estimate_minutes(markdown: str) -> Optional[float]:
    """Tổng thời lượng ước tính (phút) = mốc kết thúc lớn nhất trong các khoảng `mm:ss - mm:ss`; None nếu không có."""
    ends = []
    for m in _TIME_RANGE.finditer(markdown or ""):
        ends.append(int(m.group(3)) * 60 + int(m.group(4)))
    if not ends:
        return None
    return max(ends) / 60.0


def _scene_blocks(markdown: str) -> List[str]:
    heads = list(_SCENE_HEADING.finditer(markdown))
    blocks = []
    for i, head in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(markdown)
        nxt = re.search(r"^##\s*PH[ẦA]N\b", markdown[head.end():end], re.M)
        if nxt:
            end = head.end() + nxt.start()
        blocks.append(markdown[head.start():end])
    return blocks


def validate_video_script(markdown: str, tech_stack: str = "") -> List[str]:
    """Danh sách lỗi của kịch bản; rỗng khi đạt."""
    text = markdown or ""
    if not text.strip():
        return ["Kịch bản rỗng."]
    issues: List[str] = []
    flat = _normalize(text)

    for pattern, label in _PART_HEADINGS:
        if not re.search(pattern, text, re.M | re.I):
            issues.append(f"Thiếu tiêu đề `{label}` (khung bắt buộc gồm PHẦN 1, PHẦN 2, PHẦN 3).")

    if _normalize(OPENING_PREFIX) not in flat:
        issues.append(f"Thiếu câu mở đầu nguyên văn: \"{OPENING_PREFIX} [chủ đề lesson].\"")
    if not flat.rstrip(" \"'*_").endswith(_normalize(CLOSING_LINE)):
        issues.append(f"Thiếu câu kết nguyên văn ở cuối kịch bản: \"{CLOSING_LINE}\"")

    if re.search(r"Kiến thức mở rộng", text, re.I):
        issues.append("Không được có phần \"Kiến thức mở rộng\" ở cuối kịch bản.")

    scenes = _scene_blocks(text)
    if not scenes:
        issues.append("Không có phân cảnh nào (`### Phân cảnh N (mm:ss - mm:ss)`).")
    for i, block in enumerate(scenes, start=1):
        missing = []
        if not _TIME_RANGE.search(block.split("\n", 1)[0]):
            missing.append("khoảng thời lượng mm:ss - mm:ss trong tiêu đề")
        if not re.search(r"Hình ảnh\s*/\s*Hành động", block, re.I):
            missing.append("Hình ảnh/Hành động")
        if not re.search(r"Lời thoại", block, re.I):
            missing.append("Lời thoại")
        if missing:
            issues.append(f"Phân cảnh {i} thiếu: " + ", ".join(missing) + ".")

    minutes = estimate_minutes(text)
    if minutes is None:
        issues.append("Không tính được thời lượng: cần khoảng thời gian mm:ss - mm:ss ở mỗi phân cảnh.")
    elif minutes > VIDEO_MAX_MINUTES:
        issues.append(
            f"Thời lượng ước tính {minutes:.1f} phút vượt tối đa {VIDEO_MAX_MINUTES} phút "
            f"(lý tưởng {VIDEO_MIN_MINUTES}-{VIDEO_IDEAL_MAX_MINUTES}); cắt ý phụ, giữ một vấn đề chính."
        )
    elif minutes < VIDEO_MIN_MINUTES:
        issues.append(f"Thời lượng ước tính {minutes:.1f} phút thấp hơn tối thiểu {VIDEO_MIN_MINUTES} phút.")

    prose = _strip_fences(text)
    banned = find_banned_words(prose)
    if banned:
        issues.append("Chứa từ cấm: " + ", ".join(sorted(set(banned))) + ". Viết lại bằng văn phong kỹ thuật trung tính.")
    if find_emoji(prose):
        issues.append("Chứa emoji hoặc ký tự biểu tượng; bỏ hết.")
    tags = find_bracket_tags(prose)
    if tags:
        issues.append("Chứa thẻ ngoặc vuông viết hoa " + ", ".join(sorted(set(tags))) + "; dùng câu chữ thường (chú thích hành động chỉ in đậm, không viết hoa).")
    refs = sorted({m.group(0).lower() for m in _SOURCE_REFERENCE.finditer(_narration_only(text))})
    if refs:
        issues.append(
            "Lời thoại quy chiếu nguồn trung gian hoặc số slide (" + ", ".join(refs)
            + "); kịch bản phải tự đầy đủ ngữ nghĩa."
        )

    issues.extend(_code_issues(text, tech_stack))
    return issues


def _narration_only(markdown: str) -> str:
    """Phần lời thoại (bỏ dòng Hình ảnh/Hành động, nơi nhắc 'slide' là hợp lệ) và bỏ khối mã."""
    kept = []
    for line in _strip_fences(markdown).split("\n"):
        if re.match(r"\s*\**\s*Hình ảnh\s*/\s*Hành động", line, re.I):
            continue
        kept.append(line)
    return "\n".join(kept)


def _code_issues(markdown: str, tech_stack: str) -> List[str]:
    issues: List[str] = []
    language = fence_language(tech_stack) if tech_stack else ""
    blocks = [(m.group(1).strip().lower(), m.group(2)) for m in _FENCE_BLOCK.finditer(markdown)]
    if language:
        if not any(tag == language for tag, _ in blocks):
            issues.append(f"Thiếu khối mã ```{language} minh họa (cần ít nhất 1 ví dụ mã đúng tech stack).")
        for tag, _ in blocks:
            if tag not in _NON_PROGRAM_FENCES and tag != language:
                issues.append(f"Fence mã gắn nhãn ```{tag}; phải là ```{language} (tên ngôn ngữ, không phải chuỗi tech stack).")
                break
    issues.extend(find_code_style_issues(markdown))
    return issues
