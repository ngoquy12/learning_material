"""Bộ sinh `Bài thực hành/lab_guide.md` cấp buổi (skills/lab_generator).

Đầu vào là các bài đọc ĐÃ XONG của buổi (văn bản và mã trong bài đọc), để tên hàm, dữ liệu, thông báo của lab khớp bài đọc.
Sinh theo phần (phần mở đầu, từng Lab, phần kết) rồi ghép; kiểm bằng cổng `lab`, chuẩn mã, quy tắc văn bản và phạm vi;
trả lỗi CỤ THỂ cho model, chỉ sinh lại phần lỗi, tối đa 3 lần. Hết lượt vẫn lỗi: vẫn ghi bản nháp nhưng ghi `can_duyet_tay.md`.
"""
from __future__ import annotations

import re
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple, Union

from core.exceptions import GenerationError

LAB_DIR_NAME = "Bài thực hành"
LAB_FILE_NAME = "lab_guide.md"
MANUAL_REVIEW_FILE = "can_duyet_tay.md"
MAX_ATTEMPTS = 3
DEFAULT_SESSION_MINUTES = 150
WRAP_UP_MINUTES = 5
MIN_LABS, MAX_LABS = 3, 6
# Mỗi bài đọc đưa vào prompt tối đa chừng này ký tự (bài đọc ~15 phút dài 6.000-12.000 ký tự chữ).
READING_CHARS_OPEN = 12000
READING_CHARS_LAB = 20000
PREVIOUS_LABS_CHARS = 30000
MIN_LAB_WORDS = 120
PROMPT_NAME = "practical_lab_creator.j2"
AGENT_NAME = "Lab_Guide_Creator"
READING_DIR_NAMES = ("Bài đọc", "Bai doc")

LLMFn = Callable[[str, str], str]  # (system_prompt, user_prompt) -> markdown


@dataclass
class LabSlot:
    n: int
    minutes: int
    lesson_indexes: List[int]


@dataclass
class LabGuideResult:
    markdown: str = ""
    issues: List[str] = field(default_factory=list)
    attempts: int = 0
    path: Optional[Path] = None
    parts: Dict[str, str] = field(default_factory=dict)


# ---------------------------------------------------------------- kế hoạch Lab

def plan_labs(lesson_count: int, session_minutes: int = DEFAULT_SESSION_MINUTES) -> List[LabSlot]:
    """Số Lab, thời lượng và bài đọc của từng Lab (quy tắc ở skills/lab_generator/SKILL.md mục 3)."""
    lessons = max(1, int(lesson_count))
    count = min(MAX_LABS, max(MIN_LABS, lessons))
    available = max(count * 5, int(session_minutes) - WRAP_UP_MINUTES)
    units = available // 5
    base, extra = divmod(units, count)
    slots: List[LabSlot] = []
    for i in range(count):
        minutes = (base + (1 if i >= count - extra else 0)) * 5
        start = i * lessons // count
        end = max(start + 1, (i + 1) * lessons // count)
        slots.append(LabSlot(n=i + 1, minutes=minutes, lesson_indexes=list(range(start, min(end, lessons)))))
    return slots


# ---------------------------------------------------------------- đọc bài đọc

def _html_to_text(html_content: str, max_chars: int) -> str:
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html_content, "html.parser")
    for tag in soup(["script", "style", "nav", "footer"]):
        tag.extract()
    lines = [ln.strip() for ln in soup.get_text(separator="\n").splitlines() if ln.strip()]
    text = "\n".join(lines)
    return text[:max_chars] + ("\n...[cắt bớt]..." if len(text) > max_chars else "")


def _read_one_reading(folder: Path, max_chars: int) -> str:
    for name in READING_DIR_NAMES:
        sub = folder / name
        html_file, md_file = sub / "reading.html", sub / "reading.md"
        if html_file.is_file():
            return _html_to_text(html_file.read_text(encoding="utf-8"), max_chars)
        if md_file.is_file():
            text = md_file.read_text(encoding="utf-8").strip()
            return text[:max_chars] + ("\n...[cắt bớt]..." if len(text) > max_chars else "")
    return ""


