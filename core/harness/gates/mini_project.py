"""Cổng mini project: thư mục `Mini project/` của buổi mini project.

Cấu trúc:
    de_bai_mini_project.md, tieu_chi_cham_diem_ai.md, starter/ (khung mã + tests/ công khai)
    tai_lieu_giang_vien/{dap_an_mau/, test_an/tests/, huong_dan_cham.md}

Tĩnh: đủ tệp, đề có đúng 6 mục `###` theo thứ tự, tiêu chí chấm tổng 100 điểm và một mục điểm cộng, quy tắc văn bản (từ cấm,
emoji, thẻ ngoặc vuông, chữ in hoa), test công khai giống hệt ở starter và đáp án mẫu, số test công khai và test ẩn.
Với `--runtime`: đáp án mẫu chạy cùng test công khai + test ẩn phải đạt 100%; starter chạy test công khai phải còn test đỏ.
Quy tắc cho model nằm ở skills/mini_project_generator/SKILL.md.
"""
from __future__ import annotations

import re
import shutil
import tempfile
from pathlib import Path

from core.harness.findings import Finding, GateResult
from core.harness.gates import GATES
from core.harness.options import VerifyOptions
from core.harness.runners import RunnerError, ToolUnavailable
from core.harness.runners import pytest_runner
from core.harness.text_rules import find_all_caps, find_banned_words, find_bracket_tags, find_emoji

GATE = "mini_project"
BRIEF, CRITERIA, STARTER, TEACHER = "de_bai_mini_project.md", "tieu_chi_cham_diem_ai.md", "starter", "tai_lieu_giang_vien"
SOLUTION, HIDDEN, GUIDE = "dap_an_mau", "test_an", "huong_dan_cham.md"
SECTIONS = ("mục tiêu", "bối cảnh", "yêu cầu chức năng", "cấu trúc dữ liệu", "kế hoạch", "nộp bài")
PUBLIC_MIN, HIDDEN_MIN = 6, 8
MUTANTS, MUTATION_THRESHOLD = 14, 0.8
_H3_RE = re.compile(r"^###\s+(.*)$")
_TEST_FN_RE = re.compile(r"^def (test_\w+)\s*\(", re.MULTILINE)
_POINTS_RE = re.compile(r"^####\s+.*?(\d+(?:[.,]\d+)?)\s*điểm\W*$", re.IGNORECASE)
_FENCE_RE = re.compile(r"```.*?```", re.DOTALL)


def _test_files(root: Path) -> dict[str, str]:
    if not root.is_dir():
        return {}
    return {p.relative_to(root).as_posix(): p.read_text(encoding="utf-8", errors="replace")
            for p in sorted(root.rglob("test_*.py"))}


def _count_tests(files: dict[str, str]) -> int:
    return sum(len(_TEST_FN_RE.findall(code)) for code in files.values())


def _text_findings(name: str, text: str) -> list[str]:
    prose = _FENCE_RE.sub("", text)
    out = [f"{name}: dùng từ/cụm bị cấm '{w}'" for w in find_banned_words(prose)]
    out += [f"{name}: có emoji" for _ in find_emoji(prose)[:1]]
    out += [f"{name}: thẻ ngoặc vuông '{t}'" for t in find_bracket_tags(prose)[:3]]
    out += [f"{name}: chữ in hoa toàn bộ '{t}'" for t in find_all_caps(prose)[:3]]
    return out


