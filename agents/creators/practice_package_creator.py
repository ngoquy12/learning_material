"""Bộ bài tập của session thực hành: 5 GÓI bài tập (đề, tiêu chí chấm, starter, đáp án mẫu, hướng dẫn giảng viên), mức 1 -> 5.

Cùng khung gói và cùng cổng nghiệm thu với bài tập về nhà của session lý thuyết (`build_verified_package`: sinh -> ghi thư mục
tạm -> cổng `exercise` chạy pytest thật + soát định danh tiếng Việt, phạm vi kiến thức, chữ ký so với mã nền -> trả lỗi cụ thể
cho model, tối đa 3 lần). Bài sinh lần lượt; bài sau nhận đáp án mẫu của các bài trước làm mã nền để cả buổi dùng chung một
bộ hàm. Domain trung tính (`--domain none`) thì không gán bối cảnh doanh nghiệp. Quy tắc cho model nằm ở
skills/exercise_generator/SKILL.md (khối PIPELINE-RULES) và skills/practice_session_generator/SKILL.md.
"""
from __future__ import annotations

import re
import shutil
from datetime import datetime
from pathlib import Path
from typing import Callable, Dict, List, Optional

from agents.creators.exercise_package_creator import (
    ExercisePackage,
    build_verified_package,
    package_supported,
    shared_base_from_package,
    write_exercise_package,
    write_manual_review_file,
)
from agents.creators.homework_creator import slugify_vietnamese
from core.course_layout import folder_name
from core.domain_knowledge import is_neutral_domain

EXERCISE_DIR = folder_name("practice_exercises")
# (nhãn hiển thị, tiền tố thư mục, cấu trúc gói của exercise_package.j2)
PRACTICE_LEVELS = (
    ("Cơ bản 1", "co_ban_1", "co_ban"),
    ("Cơ bản 2", "co_ban_2", "chuyen_sau"),
    ("Nâng cao 1", "nang_cao_1", "chuyen_sau"),
    ("Phân tích 1", "phan_tich_1", "phan_tich"),
    ("Sáng tạo 1", "sang_tao_1", "sang_tao"),
)
LEVEL_NAMES = {"co_ban": "Cơ bản", "chuyen_sau": "Nâng cao", "phan_tich": "Phân tích", "sang_tao": "Sáng tạo"}

LLMFactory = Callable[[int], Callable[[str, str], str]]


def folder_name(idx: int, prefix: str, pkg: ExercisePackage) -> str:
    slug = slugify_vietnamese(pkg.title or "", max_words=6) or "bai_tap"
    return f"{idx}_{prefix}_{slug}"


def requirements_for(session_requirements: str, idx: int, total: int) -> str:
    """Yêu cầu của PM cho cả bộ, và yêu cầu mà bài `idx` phải đảm nhận (chia vòng tròn để mọi yêu cầu có ít nhất một bài)."""
    items = [p.strip(" .") for p in re.split(r"[;\n]", session_requirements or "") if p.strip(" .")]
    if not items:
        return ""
    focus = items[(idx - 1) % len(items)]
    lines = [f"- {item}" for item in items]
    return ("The 5 exercises of this practice session together cover every requirement below:\n" + "\n".join(lines)
            + f"\nThis exercise ({idx} of {total}) must cover: {focus}. When a requirement asks to check or fix what an AI "
            "produced, the brief shows that AI output (code or analysis) verbatim, with its mistakes, and the task is to verify "
            "it with tests or measurements and correct it.")


def archive_legacy_exercises(exercise_dir: Path, archive_root: Path) -> Optional[Path]:
    """Chuyển bộ bài tập dạng cũ (chỉ đề + tiêu chí, không starter) ra khỏi thư mục học liệu; trả nơi lưu."""
    if not exercise_dir.is_dir() or not any(exercise_dir.iterdir()):
        return None
    target = archive_root / f"{exercise_dir.parent.name}_{datetime.now():%Y%m%d_%H%M%S}"
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(exercise_dir), str(target))
    return target


def generate_practice_suite(
    session_id: str,
    session_title: str,
    session_dir: Path,
    tech_stack: str,
    previous_lessons_text: str = "",
    forbidden_scope: str = "",
    allowed_scope: str = "",
    chosen_domain: str = "",
    llm_factory: Optional[LLMFactory] = None,
    archive_root: Optional[Path] = None,
    session_requirements: str = "",
) -> List[Dict[str, object]]:
    """Sinh và ghi 5 gói bài tập vào `<session_dir>/Bài tập/`; bài chưa đạt cổng được liệt kê trong `can_duyet_tay.md`.

    `llm_factory(idx)` trả hàm `llm(system_prompt, user_prompt) -> str` cho bài `idx`; mặc định gọi `core.llm.call_llm`.
    Trả danh sách `{idx, folder, issues, attempts}`.
    """
    if not package_supported(tech_stack, session_title):
        raise ValueError(f"Chưa có bộ chạy test cho tech stack `{tech_stack}`")
    domain = "" if (not chosen_domain or is_neutral_domain(chosen_domain)) else chosen_domain
    exercise_dir = Path(session_dir) / EXERCISE_DIR
    if archive_root is not None:
        archive_legacy_exercises(exercise_dir, Path(archive_root))
    exercise_dir.mkdir(parents=True, exist_ok=True)

    results: List[Dict[str, object]] = []
    review_items: List[dict] = []
    base: Dict[str, str] = {}
    for idx, (label, prefix, pdf_level) in enumerate(PRACTICE_LEVELS, 1):
        llm = llm_factory(idx) if llm_factory else _default_llm(session_id, idx)
        pkg = build_verified_package(
            session_id, session_title, tech_stack, previous_lessons_text, idx, LEVEL_NAMES[pdf_level], pdf_level,
            forbidden_scope, allowed_scope=allowed_scope, chosen_domain=domain, llm=llm,
            shared_base=dict(base) or None, label=label, exercise_kind="Practice Exercise (in-class practice session)",
            session_requirements=requirements_for(session_requirements, idx, len(PRACTICE_LEVELS)),
        )
        if not (pkg.brief_md and pkg.criteria_md and pkg.starter_files and pkg.solution_files):
            review_items.append({"idx": idx, "title": pkg.title or label, "issues": pkg.issues or ["Gói rỗng"], "warnings": pkg.warnings})
            results.append({"idx": idx, "folder": None, "issues": pkg.issues, "attempts": pkg.attempts})
            continue
        name = folder_name(idx, prefix, pkg)
        write_exercise_package(pkg, exercise_dir, name)
        base.update(shared_base_from_package(pkg))
        review_items.append({"idx": idx, "title": pkg.title, "folder": name, "issues": list(pkg.issues), "warnings": list(pkg.warnings)})
        results.append({"idx": idx, "folder": name, "issues": list(pkg.issues), "attempts": pkg.attempts})
        print(f"  [Practice] Bài {idx} ({label}): {'đạt cổng' if not pkg.issues else f'{len(pkg.issues)} lỗi, cần duyệt tay'} sau {pkg.attempts} lần")
    write_manual_review_file(exercise_dir, review_items)
    return results


def _default_llm(session_id: str, idx: int) -> Callable[[str, str], str]:
    from core.llm import call_llm

    def llm(system_prompt: str, user_prompt: str) -> str:
        return call_llm(system_prompt=system_prompt, user_prompt=user_prompt,
                        agent_name=f"Practice_Package_Ex_{idx}", session_id=session_id)

    return llm