def read_session_readings(session_dir: Union[str, Path], max_chars: int = 40000) -> List[Tuple[str, str]]:
    """[(tên bài, văn bản bài đọc)] theo thứ tự `Lesson NN`; buổi không có thư mục Lesson thì đọc bài đọc ở gốc buổi."""
    root = Path(session_dir)
    out: List[Tuple[str, str]] = []
    if root.is_dir():
        for item in sorted(root.iterdir()):
            if item.is_dir() and item.name.lower().startswith("lesson"):
                text = _read_one_reading(item, max_chars)
                if text:
                    out.append((item.name, text))
        if not out:
            text = _read_one_reading(root, max_chars)
            if text:
                out.append((root.name, text))
    return out


# ---------------------------------------------------------------- kiểm tra

_LAB_HEADING_RE = re.compile(r"^##\s+Lab\s+(\d+)\s+-\s+\S.*\((\d+)\s+phút\)\s*$")
_FENCE_RE = re.compile(r"^\s*```")
_CODE_FENCE_LANGS = {"python", "py", "javascript", "js", "typescript", "ts", "java", "c", "cpp", "csharp", "cs", "sql", "html", "css", "bash", "sh", "php", "go", "rust", "ruby", "kotlin", "swift"}


def _outside_fence_lines(text: str) -> List[str]:
    out, in_fence = [], False
    for line in text.splitlines():
        if _FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if not in_fence:
            out.append(line)
    return out


def _fence_langs(text: str) -> List[str]:
    langs, in_fence = [], False
    for line in text.splitlines():
        if _FENCE_RE.match(line):
            if not in_fence:
                langs.append(line.strip()[3:].strip().lower())
            in_fence = not in_fence
    return langs


def _text_rule_issues(text: str) -> List[str]:
    from core.harness import text_rules

    issues: List[str] = []
    banned = text_rules.find_banned_words(text)
    if banned:
        issues.append("Dùng từ/cụm bị cấm: " + ", ".join(f'"{w}"' for w in banned))
    if text_rules.find_emoji(text):
        issues.append("Có emoji; bỏ hết emoji")
    prose = "\n".join(_outside_fence_lines(text))
    tags = text_rules.find_bracket_tags(prose)
    if tags:
        issues.append("Có thẻ ngoặc vuông viết hoa " + ", ".join(sorted(set(tags))) + "; viết thành câu thường")
    caps = text_rules.find_all_caps(prose)
    if caps:
        issues.append("Có nhãn viết HOA toàn bộ ngoài khối mã: " + "; ".join(sorted(set(c.strip() for c in caps))[:3]))
    return issues


def _scope_issues(text: str, forbidden_scope: str, tech_stack: str) -> List[str]:
    if not forbidden_scope.strip():
        return []
    try:
        from core.scope_gate import audit_artifact_scope

        audit = audit_artifact_scope(
            text, {"forbidden_scope": forbidden_scope, "technology_stack": tech_stack}, "lab_guide",
            check_domain=False, semantic=False,
        )
    except Exception:
        return []
    return [f"Dùng kiến thức chưa dạy: {v}" for v in audit.violations]


def _lab_part_issues(slot: LabSlot, text: str) -> List[str]:
    issues: List[str] = []
    if len(text.split()) < MIN_LAB_WORDS:
        issues.append(f"Lab {slot.n} quá ngắn (dưới {MIN_LAB_WORDS} từ); viết đủ các bước, kết quả mong đợi, điểm kiểm tra và lỗi hay gặp")
    headings = [ln for ln in _outside_fence_lines(text) if re.match(r"^##\s+(?!#)", ln)]
    if len(headings) != 1:
        issues.append(f"Lab {slot.n} phải có đúng một tiêu đề `##` (tiêu đề Lab), hiện có {len(headings)}")
    first = next((ln for ln in text.splitlines() if ln.strip()), "")
    m = _LAB_HEADING_RE.match(first.strip())
    if not m:
        issues.append(f"Dòng đầu của Lab {slot.n} phải đúng mẫu `## Lab {slot.n} - <tên ngắn> ({slot.minutes} phút)`")
    else:
        if int(m.group(1)) != slot.n:
            issues.append(f"Tiêu đề phải là Lab {slot.n}, không phải Lab {m.group(1)}")
        if int(m.group(2)) != slot.minutes:
            issues.append(f"Lab {slot.n}: thời lượng phải là ({slot.minutes} phút) theo kế hoạch, không phải ({m.group(2)} phút)")
    prose = "\n".join(_outside_fence_lines(text)).lower()
    if "kết quả mong đợi" not in prose:
        issues.append(f"Lab {slot.n}: thiếu dòng \"Kết quả mong đợi\" (ngoài khối mã) trước khối kết quả của mỗi bước")
    if "lỗi hay gặp" not in prose:
        issues.append(f"Lab {slot.n}: thiếu mục \"Lỗi hay gặp\"")
    if "điểm kiểm tra" not in prose:
        issues.append(f"Lab {slot.n}: thiếu mục \"Điểm kiểm tra Lab {slot.n}\" với các ô `- [ ]` nêu giá trị vào và kết quả ra")
    return issues