def static_findings(folder: Path) -> list[str]:
    errors: list[str] = []
    english = (folder / "mini_project_brief.md").is_file()  # chuẩn đặt tên tiếng Anh; học liệu cũ giữ tên cũ
    names = ("mini_project_brief.md", "grading_criteria.md", "teacher_materials", "reference_solutions", "hidden_tests",
             "grading_guide.md") if english else (BRIEF, CRITERIA, TEACHER, SOLUTION, HIDDEN, GUIDE)
    brief_name, criteria_name, teacher_name, solution_name, hidden_name, guide_name = names
    brief, criteria = folder / brief_name, folder / criteria_name
    teacher = folder / teacher_name
    for path, label in ((brief, BRIEF), (criteria, CRITERIA), (folder / STARTER, f"{STARTER}/"),
                        (teacher / SOLUTION, f"{TEACHER}/{SOLUTION}/"), (teacher / HIDDEN, f"{TEACHER}/{HIDDEN}/"),
                        (teacher / GUIDE, f"{TEACHER}/{GUIDE}")):
        if not path.exists():
            errors.append(f"Thiếu {label}")
    if errors:
        return errors

    text = brief.read_text(encoding="utf-8")
    heads = [m.group(1).strip().lower() for m in map(_H3_RE.match, text.splitlines()) if m]
    if len(heads) != len(SECTIONS) or any(key not in head for key, head in zip(SECTIONS, heads)):
        errors.append(f"Đề phải có đúng {len(SECTIONS)} mục ### theo thứ tự: " + ", ".join(SECTIONS)
                      + f"; hiện có: {heads}")
    errors += _text_findings(BRIEF, text)
    crit = criteria.read_text(encoding="utf-8")
    errors += _text_findings(CRITERIA, crit)
    main, bonus = 0.0, 0
    for line in crit.splitlines():
        m = _POINTS_RE.match(line.strip())
        if not m:
            continue
        if "bonus" in line.lower() or "điểm cộng" in line.lower():
            bonus += 1
        else:
            main += float(m.group(1).replace(",", "."))
    if abs(main - 100) > 0.01:
        errors.append(f"Tiêu chí chấm: các mục chính phải tổng 100 điểm, hiện {main:g}")
    if bonus != 1:
        errors.append(f"Tiêu chí chấm: cần đúng 1 mục điểm cộng, hiện {bonus}")

    public = _test_files(folder / STARTER)
    solution_tests = _test_files(teacher / SOLUTION)
    hidden = _test_files(teacher / HIDDEN)
    if public != {k: v for k, v in solution_tests.items() if k in public} or set(public) - set(solution_tests):
        errors.append("Test công khai ở starter và ở đáp án mẫu phải giống hệt nhau")
    if _count_tests(public) < PUBLIC_MIN:
        errors.append(f"Cần ít nhất {PUBLIC_MIN} test công khai, hiện {_count_tests(public)}")
    if _count_tests(hidden) < HIDDEN_MIN:
        errors.append(f"Cần ít nhất {HIDDEN_MIN} test ẩn, hiện {_count_tests(hidden)}")
    clash = set(_TEST_FN_RE.findall("\n".join(public.values()))) & set(_TEST_FN_RE.findall("\n".join(hidden.values())))
    if clash:
        errors.append("Test ẩn trùng tên test công khai: " + ", ".join(sorted(clash)[:5]))
    if set(public) & set(hidden):
        errors.append("Tệp test ẩn trùng tên tệp test công khai: " + ", ".join(sorted(set(public) & set(hidden))))
    return errors


def runtime_findings(folder: Path) -> list[str]:
    """Đáp án mẫu + test ẩn phải xanh 100%; starter với test công khai phải còn test đỏ."""
    errors: list[str] = []
    english = (folder / "mini_project_brief.md").is_file()
    teacher = folder / ("teacher_materials" if english else TEACHER)
    solution_name, hidden_name = ("reference_solutions", "hidden_tests") if english else (SOLUTION, HIDDEN)
    work = Path(tempfile.mkdtemp(prefix="mini_project_"))
    try:
        shutil.copytree(teacher / solution_name, work / "solution")
        shutil.copytree(teacher / hidden_name, work / "solution", dirs_exist_ok=True)
        full = pytest_runner.run_pytest(work / "solution")
    finally:
        shutil.rmtree(work, ignore_errors=True)
    if full.get("error") or full.get("suite_errors"):
        errors.append("Đáp án mẫu + test ẩn không chạy được: " + "; ".join(full.get("suite_errors") or [full.get("error", "")])[:400])
    elif not full["ok"]:
        errors.append(f"Đáp án mẫu chưa đạt {full['failed']}/{full['total']} test (công khai + ẩn): "
                      + ", ".join(full["failed_tests"][:8]))
    else:
        # Test chấm thật nên chặt hơn bài tập: bắt được ít nhất 80% bản cài sai (core/harness/mutation.py).
        from core.harness.mutation import mutation_findings

        merged = Path(tempfile.mkdtemp(prefix="mini_project_mut_"))
        try:
            shutil.copytree(teacher / solution_name, merged / "p")
            shutil.copytree(teacher / hidden_name, merged / "p", dirs_exist_ok=True)
            weak, _ = mutation_findings(merged / "p", max_mutants=MUTANTS, threshold=MUTATION_THRESHOLD)
        finally:
            shutil.rmtree(merged, ignore_errors=True)
        errors += weak
    starter = pytest_runner.run_pytest(folder / STARTER)
    if starter.get("error") or starter.get("suite_errors"):
        errors.append("Starter không chạy được test công khai (lỗi import/cú pháp): "
                      + "; ".join(starter.get("suite_errors") or [starter.get("error", "")])[:400])
    elif starter["total"] and starter["failed"] == 0:
        errors.append("Starter đã đạt hết test công khai: khung mã phải còn phần để học viên làm")
    return errors


def check_mini_project(path: Path, opts: VerifyOptions) -> GateResult:
    folder = Path(path)
    result = GateResult(kind=GATE, path=str(folder), gate=GATE)
    errors = static_findings(folder)
    if not errors and opts.runtime:
        try:
            errors += runtime_findings(folder)
        except ToolUnavailable as exc:
            result.skipped_reason = str(exc)
        except RunnerError as exc:
            errors.append(f"Không chạy được pytest: {exc}")
    result.findings = [Finding("error", GATE, m) for m in errors]
    return result


GATES[GATE] = check_mini_project
