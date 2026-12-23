"""Gói mini project của buổi mini project: đề, tiêu chí chấm, starter + test công khai, đáp án mẫu, test ẩn, hướng dẫn chấm.

Model trả MỘT khối JSON (templates/prompts/mini_project_package.j2 + khối PIPELINE-RULES của
skills/mini_project_generator/SKILL.md); đề và tiêu chí được ghép tất định từ JSON đó. Gói được ghi vào thư mục tạm và chạy qua
cổng `mini_project` (core/harness/gates/mini_project.py: tĩnh + pytest thật), cộng soát định danh tiếng Việt và phạm vi kiến thức
như gói bài tập; lỗi cụ thể được trả lại cho model, tối đa `MAX_ATTEMPTS` lần. Hết lượt vẫn lỗi thì vẫn ghi bản cuối kèm
`tai_lieu_giang_vien/can_duyet_tay.md`.
"""
from __future__ import annotations

import json
import shutil
import tempfile
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Callable, Dict, List, Optional

from agents.creators.exercise_package_creator import (
    _clean_files,
    _clean_title,
    _coerce_list,
    _is_test_path,
    _normalize_rubric,
    _parse_json,
    _prose,
    _scope_findings,
    _source_findings,
    _strip_marker,
    _write_text,
    _write_tree,
    forbidden_constructs,
    package_supported,
    render_criteria,
)
from core.code_style import fence_language
from core.course_layout import folder_name
from core.domain_knowledge import is_neutral_domain
from core.harness.gates import mini_project as gate
from core.harness.options import VerifyOptions
from core.prompts import render_prompt

MAX_ATTEMPTS = 3
PROJECT_DIR = folder_name("mini_project")
LABEL = "Mini Project"
PROMPT_TEMPLATE = "mini_project_package.j2"
SYSTEM_PROMPT = (
    "Bạn là chuyên gia thiết kế học liệu lập trình của Rikkei Education. Trả về DUY NHẤT một đối tượng JSON hợp lệ "
    "theo đúng lược đồ được yêu cầu, không thêm văn bản ngoài JSON."
)
LLMFn = Callable[[str, str], str]


@dataclass
class MiniProjectPackage:
    title: str
    brief_md: str
    criteria_md: str
    starter_files: Dict[str, str]
    solution_files: Dict[str, str]
    hidden_tests: Dict[str, str]
    guide_md: str
    issues: List[str] = field(default_factory=list)
    attempts: int = 1
    raw_json: str = ""


def submission_folder_name(session_id: str) -> str:
    digits = "".join(ch for ch in str(session_id) if ch.isdigit())
    return f"[Tên Lớp]_[Môn Học]_Session{int(digits):02d}_MiniProject" if digits else "[Tên Lớp]_[Môn Học]_MiniProject"


def _bullets(items) -> str:
    return "\n".join(f"- {_strip_marker(i)}" for i in _coerce_list(items))


def _cell(text) -> str:
    return " ".join(str(text or "").split()).replace("|", "\\|") or "..."


def render_brief(spec: dict, language: str = "python") -> str:
    """Đề 6 mục ### theo skills/mini_project_generator (thứ tự trùng `gate.SECTIONS`)."""
    title = _clean_title(spec.get("title")) or "Mini project"
    features = [f for f in spec.get("features") or [] if isinstance(f, dict)]
    rows = ["| Mã | Chức năng | Module | Hành vi mong đợi |", "| :--- | :--- | :--- | :--- |"]
    rows += [f"| {_cell(f.get('id'))} | {_cell(f.get('name'))} | `{_cell(f.get('module'))}` | {_cell(f.get('description'))} |"
             for f in features]
    milestones = [m for m in spec.get("milestones") or [] if isinstance(m, dict)]
    plan = ["| Thời gian | Mục tiêu | Sản phẩm cuối mốc |", "| :--- | :--- | :--- |"]
    plan += [f"| {_cell(m.get('time'))} | {_cell(m.get('goal'))} | {_cell(m.get('deliverable'))} |" for m in milestones]
    parts = [
        f"## <center>[{LABEL}] {title}</center>", "",
        "### 1. Mục tiêu", "", _bullets(spec.get("objectives")), "",
        "### 2. Bối cảnh & Vấn đề", "", _prose(spec.get("context"), language), "",
        "### 3. Yêu cầu chức năng", "", "\n".join(rows), "",
        "**Ràng buộc kỹ thuật:**", "", _bullets(spec.get("constraints")), "",
        "Khung mã trong `starter/` đã có đủ tên lớp, tên hàm và tham số; giữ nguyên các tên này vì bộ test chấm gọi đúng tên đó. "
        "Chạy `python -m pytest` trong thư mục dự án để kiểm bộ test công khai.", "",
        "### 4. Lựa chọn cấu trúc dữ liệu", "",
        "Trả lời các câu hỏi sau trong tệp `README.md` của bài nộp:", "", _bullets(spec.get("data_structure_questions")), "",
        "### 5. Kế hoạch thực hiện", "", "\n".join(plan), "",
        "### 6. Yêu cầu nộp bài", "", _prose(spec.get("submission"), language), "",
    ]
    return "\n".join(parts).strip() + "\n"