def _open_part_issues(text: str, n_labs: int) -> List[str]:
    issues: List[str] = []
    if not text.lstrip().startswith("# "):
        issues.append("Phần mở đầu phải bắt đầu bằng tiêu đề `# Session NN - Thực hành: ...`")
    if any(re.match(r"^##\s+(?!#)", ln) for ln in _outside_fence_lines(text)):
        issues.append("Phần mở đầu không được có tiêu đề `##` (tiêu đề `## Lab` và các mục kết do phần khác viết)")
    lowered = text.lower()
    if "lab" not in lowered or "|" not in text:
        issues.append("Phần mở đầu thiếu bảng ánh xạ Lab - phần của mô-đun - bài đọc liên quan")
    else:
        rows = [ln for ln in text.splitlines() if re.match(r"^\|\s*\d+\s*\|", ln)]
        if len(rows) != n_labs:
            issues.append(f"Bảng ánh xạ phải có đúng {n_labs} dòng Lab (mỗi Lab một dòng, cột đầu là số Lab), hiện có {len(rows)}")
    return issues


def _close_part_issues(text: str, n_labs: int) -> List[str]:
    issues: List[str] = []
    titles = [re.sub(r"^##\s+", "", ln).strip().lower() for ln in _outside_fence_lines(text) if re.match(r"^##\s+(?!#)", ln)]
    expected = ("tổng kết", "rubric", "tự học thêm", "phụ lục")
    if [t.split(" (")[0].split(" -")[0].split(" chấm")[0] for t in titles][: len(expected)] != list(expected):
        issues.append("Phần kết phải có đúng thứ tự các mục `## Tổng kết (5 phút)`, `## Rubric chấm lab (10 điểm)`, `## Tự học thêm ...`, `## Phụ lục - ...`")
    rubric = next((t for t in titles if t.startswith("rubric")), "")
    if rubric and "10 điểm" not in rubric:
        issues.append("Tiêu đề Rubric phải ghi `(10 điểm)`")
    return issues


def _non_code_issues(text: str) -> List[str]:
    bad = sorted({lang for lang in _fence_langs(text) if lang in _CODE_FENCE_LANGS})
    if bad:
        return ["Môn không lập trình nhưng có khối mã " + ", ".join(bad) + "; dùng sơ đồ Mermaid, Gherkin hoặc bảng đặc tả"]
    return []


def _run_gate(assembled: str) -> List[str]:
    """Thông báo lỗi của cổng harness `lab` trên bản ghép."""
    from core.harness.gates.lab import check_lab
    from core.harness.options import VerifyOptions

    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / LAB_FILE_NAME
        path.write_text(assembled, encoding="utf-8")
        result = check_lab(path, VerifyOptions())
    return [f.message for f in result.findings if f.severity == "error"]


