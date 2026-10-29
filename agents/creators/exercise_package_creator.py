"""Bộ sinh GÓI bài tập chuẩn Claude (bài 1-15) có vòng nghiệm thu bằng cổng harness.

Một gói gồm: đề (`de_bai_bai_tap.md`), tiêu chí chấm, `starter/` chạy được, đáp án mẫu, hướng dẫn giảng viên.
Model chỉ trả MỘT khối JSON; đề và tiêu chí được ghép TẤT ĐỊNH từ JSON đó (`render_brief`, `render_criteria`)
nên cấu trúc 5 tiêu đề, nhãn fence và khoảng trống quanh khối mã không phụ thuộc vào model.

Sau khi sinh, gói được ghi vào thư mục tạm và chạy qua chính cổng `exercise` của `core.harness`
(bao gồm pytest thật); lỗi cụ thể được trả lại cho model, tối đa `MAX_ATTEMPTS` lần. Hết lượt vẫn lỗi thì giữ bản
cuối kèm `issues` để nơi gọi ghi `tai_lieu_giang_vien/can_duyet_tay.md`, không xuất bản im lặng.

Chỉ hỗ trợ ngôn ngữ có bộ chạy test (hiện: python/pytest). Ngôn ngữ khác: `UnsupportedStack`.
"""
from __future__ import annotations

import json
import re
import shutil
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional, Union

from core.code_style import (
    fence_language,
    find_non_english_identifiers,
    find_unaccented_vietnamese_comments,
    normalize_code_fences,
)
from core.course_nature import is_non_code_subject
from core.domain_knowledge import is_neutral_domain
from core.llm import call_llm
from core.prompts import render_prompt
from core.sanitizers.json_recoverer import robust_json_parse
from core.validators.code_scope_linter import (
    find_scope_violations,
    find_signature_drift,
    forbidden_constructs_from_scope,
    mask_lines,
    provided_code_lines,
)

RUNNABLE_LANGUAGES = frozenset({"python"})
ALLOWED_SUFFIXES = frozenset({".py", ".md", ".txt", ".json", ".ini", ".toml", ".cfg"})
MAX_ATTEMPTS = 3
TEACHER_DIR = "tai_lieu_giang_vien"
MANUAL_REVIEW_FILE = "can_duyet_tay.md"
PROMPT_TEMPLATE = "exercise_package.j2"

SYSTEM_PROMPT = (
    "You are an Expert Technical Curriculum Author and Senior Software Engineer at Rikkei Education. "
    "Reply with exactly ONE JSON object (no text outside the JSON). All student-facing text is 100% accented "
    "Vietnamese without emoji; all code identifiers are English; code comments are accented Vietnamese."
)

_LEVEL_BASE = {"co_ban": 0, "chuyen_sau": 6, "phan_tich": 9, "sang_tao": 12}
_LEVEL_WORD = {"co_ban": "Cơ bản", "chuyen_sau": "Nâng cao", "phan_tich": "Phân tích", "sang_tao": "Sáng tạo"}

LLMFn = Callable[[str, str], str]
ScopeText = Union[str, Iterable[str], None]
SHARED_BASE_PROMPT_LIMIT = 12000


class UnsupportedStack(Exception):
    """Tech stack chưa có bộ chạy test: nơi gọi dùng đường sinh bài tập cũ."""


class UnsafePackagePath(ValueError):
    """Đường dẫn hoặc nội dung tệp trong gói không an toàn để ghi."""


@dataclass
class ExercisePackage:
    idx: int
    level_name: str
    pdf_level: str
    title: str
    brief_md: str
    criteria_md: str
    starter_files: Dict[str, str]
    solution_files: Dict[str, str]
    guide_md: str
    issues: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    attempts: int = 1
    slug: str = ""
    raw_json: str = ""


# ---------------------------------------------------------------- nhận diện stack và cấp độ

def package_supported(tech_stack: str, session_title: str = "") -> bool:
    """True nếu môn là môn lập trình và ngôn ngữ có bộ chạy test."""
    if fence_language(tech_stack) not in RUNNABLE_LANGUAGES:
        return False
    return not is_non_code_subject(tech_stack=tech_stack, session_title=session_title)


def level_label(idx: int, pdf_level: str) -> str:
    """Nhãn trong tiêu đề đề bài, ví dụ `Cơ bản 3`, `Nâng cao 1`."""
    word = _LEVEL_WORD.get(pdf_level, "Bài tập")
    n = idx - _LEVEL_BASE.get(pdf_level, 0)
    return f"{word} {n if n >= 1 else idx}"