def _render_guide(raw, title: str, language: str) -> str:
    body = _prose(raw, language) or "Chạy test công khai và test ẩn, đối chiếu README với tiêu chí chấm."
    return (f"# Hướng dẫn chấm: {title}\n\n"
            "Chạy toàn bộ test (công khai + ẩn) trên bài nộp: chép `test_an/tests/test_hidden.py` vào thư mục `tests/` của bài "
            "nộp rồi chạy `python -m pytest`.\n\n" + body + "\n")


def _package_from_response(response, *, language: str, session_id: str) -> MiniProjectPackage:
    issues: List[str] = []
    data = _parse_json(response)
    if data is None:
        return MiniProjectPackage("", "", "", {}, {}, {}, "", ["Phản hồi không phải JSON hợp lệ"], raw_json=str(response or "")[:4000])
    title = _clean_title(data.get("title"))
    if not title:
        issues.append("Thiếu `title`")
    for key, low, high in (("features", 4, 7), ("milestones", 3, 5), ("data_structure_questions", 3, 5), ("constraints", 2, 5)):
        n = len(data.get(key) or []) if isinstance(data.get(key), list) else 0
        if not low <= n <= high:
            issues.append(f"`{key}` cần {low}-{high} mục, hiện {n}")
    starter = _clean_files(data.get("starter_files"), "starter_files", issues)
    solution = _clean_files(data.get("solution_files"), "solution_files", issues)
    hidden = _clean_files(data.get("hidden_tests"), "hidden_tests", issues)
    public = {p: c for p, c in solution.items() if _is_test_path(p)} or {p: c for p, c in starter.items() if _is_test_path(p)}
    if not public:
        issues.append("Thiếu `tests/test_public.py` trong starter_files và solution_files")
    starter.update(public)
    solution.update(public)
    if not hidden:
        issues.append("Thiếu `hidden_tests` (`tests/test_hidden.py`)")
    rubric = _normalize_rubric(data.get("rubric_sections"), issues)
    spec = dict(data, title=title, rubric_sections=rubric, level_label=LABEL)
    return MiniProjectPackage(
        title=title, brief_md=render_brief(spec, language), criteria_md=render_criteria(spec),
        starter_files=starter, solution_files=solution, hidden_tests=hidden,
        guide_md=_render_guide(data.get("guide"), title, language), issues=issues,
        raw_json=json.dumps(data, ensure_ascii=False)[:20000],
    )


def write_package(pkg: MiniProjectPackage, project_dir: Path) -> Path:
    folder = Path(project_dir)
    teacher = folder / gate.TEACHER
    _write_text(folder / gate.BRIEF, pkg.brief_md)
    _write_text(folder / gate.CRITERIA, pkg.criteria_md)
    _write_tree(folder / gate.STARTER, pkg.starter_files)
    _write_tree(teacher / gate.SOLUTION, pkg.solution_files)
    _write_tree(teacher / gate.HIDDEN, pkg.hidden_tests)
    _write_text(teacher / gate.GUIDE, pkg.guide_md)
    review = teacher / "can_duyet_tay.md"
    if pkg.issues:
        _write_text(review, "# Mini project cần giảng viên duyệt tay\n\nGói chưa qua cổng nghiệm thu sau "
                    f"{pkg.attempts} lần sinh. Lỗi còn lại:\n\n" + "\n".join(f"- {m}" for m in pkg.issues))
    elif review.is_file():
        review.unlink()
    return folder


def verify_package(folder: Path, *, language: str, forbidden_scope: str, allowed_scope: str) -> List[str]:
    result = gate.check_mini_project(folder, VerifyOptions(runtime=True))
    errors = [f.message for f in result.findings if f.severity == "error"]
    if result.skipped_reason:
        errors.append(f"Chưa kiểm runtime: {result.skipped_reason}")
    from core.harness.brief_test_check import brief_test_mismatches

    tests = [p.read_text(encoding="utf-8", errors="replace")
             for root in (folder / gate.STARTER, folder / gate.TEACHER / gate.HIDDEN) for p in sorted(root.rglob("test_*.py"))]
    errors += brief_test_mismatches((folder / gate.BRIEF).read_text(encoding="utf-8"), tests)
    constructs = forbidden_constructs(forbidden_scope, allowed_scope, language)
    for root, label in ((folder / gate.STARTER, "starter"), (folder / gate.TEACHER / gate.SOLUTION, "dap_an_mau")):
        errors += _source_findings(root, label)
        errors += _scope_findings(root, label, language, constructs)
    return errors