def check_lab_guide_parts(
    parts: Dict[str, str], slots: List[LabSlot], tech_stack: str, non_code: bool = False, forbidden_scope: str = "",
) -> Dict[str, List[str]]:
    """Lỗi theo từng phần (`open`, `lab1`..`labN`, `close`). Phần không có lỗi thì không có khóa."""
    from core.code_style import find_code_style_issues

    found: Dict[str, List[str]] = {}

    def add(key: str, msgs: List[str]) -> None:
        for msg in msgs:
            if msg not in found.setdefault(key, []):
                found[key].append(msg)

    order = ["open"] + [f"lab{s.n}" for s in slots] + ["close"]
    for key in order:
        text = parts.get(key, "")
        if not text.strip():
            add(key, ["Phần này trống"])
            continue
        add(key, _text_rule_issues(text))
        add(key, _scope_issues(text, forbidden_scope, tech_stack))
        if non_code:
            add(key, _non_code_issues(text))
        else:
            add(key, find_code_style_issues(text))
    if "open" in parts and parts["open"].strip():
        add("open", _open_part_issues(parts["open"], len(slots)))
    for slot in slots:
        text = parts.get(f"lab{slot.n}", "")
        if text.strip():
            add(f"lab{slot.n}", _lab_part_issues(slot, text))
    if parts.get("close", "").strip():
        add("close", _close_part_issues(parts["close"], len(slots)))

    # Cổng harness là thẩm quyền nghiệm thu: lỗi của cổng được thêm cho phần nào chưa có lỗi nào từ kiểm từng phần.
    assembled = assemble_lab_guide(parts, slots)
    for msg in _run_gate(assembled):
        m = re.match(r"Lab (\d+)", msg)
        if msg.startswith("Lab guide không có mục"):
            for slot in slots:
                if not found.get(f"lab{slot.n}"):
                    add(f"lab{slot.n}", [msg])
            continue
        key = f"lab{m.group(1)}" if m and any(s.n == int(m.group(1)) for s in slots) else "close"
        if not found.get(key):
            add(key, [msg])
    return found


def assemble_lab_guide(parts: Dict[str, str], slots: List[LabSlot]) -> str:
    """Ghép các phần bằng dòng trống và `---` giữa phần mở đầu, các Lab, phần kết."""
    chunks = [parts.get("open", "").strip()] + [parts.get(f"lab{s.n}", "").strip() for s in slots] + [parts.get("close", "").strip()]
    return "\n\n---\n\n".join(c for c in chunks if c) + "\n"


# ---------------------------------------------------------------- sinh

def _strip_wrapping_fence(text: str) -> str:
    text = (text or "").strip()
    m = re.match(r"^```(?:markdown|md)?\s*\n(.*)\n```\s*$", text, flags=re.S)
    return (m.group(1) if m else text).strip()


def _default_llm(session_id: str) -> LLMFn:
    from core.llm import call_llm

    def _call(system_prompt: str, user_prompt: str) -> str:
        return call_llm(system_prompt, user_prompt, json_mode=False, agent_name=AGENT_NAME, session_id=session_id)

    return _call


def _domain_context(chosen_domain: str) -> Tuple[str, str]:
    """(tên domain, khối quy tắc domain); domain trung tính hoặc không có thì khối rỗng."""
    if not chosen_domain:
        return "", ""
    from core.domain_knowledge import format_domain_rules_for_prompt, get_domain_blueprint, is_neutral_domain

    domain = get_domain_blueprint(chosen_domain)
    name = str(domain.get("name_vi") or chosen_domain)
    return name, format_domain_rules_for_prompt(domain)


def _system_prompt(stage: str, slot: Optional[LabSlot], slots: List[LabSlot], lesson_names: List[str], ctx: dict) -> str:
    from core.prompts import render_prompt

    plan = [{"n": s.n, "minutes": s.minutes, "lessons": [lesson_names[i] for i in s.lesson_indexes]} for s in slots]
    slot_ctx = None
    if slot is not None:
        slot_ctx = {"n": slot.n, "minutes": slot.minutes, "lessons": [lesson_names[i] for i in slot.lesson_indexes]}
    return render_prompt(
        PROMPT_NAME,
        {
            "tech_stack": ctx["tech_stack"],
            "session_title": ctx["session_title"],
            "chosen_domain": ctx["domain_name"],
            "domain_prompt_block": ctx["domain_block"],
            "allowed_scope": ctx["allowed_scope"],
            "forbidden_scope": ctx["forbidden_scope"],
            "is_non_code_subject": ctx["non_code"],
            "plan": plan,
            "slot": slot_ctx,
            "stage": stage,
            "total_minutes": sum(s.minutes for s in slots) + WRAP_UP_MINUTES,
        },
    )