def submission_folder_name(session_id: str, idx: int) -> str:
    """Tên thư mục nộp bài chuẩn: `[Tên Lớp]_[Môn Học]_SessionXX_Ex0Y` (XX số buổi, Y số bài)."""
    m = re.search(r"(\d+)", str(session_id or ""))
    session_no = f"{int(m.group(1)):02d}" if m else "XX"
    return f"[Tên Lớp]_[Môn Học]_Session{session_no}_Ex{int(idx):02d}"


# ---------------------------------------------------------------- đường dẫn an toàn

def safe_rel_path(raw) -> str:
    """Đường dẫn tương đối dùng dấu `/`; từ chối tuyệt đối, `..`, đuôi lạ, rỗng."""
    if not isinstance(raw, str) or not raw.strip():
        raise UnsafePackagePath("Đường dẫn tệp rỗng")
    text = raw.strip().replace("\\", "/")
    if text.startswith("/") or re.match(r"^[A-Za-z]:", text):
        raise UnsafePackagePath(f"Đường dẫn tuyệt đối không được phép: {raw}")
    parts = text.split("/")
    if any(p in ("", ".", "..") for p in parts):
        raise UnsafePackagePath(f"Đường dẫn chứa `..` hoặc thành phần rỗng: {raw}")
    suffix = "." + parts[-1].rsplit(".", 1)[-1].lower() if "." in parts[-1] else ""
    if suffix not in ALLOWED_SUFFIXES:
        raise UnsafePackagePath(f"Đuôi tệp không được phép ({suffix or 'không có'}): {raw}")
    return "/".join(parts)


def _check_files(files: Dict[str, str], label: str) -> Dict[str, str]:
    clean: Dict[str, str] = {}
    for raw, content in (files or {}).items():
        rel = safe_rel_path(raw)
        if not isinstance(content, str) or not content.strip():
            raise UnsafePackagePath(f"{label}: tệp {rel} có nội dung rỗng")
        clean[rel] = content
    return clean


def _clean_files(files, label: str, issues: List[str]) -> Dict[str, str]:
    """Bỏ tệp không an toàn và ghi lỗi để vòng nghiệm thu báo lại cho model."""
    if not isinstance(files, dict):
        issues.append(f"{label} phải là đối tượng {{đường_dẫn: nội_dung}}")
        return {}
    clean: Dict[str, str] = {}
    for raw, content in files.items():
        try:
            clean.update(_check_files({raw: content}, label))
        except UnsafePackagePath as exc:
            issues.append(f"{label}: {exc}")
    return clean


_TEST_PATH = re.compile(r"^(tests/)?test_[^/]+\.py$")


def _is_test_path(rel: str) -> bool:
    return bool(_TEST_PATH.match(rel))


# ---------------------------------------------------------------- văn bản

def _coerce_list(value) -> List[str]:
    if isinstance(value, str):
        value = value.splitlines()
    if not isinstance(value, (list, tuple)):
        return []
    return [str(v).strip() for v in value if str(v).strip()]


def _strip_marker(item: str) -> str:
    return re.sub(r"^\s*(?:\d+[.)]|[-*])\s*", "", item).strip()


def sentence_case_title(title: str) -> str:
    """Tiêu đề viết hoa từng chữ ("Phân Tích Giải Thuật Đệ Quy") -> viết hoa kiểu câu; giữ từ viết tắt (AI) và tên có chữ hoa
    ở giữa (DynamicArray). Tiêu đề đã viết hoa kiểu câu thì giữ nguyên."""
    words = title.split()
    rest = [w for w in words[1:] if w[:1].isalpha()]
    if len(rest) < 3 or sum(w[:1].isupper() for w in rest) < 0.6 * len(rest):
        return title

    def lower(word: str) -> str:
        if word.isupper() or any(c.isupper() for c in word[1:]):
            return word
        return word[:1].lower() + word[1:]

    return " ".join([words[0]] + [lower(w) for w in words[1:]])


def _clean_title(raw) -> str:
    title = re.sub(r"</?center>", "", str(raw or ""))
    title = re.sub(r"^[\s#]*(?:\[[^\]]*\]\s*)?", "", title)
    return sentence_case_title(re.sub(r"\s+", " ", title).strip())


def _flatten_headings(text: str) -> str:
    """Bỏ dấu `#` đầu dòng ngoài khối mã để văn bản của model không thêm tiêu đề `### `."""
    out: List[str] = []
    in_fence = False
    for line in str(text or "").splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
        elif not in_fence:
            line = re.sub(r"^\s*#{1,6}\s*", "", line)
        out.append(line)
    return "\n".join(out).strip()


def _ensure_fence_spacing(text: str) -> str:
    """Đúng một dòng trống trước thẻ mở và sau thẻ đóng của mỗi khối mã."""
    lines = text.split("\n")
    out: List[str] = []
    in_fence = False
    for i, line in enumerate(lines):
        is_fence = line.lstrip().startswith("```")
        if is_fence and not in_fence and out and out[-1].strip():
            out.append("")
        out.append(line)
        if is_fence:
            in_fence = not in_fence
            if not in_fence and i + 1 < len(lines) and lines[i + 1].strip():
                out.append("")
    return "\n".join(out)