def build_mini_project(
    session_id: str,
    session_title: str,
    tech_stack: str,
    previous_lessons_text: str = "",
    forbidden_scope: str = "",
    allowed_scope: str = "",
    chosen_domain: str = "",
    session_hours: int = 4,
    llm: Optional[LLMFn] = None,
    max_attempts: int = MAX_ATTEMPTS,
    session_requirements: str = "",
) -> MiniProjectPackage:
    """Sinh -> ghi thư mục tạm -> cổng mini_project + định danh + phạm vi -> trả lỗi cho model, tối đa `max_attempts` lần."""
    if not package_supported(tech_stack, session_title):
        raise ValueError(f"Chưa có bộ chạy test cho tech stack `{tech_stack}`")
    language = fence_language(tech_stack)
    domain = "" if (not chosen_domain or is_neutral_domain(chosen_domain)) else chosen_domain
    llm = llm or _default_llm(session_id)
    previous_json, previous_errors = "", None
    pkg: Optional[MiniProjectPackage] = None
    for attempt in range(1, max(1, max_attempts) + 1):
        user_prompt = render_prompt(PROMPT_TEMPLATE, {
            "session_id": session_id, "session_title": session_title, "tech_stack": tech_stack, "language": language,
            "session_hours": session_hours, "previous_lessons_text": previous_lessons_text,
            "forbidden_scope": forbidden_scope, "allowed_scope": allowed_scope, "chosen_domain": domain,
            "neutral_domain": not domain, "submission_folder": submission_folder_name(session_id),
            "session_requirements": session_requirements,
            "previous_json": (previous_json or "")[:16000], "previous_errors": previous_errors or [],
        })
        pkg = _package_from_response(llm(SYSTEM_PROMPT, user_prompt), language=language, session_id=session_id)
        errors = list(pkg.issues)
        if pkg.brief_md and pkg.starter_files and pkg.solution_files and pkg.hidden_tests:
            scratch = Path(tempfile.mkdtemp(prefix="mini_project_pkg_"))
            try:
                folder = write_package(pkg, scratch / PROJECT_DIR)
                errors += [e for e in verify_package(folder, language=language, forbidden_scope=forbidden_scope,
                                                     allowed_scope=allowed_scope) if e not in errors]
            finally:
                shutil.rmtree(scratch, ignore_errors=True)
        pkg.issues, pkg.attempts = errors, attempt
        print(f"  [Mini project] Lần {attempt}: {'đạt cổng' if not errors else f'{len(errors)} lỗi'}")
        if not errors:
            break
        previous_json, previous_errors = pkg.raw_json, errors
    assert pkg is not None
    return pkg


def generate_mini_project_package(
    session_id: str,
    session_title: str,
    session_dir: Path,
    tech_stack: str,
    previous_lessons_text: str = "",
    forbidden_scope: str = "",
    allowed_scope: str = "",
    chosen_domain: str = "",
    llm: Optional[LLMFn] = None,
    archive_root: Optional[Path] = None,
    session_requirements: str = "",
) -> MiniProjectPackage:
    """Sinh và ghi `<session_dir>/<thư mục mini project>/`; bộ mini project dạng cũ (nếu có) được chuyển sang `archive_root`."""
    pkg = build_mini_project(session_id, session_title, tech_stack, previous_lessons_text, forbidden_scope,
                             allowed_scope, chosen_domain, llm=llm, session_requirements=session_requirements)
    target = Path(session_dir) / PROJECT_DIR
    if archive_root is not None:
        legacy = [Path(session_dir) / d for d in (PROJECT_DIR, folder_name("entrance_test"), folder_name("srs"))]
        legacy = [d for d in legacy if d.is_dir() and any(d.iterdir())]
        if legacy:
            dest = Path(archive_root) / f"{Path(session_dir).name}_{datetime.now():%Y%m%d_%H%M%S}"
            dest.mkdir(parents=True, exist_ok=True)
            for d in legacy:
                shutil.move(str(d), str(dest / d.name))
    if pkg.brief_md and pkg.starter_files and pkg.solution_files:
        write_package(pkg, target)
    return pkg


def _default_llm(session_id: str) -> LLMFn:
    from core.llm import call_llm

    def llm(system_prompt: str, user_prompt: str) -> str:
        return call_llm(system_prompt=system_prompt, user_prompt=user_prompt,
                        agent_name="Mini_Project_Package", session_id=session_id)

    return llm