def _feedback_block(issues: Optional[List[str]], previous: str) -> str:
    if not issues:
        return ""
    lines = "\n".join(f"- {msg}" for msg in issues)
    return (
        "\n\n=== LỖI CỦA LẦN SINH TRƯỚC (PHẢI SỬA HẾT) ===\n" + lines +
        "\n\nBản trước (sửa đúng các lỗi trên, giữ phần đã đúng):\n" + previous[:PREVIOUS_LABS_CHARS] + "\n"
    )


def _user_prompt(key: str, slot: Optional[LabSlot], readings: List[Tuple[str, str]], parts: Dict[str, str],
                 slots: List[LabSlot], feedback: Optional[List[str]]) -> str:
    previous = parts.get(key, "")
    if key == "open":
        body = "\n\n".join(f"### {name}\n{text[:READING_CHARS_OPEN]}" for name, text in readings)
        return f"CÁC BÀI ĐỌC ĐÃ XONG CỦA BUỔI (nguồn tên hàm, dữ liệu, thông báo):\n{body}{_feedback_block(feedback, previous)}"
    opening = parts.get("open", "")
    if key == "close":
        titles = "\n".join(next((ln for ln in parts.get(f"lab{s.n}", "").splitlines() if ln.startswith("## ")), f"## Lab {s.n}") for s in slots)
        files = parts.get(f"lab{slots[-1].n}", "")[-6000:]
        return f"PHẦN MỞ ĐẦU ĐÃ VIẾT:\n{opening}\n\nTIÊU ĐỀ CÁC LAB:\n{titles}\n\nLAB CUỐI (để lập bảng tệp):\n{files}{_feedback_block(feedback, previous)}"
    assert slot is not None
    body = "\n\n".join(f"### {readings[i][0]}\n{readings[i][1][:READING_CHARS_LAB]}" for i in slot.lesson_indexes)
    earlier = "\n\n".join(parts.get(f"lab{s.n}", "") for s in slots if s.n < slot.n)
    if len(earlier) > PREVIOUS_LABS_CHARS:
        earlier = "...[đầu bị cắt bớt]...\n" + earlier[-PREVIOUS_LABS_CHARS:]
    earlier_block = f"\n\nCÁC LAB TRƯỚC (chép nguyên văn mã nền, tên hàm, tên tệp):\n{earlier}" if earlier else ""
    return f"PHẦN MỞ ĐẦU ĐÃ VIẾT:\n{opening}\n\nBÀI ĐỌC CỦA LAB {slot.n}:\n{body}{earlier_block}{_feedback_block(feedback, previous)}"


def generate_lab_guide(
    session_title: str,
    tech_stack: str,
    readings: List[Tuple[str, str]],
    session_minutes: int = DEFAULT_SESSION_MINUTES,
    chosen_domain: str = "",
    allowed_scope: str = "",
    forbidden_scope: str = "",
    non_code: Optional[bool] = None,
    llm: Optional[LLMFn] = None,
    max_attempts: int = MAX_ATTEMPTS,
    session_id: str = "",
) -> LabGuideResult:
    """Sinh -> kiểm -> trả lỗi cụ thể -> sinh lại phần lỗi, tối đa `max_attempts` lần. Không ghi đĩa."""
    if not readings:
        raise GenerationError(f"Không có bài đọc nào của buổi '{session_title}' để dựng bài thực hành; hãy sinh bài đọc trước.")
    from core.course_nature import is_non_code_subject

    if non_code is None:
        non_code = is_non_code_subject(tech_stack=tech_stack, session_title=session_title)
    call = llm or _default_llm(session_id)
    slots = plan_labs(len(readings), session_minutes)
    domain_name, domain_block = _domain_context(chosen_domain)
    ctx = {
        "tech_stack": tech_stack, "session_title": session_title, "domain_name": domain_name, "domain_block": domain_block,
        "allowed_scope": allowed_scope, "forbidden_scope": forbidden_scope, "non_code": bool(non_code),
    }
    lesson_names = [name for name, _ in readings]
    order = ["open"] + [f"lab{s.n}" for s in slots] + ["close"]
    slot_by_key = {f"lab{s.n}": s for s in slots}

    parts: Dict[str, str] = {}
    pending = set(order)
    feedback: Dict[str, List[str]] = {}
    failures: Dict[str, str] = {}
    result = LabGuideResult()
    for attempt in range(1, max(1, max_attempts) + 1):
        result.attempts = attempt
        for key in order:
            if key not in pending:
                continue
            slot = slot_by_key.get(key)
            stage = "open" if key == "open" else "close" if key == "close" else "lab"
            try:
                raw = call(
                    _system_prompt(stage, slot, slots, lesson_names, ctx),
                    _user_prompt(key, slot, readings, parts, slots, feedback.get(key)),
                )
                parts[key] = _strip_wrapping_fence(raw)
                failures.pop(key, None)
            except Exception as err:  # lỗi gọi model: ghi lại, thử lần sau; không xuất bản im lặng
                failures[key] = f"Không sinh được phần này: {err}"
        missing = [k for k in order if k not in parts]
        found = {} if missing else check_lab_guide_parts(parts, slots, tech_stack, bool(non_code), forbidden_scope)
        for key, msg in failures.items():
            found.setdefault(key, []).append(msg)
        result.issues = [f"[{k}] {m}" for k, msgs in found.items() for m in msgs]
        if not found and not missing:
            break
        pending = set(found) | set(missing)
        feedback = {k: v for k, v in found.items() if v}
    if missing:
        raise GenerationError(f"Không sinh được các phần {', '.join(missing)} của lab guide '{session_title}': " + "; ".join(failures.values()))
    result.parts = parts
    result.markdown = assemble_lab_guide(parts, slots)
    return result