def _prose(text, language: str) -> str:
    return normalize_code_fences(_flatten_headings(text), language)


def _fmt_points(value) -> str:
    try:
        num = float(value)
    except (TypeError, ValueError):
        return str(value)
    return str(int(num)) if num == int(num) else str(num)


def _cell(value, code: bool = False) -> str:
    text = re.sub(r"\s+", " ", str(value if value not in (None, "") else "...")).strip().replace("|", "\\|")
    return f"`{text}`" if code and text != "..." and "`" not in text else text


_SAMPLE_COLUMNS = ("STT", "Dữ liệu đầu vào (Input)", "Kết quả thực tế bị lỗi (Buggy Output)",
                   "Kết quả kỳ vọng đúng (Expected Output)", "Dòng code gây lỗi (Failing Line of Code)",
                   "Giải thích nguyên nhân (Logic Note)")


def _sample_table(sample) -> str:
    sample = sample if isinstance(sample, dict) else {}
    head = "| " + " | ".join(_SAMPLE_COLUMNS) + " |\n| " + " | ".join([":---"] * len(_SAMPLE_COLUMNS)) + " |"
    row1 = ["1", _cell(sample.get("input"), True), _cell(sample.get("buggy_output"), True),
            _cell(sample.get("expected_output"), True), _cell(sample.get("failing_line"), True),
            _cell(sample.get("note"))]
    rows = ["| " + " | ".join(row1) + " |"]
    rows += [f"| {n} | " + " | ".join(["..."] * 5) + " |" for n in (2, 3)]
    return head + "\n" + "\n".join(rows)


# ---------------------------------------------------------------- ghép đề và tiêu chí (tất định)

def render_brief(spec: dict) -> str:
    """Đề bài đúng 5 tiêu đề `### ` theo skills/exercise_generator mục 5."""
    language = spec.get("language") or "python"
    basic = spec.get("pdf_level") == "co_ban"
    label = spec.get("level_label") or ""
    title = _clean_title(spec.get("title")) or "Bài tập"
    heading = f"## <center>[{label}] {title}</center>" if label else f"## <center>{title}</center>"

    objectives = "\n".join(f"- {_strip_marker(o)}" for o in _coerce_list(spec.get("objectives")))
    requirements = "\n".join(f"{n}. {_strip_marker(r)}" for n, r in enumerate(_coerce_list(spec.get("requirements")), 1))

    rules = spec.get("rules_or_legacy_code")
    if isinstance(rules, (list, tuple)):
        rules = "\n".join(f"- {_strip_marker(str(r))}" for r in rules)
    section3 = [_prose(rules, language)]
    if basic:
        for rel, code in (spec.get("legacy_files") or {}).items():
            section3.append(f"Tệp `{rel}`:\n\n```{language}\n{str(code).strip(chr(10))}\n```")
    section4 = [requirements]
    if basic:
        section4.append(_sample_table(spec.get("sample_case")))

    submission = _prose(spec.get("submission"), language)
    folder = str(spec.get("submission_folder") or "").strip()
    if folder and folder not in submission:
        submission = (submission + f"\n\nTên thư mục repository nộp bài: `{folder}`").strip()
    parts = [
        heading,
        "### **1. Mục tiêu**\n" + objectives,
        "### **2. Bối cảnh & Vấn đề**\n" + _prose(spec.get("context"), language),
        ("### **3. Mã nguồn hiện tại**\n" if basic else "### **3. Quy tắc nghiệp vụ**\n")
        + "\n\n".join(p for p in section3 if p),
        "### **4. Yêu cầu đầu ra**\n" + "\n\n".join(p for p in section4 if p),
        "### **5. Yêu cầu nộp bài**\n" + submission,
    ]
    return _ensure_fence_spacing("\n\n".join(parts)).strip() + "\n"


def _rubric_total(sections) -> float:
    return sum(float(s.get("points") or 0) for s in sections if not s.get("bonus"))


