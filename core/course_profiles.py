"""Hồ sơ nhóm môn (tầng 2 của chuẩn KS26): chọn tệp trong docs/ks26/ho_so_mon theo mã môn hoặc tên môn.

Không suy từ riêng tech_stack: môn Python nhập môn không phải môn thuật toán, mượn hồ sơ là sai chuẩn.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from core.course_layout import normalize_name

PROFILES_DIR = Path(__file__).resolve().parent.parent / "docs" / "ks26" / "ho_so_mon"

_ALGORITHMS = "thuat_toan_python"
_PROFILE_OF_CODE = {
    "301": _ALGORITHMS, "401": _ALGORITHMS,
    "302": "toan_du_lieu",
    **dict.fromkeys(("303", "304", "402", "403", "501", "502"), "ung_dung_ai_llm"),
    "404": "ha_tang_devops",
}
_COURSE_CODE_RE = re.compile(r"(?<![a-z0-9])it[\s-]*(\d{3})(?!\d)")
# So với tên đã bỏ dấu (normalize_name).
_ALGORITHM_NAME_RE = re.compile(r"\b(?:thuat toan|cau truc du lieu)\b")
_PROGRAMMING_NAME_RE = re.compile(r"\b(?:thuat toan|giai thuat|cau truc du lieu|lap trinh|algorithms?|data structures?|programming)\b")
# Mục 5, 7, 8 của hồ sơ dành cho video, thực hành và người vận hành.
_PROMPT_SECTION_RE = re.compile(r"^## [12346]\. .*?(?=^## |\Z)", re.M | re.S)
_VERIFIED_RE = re.compile(r"^Trạng thái:\s*\*\*Đã kiểm chứng\*\*", re.M)


@dataclass(frozen=True)
class CourseProfile:
    name: str
    verified: bool
    prompt_text: str


def _profile_name(tech_stack: str, course_name: str) -> str | None:
    text = normalize_name(course_name or "").replace("_", " ")
    code = _COURSE_CODE_RE.search(text)
    name = _PROFILE_OF_CODE.get(code.group(1)) if code else None
    if name is None and _ALGORITHM_NAME_RE.search(text):
        name = _ALGORITHMS
    if name == _ALGORITHMS and "python" not in (tech_stack or "").lower():
        return None
    return name


def is_programming_course(course_name: str) -> bool:
    """Mã môn thuộc một nhóm môn kỹ thuật, hoặc tên môn nói rõ là môn thuật toán hay lập trình."""
    text = normalize_name(course_name or "").replace("_", " ")
    code = _COURSE_CODE_RE.search(text)
    return bool(code and code.group(1) in _PROFILE_OF_CODE) or bool(_PROGRAMMING_NAME_RE.search(text))


def resolve_profile(tech_stack: str, course_name: str) -> CourseProfile | None:
    """Hồ sơ của môn, hoặc None kèm thông báo khi môn chưa thuộc nhóm nào (không dùng tạm hồ sơ khác)."""
    name = _profile_name(tech_stack, course_name)
    if name is None:
        print(f"  [Hồ sơ môn] Môn '{(course_name or '').strip()}' ({tech_stack}) chưa có hồ sơ nhóm môn: "
              "chỉ áp quy tắc KS26 chung.")
        return None
    text = (PROFILES_DIR / f"{name}.md").read_text(encoding="utf-8")
    verified = bool(_VERIFIED_RE.search(text))
    if not verified:
        print(f"  [Hồ sơ môn] Hồ sơ '{name}' còn là bản nháp: duyệt một lesson thử trước khi sinh hàng loạt.")
    return CourseProfile(name, verified, "\n\n".join(s.strip() for s in _PROMPT_SECTION_RE.findall(text)))