def write_manual_review_file(lab_dir: Union[str, Path], issues: List[str]) -> Optional[Path]:
    """Ghi `can_duyet_tay.md` cạnh lab_guide.md; không còn lỗi thì xóa tệp cũ và trả `None`."""
    path = Path(lab_dir) / MANUAL_REVIEW_FILE
    if not issues:
        if path.is_file():
            path.unlink()
        return None
    lines = [
        "# Bài thực hành cần giảng viên duyệt tay", "",
        "Bản `lab_guide.md` còn các lỗi dưới đây sau số lần sinh tối đa "
        "(kiểm lại bằng `python -m core.harness verify lab_guide.md --kind lab`). Hãy sửa hoặc sinh lại trước khi phát cho sinh viên.", "",
    ] + [f"- {msg}" for msg in issues] + [""]
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def generate_session_lab_guide(
    session_title: str,
    tech_stack: str,
    session_dir: Union[str, Path],
    chosen_domain: str = "",
    allowed_scope: str = "",
    forbidden_scope: str = "",
    session_id: str = "",
    session_minutes: int = DEFAULT_SESSION_MINUTES,
    llm: Optional[LLMFn] = None,
    **_ignored,
) -> dict:
    """Đọc các bài đọc của buổi, sinh `Bài thực hành/lab_guide.md`, ghi cờ cần duyệt tay nếu hết lượt vẫn lỗi."""
    session_dir = Path(session_dir)
    readings = read_session_readings(session_dir)
    result = generate_lab_guide(
        session_title, tech_stack, readings, session_minutes=session_minutes, chosen_domain=chosen_domain,
        allowed_scope=allowed_scope, forbidden_scope=forbidden_scope, llm=llm, session_id=session_id,
    )
    lab_dir = session_dir / LAB_DIR_NAME
    lab_dir.mkdir(parents=True, exist_ok=True)
    path = lab_dir / LAB_FILE_NAME
    path.write_text(result.markdown, encoding="utf-8")
    result.path = path
    write_manual_review_file(lab_dir, result.issues)
    if result.issues:
        print(f"  [Lab Guide] {session_title}: còn {len(result.issues)} lỗi sau {result.attempts} lần sinh; xem {lab_dir / MANUAL_REVIEW_FILE}")
    return {
        "status": "WARNING" if result.issues else "SUCCESS",
        "path": str(path),
        "issues": result.issues,
        "attempts": result.attempts,
        "labs": len(plan_labs(len(readings), session_minutes)),
    }


__all__ = [
    "LabSlot", "LabGuideResult", "plan_labs", "read_session_readings", "check_lab_guide_parts", "assemble_lab_guide",
    "generate_lab_guide", "generate_session_lab_guide", "write_manual_review_file",
    "LAB_DIR_NAME", "LAB_FILE_NAME", "MANUAL_REVIEW_FILE", "MAX_ATTEMPTS",
]