def render_criteria(spec: dict) -> str:
    """Tiêu chí chấm theo skills/exercise_generator mục 6 (tổng 100 điểm, bonus tính ngoài)."""
    label = spec.get("level_label") or ""
    title = _clean_title(spec.get("title")) or "Bài tập"
    full = f"[{label}] {title}" if label else title
    sections = [s for s in (spec.get("rubric_sections") or []) if isinstance(s, dict)]
    lines = ["### **Tiêu chí chấm điểm (AI / Mentor)**", "", f"**{full} — Tổng điểm: 100 điểm**", ""]
    main = [s for s in sections if not s.get("bonus")]
    for n, sec in enumerate(main, 1):
        lines.append(f"#### **{n}. {_strip_marker(str(sec.get('name') or 'Tiêu chí'))} — {_fmt_points(sec.get('points'))} điểm**")
        lines += [f"- {_strip_marker(i)}" for i in _coerce_list(sec.get("items"))]
        lines.append("")
    bonus = [s for s in sections if s.get("bonus")]
    if bonus:
        total = sum(float(s.get("points") or 0) for s in bonus)
        lines.append(f"#### **Điểm cộng khuyến khích (Bonus) — {_fmt_points(total)} điểm**")
        for sec in bonus:
            lines += [f"- {_strip_marker(i)}" for i in _coerce_list(sec.get("items"))]
        lines.append("")
    note = f"(Tổng điểm các mục 1-{len(main)} là 100 điểm" + ("; điểm Bonus tính ngoài 100 điểm.)" if bonus else ".)")
    lines.append(note)
    return "\n".join(lines).strip() + "\n"


def _render_guide(raw, idx: int, label: str, title: str) -> str:
    body = str(raw or "").strip()
    if body.startswith("# "):
        return body + "\n"
    head = (f"# Hướng dẫn giảng viên Bài {idx}: [{label}] {title}\n\n"
            "Tài liệu dành cho giảng viên, không phát cho sinh viên.\n\n")
    return head + body + "\n"


# ---------------------------------------------------------------- sinh một lần từ LLM

def _default_llm(session_id: str, idx: int) -> LLMFn:
    def call(system_prompt: str, user_prompt: str) -> str:
        return call_llm(system_prompt=system_prompt, user_prompt=user_prompt,
                        agent_name=f"Exercise_Package_Ex_{idx}", session_id=session_id)
    return call


def _parse_json(response) -> Optional[dict]:
    try:
        data = robust_json_parse(response or "")
    except Exception:  # noqa: BLE001 - mọi phản hồi hỏng đều thành lỗi nghiệm thu, không dừng cả lượt
        return None
    return data if isinstance(data, dict) and data else None


def _normalize_rubric(raw, issues: List[str]) -> List[dict]:
    sections: List[dict] = []
    for entry in raw if isinstance(raw, list) else []:
        if not isinstance(entry, dict) or not str(entry.get("name") or "").strip():
            issues.append("rubric_sections có mục thiếu `name`")
            continue
        try:
            points = float(entry.get("points"))
        except (TypeError, ValueError):
            issues.append(f"rubric_sections: mục `{entry.get('name')}` thiếu `points` dạng số")
            continue
        sections.append({"name": str(entry["name"]).strip(), "points": points,
                         "items": _coerce_list(entry.get("items")), "bonus": bool(entry.get("bonus"))})
    total = _rubric_total(sections)
    if total != 100:
        issues.append(f"rubric_sections cộng {_fmt_points(total)} điểm, cần đúng 100 điểm (không tính mục bonus)")
    return sections


def _sync_tests(starter: Dict[str, str], solution: Dict[str, str], issues: List[str]) -> None:
    """Test của starter và đáp án phải giống hệt nhau: lấy bản của đáp án (hoặc starter nếu đáp án thiếu)."""
    tests = {p: c for p, c in starter.items() if _is_test_path(p)}
    tests.update({p: c for p, c in solution.items() if _is_test_path(p)})
    if not tests:
        issues.append("Thiếu tệp test pytest (`tests/test_<module>.py`) trong starter_files và solution_files")
        return
    starter.update(tests)
    solution.update(tests)


def _package_from_response(response, *, idx: int, level_name: str, pdf_level: str, language: str,
                           submission_folder: str = "", label: Optional[str] = None) -> ExercisePackage:
    label = label or level_label(idx, pdf_level)
    issues: List[str] = []
    data = _parse_json(response)
    if data is None:
        return ExercisePackage(idx, level_name, pdf_level, f"Bài tập {idx}", "", "", {}, {}, "",
                               ["Phản hồi của model không phải một khối JSON hợp lệ"], raw_json=str(response or "")[:6000])
    title = _clean_title(data.get("title"))
    if not title:
        issues.append("Thiếu `title`")
        title = f"Bài tập {idx}"
    for key in ("objectives", "requirements"):
        if not _coerce_list(data.get(key)):
            issues.append(f"Thiếu `{key}`")
    for key in ("context", "rules_or_legacy_code", "submission", "guide"):
        value = data.get(key)
        if not (value and (str(value).strip() if not isinstance(value, list) else value)):
            issues.append(f"Thiếu `{key}`")
    starter = _clean_files(data.get("starter_files"), "starter_files", issues)
    solution = _clean_files(data.get("solution_files"), "solution_files", issues)
    if not starter:
        issues.append("starter_files rỗng")
    if not solution:
        issues.append("solution_files rỗng")
    _sync_tests(starter, solution, issues)
    sample = data.get("sample_case") if pdf_level == "co_ban" else None
    if pdf_level == "co_ban" and not (isinstance(sample, dict) and sample.get("input") and sample.get("expected_output")):
        issues.append("Bài cơ bản cần `sample_case` đầy đủ (input, buggy_output, expected_output, failing_line, note)")
    sections = _normalize_rubric(data.get("rubric_sections"), issues)

    spec = {
        "title": title, "level_label": label, "language": language, "pdf_level": pdf_level,
        "objectives": data.get("objectives"), "context": data.get("context"),
        "rules_or_legacy_code": data.get("rules_or_legacy_code"), "requirements": data.get("requirements"),
        "submission": data.get("submission"), "submission_folder": submission_folder,
        "sample_case": sample, "rubric_sections": sections,
        "legacy_files": {p: c for p, c in starter.items() if p.endswith(".py") and not _is_test_path(p)},
    }
    raw_json = json.dumps(data, ensure_ascii=False, indent=1)
    return ExercisePackage(
        idx=idx, level_name=level_name, pdf_level=pdf_level, title=title,
        brief_md=render_brief(spec), criteria_md=render_criteria(spec),
        starter_files=starter, solution_files=solution,
        guide_md=_render_guide(data.get("guide"), idx, label, title),
        issues=issues, slug=str(data.get("slug") or "").strip(), raw_json=raw_json,
    )


def shared_base_from_package(pkg: "ExercisePackage") -> Dict[str, str]:
    """Mã nền để các bài sau chép: mã đáp án mẫu (không gồm test) của gói, khóa `bai_<N>/<đường dẫn>`."""
    return {f"bai_{pkg.idx}/{rel}": code for rel, code in pkg.solution_files.items()
            if rel.endswith(".py") and not _is_test_path(rel)}


def render_shared_base(shared_base: Optional[Dict[str, str]], language: str = "python",
                       limit: int = SHARED_BASE_PROMPT_LIMIT) -> str:
    """Khối mã nền đưa vào prompt; vượt `limit` ký tự thì bỏ các tệp cũ nhất, giữ tệp gần nhất."""
    chunks: List[str] = []
    used = 0
    for path, code in reversed(list((shared_base or {}).items())):
        chunk = f"File `{path}`:\n\n```{language}\n{str(code).strip(chr(10))}\n```"
        if chunks and used + len(chunk) > limit:
            break
        chunks.append(chunk)
        used += len(chunk)
    return "\n\n".join(reversed(chunks))


def generate_exercise_package(
    session_id: str,
    session_title: str,
    tech_stack: str,
    previous_lessons_text: str,
    idx: int,
    level_name: str,
    pdf_level: str,
    forbidden_scope: str,
    allowed_scope: str = "",
    chosen_domain: str = "",
    llm: Optional[LLMFn] = None,
    previous_json: str = "",
    previous_errors: Optional[List[str]] = None,
    shared_base: Optional[Dict[str, str]] = None,
    label: Optional[str] = None,
    exercise_kind: str = "Homework Exercise",
    session_requirements: str = "",
) -> ExercisePackage:
    """Một lần sinh gói bài tập. `llm(system_prompt, user_prompt) -> str`; mặc định gọi `core.llm.call_llm`.

    `previous_json`/`previous_errors`: bản JSON và danh sách lỗi của lần sinh trước (vòng nghiệm thu).
    `shared_base`: `{đường dẫn: mã}` đáp án mẫu của các bài trước trong buổi; đưa vào prompt làm MÃ NỀN chép nguyên văn.
    """
    language = fence_language(tech_stack)
    if language not in RUNNABLE_LANGUAGES or is_non_code_subject(tech_stack=tech_stack, session_title=session_title):
        raise UnsupportedStack(f"Chưa có bộ chạy test cho tech stack `{tech_stack}`; dùng đường sinh bài tập cũ")
    folder = submission_folder_name(session_id, idx)
    user_prompt = render_prompt(PROMPT_TEMPLATE, {
        "submission_folder": folder, "shared_base": render_shared_base(shared_base, language),
        "idx": idx, "level_name": level_name, "pdf_level": pdf_level, "level_label": label or level_label(idx, pdf_level),
        "exercise_kind": exercise_kind, "session_requirements": session_requirements,
        "session_id": session_id, "session_title": session_title, "tech_stack": tech_stack, "language": language,
        "previous_lessons_text": previous_lessons_text, "forbidden_scope": forbidden_scope,
        "allowed_scope": allowed_scope, "chosen_domain": chosen_domain,
        "neutral_domain": True if (not chosen_domain or is_neutral_domain(chosen_domain)) else None,
        "previous_json": (previous_json or "")[:12000], "previous_errors": previous_errors or [],
    })
    response = (llm or _default_llm(session_id, idx))(SYSTEM_PROMPT, user_prompt)
    return _package_from_response(response, idx=idx, level_name=level_name, pdf_level=pdf_level, language=language,
                                  submission_folder=folder, label=label)


# ---------------------------------------------------------------- ghi tệp

def _write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content if content.endswith("\n") else content + "\n", encoding="utf-8", newline="\n")


def _write_tree(base: Path, files: Dict[str, str]) -> None:
    if base.exists():
        shutil.rmtree(base)
    base_resolved = base.resolve()
    for rel, content in files.items():
        target = (base / rel).resolve()
        target.relative_to(base_resolved)  # chặn thoát khỏi thư mục đích
        _write_text(target, content)


def write_exercise_package(pkg: ExercisePackage, homework_dir, folder_name: str) -> Path:
    """Ghi `<folder>/{de_bai_bai_tap.md, tieu_chi_cham_diem_ai.md, starter/}` và phần của giảng viên.

    Kiểm tra toàn bộ trước khi ghi: có tệp không an toàn thì không ghi gì và ném `UnsafePackagePath`.
    """
    lead = re.match(r"^(\d+)", folder_name)
    if not lead or int(lead.group(1)) != pkg.idx:
        raise ValueError(f"Tên thư mục `{folder_name}` phải bắt đầu bằng số bài {pkg.idx}")
    for label, text in (("đề bài", pkg.brief_md), ("tiêu chí chấm", pkg.criteria_md), ("hướng dẫn giảng viên", pkg.guide_md)):
        if not str(text or "").strip():
            raise UnsafePackagePath(f"Nội dung {label} rỗng")
    starter = _check_files(pkg.starter_files, "starter")
    solution = _check_files(pkg.solution_files, "đáp án mẫu")
    if not starter or not solution:
        raise UnsafePackagePath("Thiếu tệp starter hoặc đáp án mẫu")

    root = Path(homework_dir)
    folder = root / folder_name
    teacher = root / TEACHER_DIR
    _write_text(folder / "de_bai_bai_tap.md", pkg.brief_md)
    _write_text(folder / "tieu_chi_cham_diem_ai.md", pkg.criteria_md)
    _write_tree(folder / "starter", starter)
    _write_tree(teacher / "dap_an_mau" / f"bai_{pkg.idx}", solution)
    _write_text(teacher / f"huong_dan_bai_{pkg.idx}.md", pkg.guide_md)
    return folder


# ---------------------------------------------------------------- nghiệm thu bằng cổng

_SPOILER_COMMENT = re.compile(
    r"#\s*(?:logic error|bug|broken|fixme|lỗi ở đây|sai ở đây|chỗ này sai|lỗi logic)\b", re.IGNORECASE)


def _source_findings(root: Path, label: str) -> List[str]:
    errors: List[str] = []
    if not root.is_dir():
        return errors
    for path in sorted(root.rglob("*.py")):
        rel = f"{label}/{path.relative_to(root).as_posix()}"
        try:
            code = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        unaccented = find_unaccented_vietnamese_comments(code)
        if unaccented:
            errors.append(f"{rel}: {len(unaccented)} chú thích tiếng Việt viết không dấu, ví dụ `{unaccented[0][:60]}`; "
                          "chú thích, docstring và chuỗi in ra phải là tiếng Việt có dấu")
        names = find_non_english_identifiers(code)
        if names:
            errors.append(f"{rel}: định danh tiếng Việt " + ", ".join(f"`{n}`" for n in names[:8])
                          + "; đổi sang tiếng Anh (chú thích và chuỗi in ra vẫn tiếng Việt có dấu)")
        if label == "starter":
            for m in _SPOILER_COMMENT.finditer(code):
                errors.append(f"{rel}: chú thích gợi lỗi `{m.group(0)}`; starter không được lộ nguyên nhân lỗi")
    return errors


def _scope_items(scope: ScopeText) -> List[str]:
    if scope is None:
        return []
    if isinstance(scope, str):
        return [p.strip() for p in re.split(r"[;,\n]", scope) if p.strip()]
    return [str(p).strip() for p in scope if str(p).strip()]


def forbidden_constructs(forbidden_scope: ScopeText, allowed_scope: ScopeText, language: str) -> List[str]:
    """Cấu trúc mã bị cấm: suy ra từ `forbidden_scope`, bỏ những cấu trúc mà `allowed_scope` đã nêu rõ là được dùng."""
    forbidden = forbidden_constructs_from_scope(_scope_items(forbidden_scope), language)
    allowed = set(forbidden_constructs_from_scope(_scope_items(allowed_scope), language))
    return [c for c in forbidden if c not in allowed]


def _scope_findings(root: Path, label: str, language: str, constructs: List[str]) -> List[str]:
    """Quét phạm vi kiến thức của mã starter/đáp án (bỏ test và khối mã nền có dấu `Mã nền ... HẾT MÃ NỀN`)."""
    errors: List[str] = []
    if not constructs or not root.is_dir():
        return errors
    for path in sorted(root.rglob("*.py")):
        rel_path = path.relative_to(root).as_posix()
        if _is_test_path(rel_path):
            continue
        try:
            code = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        masked = mask_lines(code, provided_code_lines(code))
        for f in find_scope_violations(masked, language, constructs)[:6]:
            errors.append(f"{label}/{rel_path}: {f}; viết lại bằng cấu trúc đã học")
    return errors


def _signature_findings(solution_root: Path, shared_base: Optional[Dict[str, str]], language: str) -> List[str]:
    """Hàm đã có trong mã nền nhưng bài này định nghĩa lại với hình dạng tham số khác."""
    if not shared_base or not solution_root.is_dir():
        return []
    files = {f"mã nền {path}": code for path, code in shared_base.items()}
    for path in sorted(solution_root.rglob("*.py")):
        rel_path = path.relative_to(solution_root).as_posix()
        if _is_test_path(rel_path):
            continue
        try:
            files[f"bài này {rel_path}"] = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
    errors: List[str] = []
    for drift in find_signature_drift(files, language):
        places = [p for sig_files in drift.signatures.values() for p in sig_files]
        if any(p.startswith("mã nền") for p in places) and any(p.startswith("bài này") for p in places):
            errors.append(f"Hàm `{drift.name}` lệch chữ ký so với mã nền: {drift}; chép nguyên văn chữ ký từ mã nền "
                          "hoặc đặt tên khác cho hàm mới")
    return errors


def _brief_test_findings(folder: Path) -> List[str]:
    """Khóa trả về và thông báo lỗi mà test khẳng định phải có trong đề (core/harness/brief_test_check.py)."""
    from core.harness.brief_test_check import brief_test_mismatches

    brief = folder / "de_bai_bai_tap.md"
    tests = [p.read_text(encoding="utf-8", errors="replace") for p in sorted((folder / "starter").rglob("test_*.py"))]
    if not brief.is_file() or not tests:
        return []
    return brief_test_mismatches(brief.read_text(encoding="utf-8"), tests)


def verify_exercise_package(
    homework_dir,
    folder_name: str,
    warnings: Optional[List[str]] = None,
    *,
    language: str = "python",
    forbidden_scope: ScopeText = "",
    allowed_scope: ScopeText = "",
    shared_base: Optional[Dict[str, str]] = None,
) -> List[str]:
    """Chạy cổng `exercise` (tĩnh + pytest thật), soát định danh/chú thích lộ lỗi, phạm vi kiến thức và chữ ký hàm so với
    mã nền; trả về danh sách lỗi.

    Thiếu công cụ chạy test không phải lỗi nghiệm thu: ghi `Chưa kiểm runtime: ...` vào `warnings` (nếu có).
    """
    from core.harness.gates.exercise import check_exercise, solution_dir
    from core.harness.options import VerifyOptions

    folder = Path(homework_dir) / folder_name
    result = check_exercise(folder, VerifyOptions(runtime=True))
    errors = [f.message for f in result.findings if f.severity == "error"]
    if warnings is not None:
        if result.skipped_reason:
            warnings.append(f"Chưa kiểm runtime: {result.skipped_reason}")
        warnings += [f.message for f in result.findings if f.severity == "warning"]
    constructs = forbidden_constructs(forbidden_scope, allowed_scope, language)
    errors += _brief_test_findings(folder)
    errors += _source_findings(folder / "starter", "starter")
    errors += _scope_findings(folder / "starter", "starter", language, constructs)
    try:
        sol = solution_dir(folder)
    except ValueError:
        return errors
    errors += _source_findings(sol, "dap_an_mau")
    errors += _scope_findings(sol, "dap_an_mau", language, constructs)
    errors += _signature_findings(sol, shared_base, language)
    return errors


def _verify_in_scratch(pkg: ExercisePackage, warnings: List[str], **scope_kwargs) -> List[str]:
    scratch = Path(tempfile.mkdtemp(prefix="exercise_pkg_"))
    try:
        folder_name = f"{pkg.idx}_package"
        try:
            write_exercise_package(pkg, scratch, folder_name)
        except (UnsafePackagePath, ValueError) as exc:
            return [f"Không ghi được gói để nghiệm thu: {exc}"]
        return verify_exercise_package(scratch, folder_name, warnings=warnings, **scope_kwargs)
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


def build_verified_package(
    session_id: str,
    session_title: str,
    tech_stack: str,
    previous_lessons_text: str,
    idx: int,
    level_name: str,
    pdf_level: str,
    forbidden_scope: str,
    allowed_scope: str = "",
    chosen_domain: str = "",
    llm: Optional[LLMFn] = None,
    max_attempts: int = MAX_ATTEMPTS,
    shared_base: Optional[Dict[str, str]] = None,
    label: Optional[str] = None,
    exercise_kind: str = "Homework Exercise",
    session_requirements: str = "",
) -> ExercisePackage:
    """Sinh -> ghi thư mục tạm -> cổng `exercise` + phạm vi + chữ ký -> trả lỗi cụ thể cho model, tối đa `max_attempts` lần.

    Số lần gọi model của một bài tối đa `max_attempts` (mặc định 3); mã nền và kiểm phạm vi không tốn thêm lần gọi.
    Hết lượt vẫn lỗi: giữ bản cuối với `issues` khác rỗng (nơi gọi ghi `can_duyet_tay.md`).
    """
    language = fence_language(tech_stack)
    scope_kwargs = {"language": language, "forbidden_scope": forbidden_scope, "allowed_scope": allowed_scope,
                    "shared_base": shared_base}
    previous_json, previous_errors = "", None
    pkg: Optional[ExercisePackage] = None
    for attempt in range(1, max(1, max_attempts) + 1):
        pkg = generate_exercise_package(
            session_id, session_title, tech_stack, previous_lessons_text, idx, level_name, pdf_level,
            forbidden_scope, allowed_scope=allowed_scope, chosen_domain=chosen_domain, llm=llm,
            previous_json=previous_json, previous_errors=previous_errors, shared_base=shared_base,
            label=label, exercise_kind=exercise_kind, session_requirements=session_requirements,
        )
        errors = list(pkg.issues)
        warnings: List[str] = []
        if pkg.brief_md and pkg.starter_files and pkg.solution_files:
            errors += [e for e in _verify_in_scratch(pkg, warnings, **scope_kwargs) if e not in errors]
        pkg.issues, pkg.warnings, pkg.attempts = errors, warnings, attempt
        if not errors:
            break
        previous_json, previous_errors = pkg.raw_json, errors
    assert pkg is not None
    return pkg


# ---------------------------------------------------------------- bài cần duyệt tay

def write_manual_review_file(homework_dir, items: List[dict]) -> Optional[Path]:
    """Ghi `tai_lieu_giang_vien/can_duyet_tay.md`; không có gì cần duyệt thì xóa tệp cũ và trả `None`.

    Mỗi mục: `{idx, title, folder, issues, warnings}`. Bài có `issues` là bài chưa đạt cổng; bài chỉ có cảnh báo
    "Chưa kiểm runtime" được liệt kê riêng.
    """
    path = Path(homework_dir) / TEACHER_DIR / MANUAL_REVIEW_FILE
    failed = [i for i in items if i.get("issues")]
    unchecked = [i for i in items if not i.get("issues") and any("chưa kiểm runtime" in w.lower() for w in i.get("warnings", []))]
    if not failed and not unchecked:
        if path.is_file():
            path.unlink()
        return None
    lines = ["# Bài tập cần giảng viên duyệt tay", "",
             "Các bài dưới đây chưa qua cổng nghiệm thu tự động (`python -m core.harness verify <thư mục bài> --kind exercise --runtime`) "
             "sau số lần sinh tối đa. Hãy xem lại hoặc sinh lại trước khi phát cho sinh viên.", ""]
    if failed:
        lines += ["## Bài chưa đạt cổng", ""]
        for item in sorted(failed, key=lambda i: i.get("idx", 0)):
            lines.append(f"### Bài {item.get('idx')}: {item.get('title') or item.get('folder') or ''}")
            if item.get("folder"):
                lines.append(f"Thư mục: `{item['folder']}`")
            lines += [""] + [f"- {msg}" for msg in item["issues"]] + [""]
    if unchecked:
        lines += ["## Bài chưa kiểm runtime", "", "Máy sinh thiếu công cụ chạy test nên chỉ kiểm tĩnh; chạy lại cổng với `--runtime` trên máy đủ công cụ.", ""]
        for item in sorted(unchecked, key=lambda i: i.get("idx", 0)):
            lines.append(f"- Bài {item.get('idx')}: {item.get('title') or item.get('folder') or ''}")
        lines.append("")
    _write_text(path, "\n".join(lines))
    return path


__all__ = [
    "ExercisePackage", "UnsupportedStack", "UnsafePackagePath", "RUNNABLE_LANGUAGES", "MAX_ATTEMPTS",
    "package_supported", "level_label", "safe_rel_path", "render_brief", "render_criteria",
    "generate_exercise_package", "write_exercise_package", "verify_exercise_package",
    "build_verified_package", "write_manual_review_file",
    "submission_folder_name", "shared_base_from_package", "render_shared_base", "forbidden_constructs",
]
