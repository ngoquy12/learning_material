"""Cổng quiz lesson và quiz session (thư mục `lesson_quiz/`, `entrance_quiz/` và `exit_quiz/`).

Mỗi thư mục có đúng một tệp .md và đúng một tệp .xlsx (bỏ qua tệp khóa Office `~$*`).
`path` có thể là thư mục quiz hoặc một tệp nằm trong đó (khi đó dùng thư mục cha).

Cách xlsx mã hóa đáp án đúng (đo trên tệp thật của nodejs_ai_driven và reactjs_ai_driven):
cột `isCorrect` chứa chỉ số 1-4 (1 = A ... 4 = D), có thể là số nguyên hoặc chuỗi "1".."4".
Ở bộ lesson, các cột `right_1..right_6` luôn để trống; không dùng chúng để suy ra đáp án.

Bộ lesson theo chuẩn import quiz_import_template.xlsx (16 cột, một đáp án): nhãn câu theo MỘT trong hai bộ nhãn
(có mã / không mã) đúng thứ tự STT, đề không mở đầu bằng "Câu N:", và cùng các kiểm tra chống khoanh bừa như bộ session.

Bộ session theo chuẩn import session_quiz_import_template.xlsx: sheet `Template Import Quiz`, 14 cột
(`category` BAI_CU/BAI_MOI, `difficulty` theo mã/số/nhãn của mẫu, `explanation_1..4`). Md session không có
`**Giải thích:**`: lời giải từng phương án là dòng `- A: ...`. Bộ session còn bị kiểm chống khoanh bừa: độ dài đề,
độ dài và độ lệch giữa 4 phương án, tỉ lệ câu có đáp án đúng là phương án dài nhất (ngưỡng ở quiz_rules).
"""
from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass, replace
from pathlib import Path

from core.code_style import find_code_style_issues
from core.course_layout import FOLDERS
from core.harness.findings import Finding, GateResult
from core.harness.gates import GATES
from core.harness.options import VerifyOptions
from core.harness.quiz_rules import (
    ENTRANCE_PLAN,
    EXIT_PLAN,
    LESSON_TAG_SETS,
    SESSION_IMPORT_HEADERS,
    SESSION_IMPORT_SHEET,
    answer_position_issue,
    find_forbidden_options,
    find_referral_phrases,
    length_bias_issues,
    needs_review_path,
    normalize_difficulty,
    option_length_issue,
    plan_sequence,
    question_length_issue,
)
from core.harness.registry import normalize_name

LESSON_QUESTIONS, SESSION_QUESTIONS = 5, 45
# Điểm mỗi câu của quiz lesson: 1 (mẫu import LMS) hoặc 20 (5 câu x 20 = 100). Cả bộ phải cùng một giá trị.
LESSON_POINTS_ALLOWED = ("1", "20")
LESSON_TAGS = tuple(dict.fromkeys(tag for tags in LESSON_TAG_SETS for tag in tags))  # mọi nhãn hợp lệ (bộ có mã và bộ không mã)
LESSON_SHEET, SESSION_SHEET = "Template Import Quiz", SESSION_IMPORT_SHEET
LESSON_HEADERS = (
    "question_content", "type", "points",
    "answer_1", "answer_2", "answer_3", "answer_4", "answer_5", "answer_6",
    "right_1", "right_2", "right_3", "right_4", "right_5", "right_6", "isCorrect",
)
SESSION_HEADERS = SESSION_IMPORT_HEADERS

_Q_RE = re.compile(r"^###\s+Câu\s+(\d+)\s*(?:\((.+?)\))?\s*$")  # nhãn (TAG) bắt buộc ở bộ lesson, tùy chọn ở session
_OPT_RE = re.compile(r"^([A-D])\.\s+\S")
_ANS_RE = re.compile(r"\*\*Đáp án đúng:\*\*\s*([A-D](?:\s*,\s*[A-D])*)\b")


def _norm_answer(raw: str) -> str:
    """`A` giữ nguyên; nhiều đáp án `C, A` thành `A,C` (câu chọn nhiều đáp án của quiz session)."""
    return ",".join(sorted(set(re.findall(r"[A-D]", raw))))
_FEEDBACK_RE = re.compile(r"\*\*Phản hồi khi chọn sai:\*\*(.*?)(?=\n---|\Z)", re.S)
_FENCE = "```"
_NUMBERED_STEM = re.compile(r"^\s*Câu\s*\d+\s*[:.)-]", re.I)


def question_text_of(q: "QuizQuestion") -> str:
    """Phần đề của câu trong md (trước phương án A), để kiểm tiền tố 'Câu N:'."""
    return re.split(r"(?m)^[A-D]\.\s", q.stem, maxsplit=1)[0].strip()


@dataclass
class QuizQuestion:
    number: int
    tag: str
    options: dict[str, str]
    answer: str
    has_explanation: bool
    has_feedback: bool
    stem: str = ""  # đề bài, phương án, giải thích (không gồm phản hồi khi chọn sai)
    feedback: str = ""  # nội dung `**Phản hồi khi chọn sai:**`


def parse_quiz_md(text: str) -> list[QuizQuestion]:
    """Tách các câu `### Câu N (TAG)` hoặc `### Câu N`; phương án `A. `..`D. ` ngoài khối mã."""
    blocks: list[tuple[int, str, list[str]]] = []
    in_fence = False
    for line in text.splitlines():
        if line.lstrip().startswith(_FENCE):
            in_fence = not in_fence
        m = None if in_fence else _Q_RE.match(line)
        if m:
            blocks.append((int(m.group(1)), (m.group(2) or "").strip(), []))
        elif blocks:
            blocks[-1][2].append(line)
    questions = []
    for number, tag, lines in blocks:
        options: dict[str, str] = {}
        in_fence = False
        for line in lines:
            if line.lstrip().startswith(_FENCE):
                in_fence = not in_fence
                continue
            m = None if in_fence else _OPT_RE.match(line)
            if m and m.group(1) not in options:
                options[m.group(1)] = line[2:].strip()
        body = "\n".join(lines)
        am = _ANS_RE.search(body)
        fm = _FEEDBACK_RE.search(body)
        stem = _FEEDBACK_RE.sub("", body) if fm else body
        questions.append(QuizQuestion(
            number, tag, options, _norm_answer(am.group(1)) if am else "",
            "**Giải thích:**" in body, "**Phản hồi khi chọn sai:**" in body,
            stem=stem, feedback=fm.group(1).strip() if fm else "",
        ))
    return questions


_SET_TOKENS = ("dau_gio", "cuoi_gio")
_SET_ALIASES = {FOLDERS["entrance_quiz"].new: "dau_gio", FOLDERS["exit_quiz"].new: "cuoi_gio"}


def _set_token(name: str) -> str:
    n = normalize_name(name).replace(" ", "_").replace("-", "_")
    alias = next((token for key, token in _SET_ALIASES.items() if key in n), "")
    return alias or next((t for t in _SET_TOKENS if t in n), "")


def _find_sets(folder: Path, gate: str, result: GateResult, by_token: bool) -> list[tuple[str, Path | None, Path | None]]:
    """Trả [(tên bộ, md, xlsx)]. Bộ session nhóm theo `dau_gio`/`cuoi_gio`; tệp khác (.json, `~$`) bị bỏ qua."""
    groups: dict[str, dict[str, list[Path]]] = {}
    files_all = [p for p in sorted(folder.iterdir())
                 if p.is_file() and not p.name.startswith("~$") and p.suffix.lower() in (".md", ".xlsx")]
    exts = [p.suffix.lower() for p in files_all]
    single_set = exts.count(".md") == 1 and exts.count(".xlsx") == 1
    for p in files_all:
        ext = p.suffix.lower()
        token = _set_token(p.name) if by_token and not single_set else ""
        groups.setdefault(token, {".md": [], ".xlsx": []})[ext].append(p)
    if not groups:
        groups[""] = {".md": [], ".xlsx": []}
    sets = []
    for token, files in sorted(groups.items()):
        where = f" (bộ {token})" if token else ""
        picked = {}
        for ext, label in ((".md", "md"), (".xlsx", "xlsx")):
            fs = files[ext]
            if not fs:
                result.findings.append(Finding("error", gate, f"Thư mục quiz thiếu tệp {label}{where}", str(folder)))
            elif len(fs) > 1:
                names = ", ".join(p.name for p in fs)
                result.findings.append(Finding(
                    "error", gate, f"Có nhiều tệp {label}{where} ({names}), không xác định được tệp quiz", str(folder)))
            else:
                picked[label] = fs[0]
        sets.append((token, picked.get("md"), picked.get("xlsx")))
    return sets


def _read_rows(xlsx: Path, sheet: str, gate: str, result: GateResult) -> list[tuple] | None:
    import openpyxl

    try:
        wb = openpyxl.load_workbook(xlsx, read_only=True, data_only=True)
    except Exception as exc:  # tệp hỏng
        result.findings.append(Finding("error", gate, f"Không mở được xlsx: {exc}", xlsx.name))
        return None
    try:
        if sheet not in wb.sheetnames:
            result.findings.append(Finding(
                "error", gate, f"xlsx thiếu sheet `{sheet}` (có: {', '.join(wb.sheetnames)})", xlsx.name))
            return None
        return [tuple(r) for r in wb[sheet].iter_rows(values_only=True)]
    finally:
        wb.close()


def _check_headers(rows: list[tuple], expected: tuple, gate: str, result: GateResult, name: str) -> bool:
    header = list(rows[0]) if rows else []
    while header and header[-1] is None:
        header.pop()
    if tuple(header) != expected:
        result.findings.append(Finding(
            "error", gate,
            f"Hàng tiêu đề xlsx không khớp: cần {len(expected)} tiêu đề ({', '.join(expected)}); "
            f"có {len(header)}: {', '.join(map(str, header))}",
            name))
        return False
    return True


def _data_rows(rows: list[tuple]) -> tuple[list[tuple], int]:
    """Hàng dữ liệu (bỏ hàng trống ở cuối) và số hàng trống nằm giữa dữ liệu."""
    blank = lambda r: not any(c is not None and str(c).strip() != "" for c in r)
    body = list(rows[1:])
    while body and blank(body[-1]):
        body.pop()
    return [r for r in body if not blank(r)], sum(1 for r in body if blank(r))


def _letter(value) -> str:
    """Chỉ số 1-4 thành chữ A-D; nhiều đáp án `1,3` thành `A,C`; giá trị không hợp lệ thành chuỗi rỗng."""
    parts = [p for p in str(value).replace(" ", "").split(",") if p]
    try:
        nums = sorted({int(p) for p in parts})
    except ValueError:
        return ""
    if not nums or any(not 1 <= n <= 4 for n in nums):
        return ""
    return ",".join("ABCD"[n - 1] for n in nums)


def _check_md(questions: list[QuizQuestion], expected: int, gate: str, result: GateResult, md_name: str,
              lesson: bool) -> None:
    def err(msg: str):
        result.findings.append(Finding("error", gate, msg, md_name))

    if not questions:
        err("Quiz: không nhận ra tiêu đề câu hỏi dạng '### Câu N' (bộ lesson: '### Câu N (TAG)')")
    if len(questions) != expected:
        err(f"Quiz phải có đúng {expected} câu, hiện có {len(questions)}")
    numbers = [q.number for q in questions]
    if numbers != list(range(1, len(questions) + 1)):
        err(f"Số thứ tự câu không liên tục từ 1: {numbers}")
    if lesson and questions and all(q.tag in LESSON_TAGS for q in questions):
        tags = tuple(q.tag for q in questions)
        if tags not in LESSON_TAG_SETS:
            err("Nhãn các câu phải theo đúng thứ tự STT 1-5 của MỘT bộ nhãn: "
                + " hoặc ".join(", ".join(s) for s in LESSON_TAG_SETS) + f"; hiện có: {', '.join(tags)}")
    for q in questions:
        label = f"Câu {q.number}"
        if lesson and q.tag not in LESSON_TAGS:
            err(f"{label}: nhãn `{q.tag}` không hợp lệ (cần một trong {', '.join(LESSON_TAGS)})")
        if lesson and _NUMBERED_STEM.match(question_text_of(q)):
            err(f"{label}: đề không được mở đầu bằng 'Câu N:' (tiêu đề `### Câu N` đã đánh số)")
        if list(q.options) != ["A", "B", "C", "D"]:
            err(f"{label}: cần đúng 4 phương án A-D, có {', '.join(q.options) or 'không có'}")
        if not q.answer:
            err(f"{label}: thiếu `**Đáp án đúng:**` hợp lệ (A-D)")
        if lesson:
            if not q.has_explanation:
                err(f"{label}: thiếu `**Giải thích:**`")
            if not q.has_feedback:
                err(f"{label}: thiếu `**Phản hồi khi chọn sai:**`")
        for phrase in find_referral_phrases(q.stem):
            err(f"{label}: viện dẫn nguồn '{phrase}' (đề bài, phương án và lời giải phải đứng độc lập, không trỏ tới slide, video, bài đọc hay số mục)")
        for phrase in find_referral_phrases(q.feedback):
            err(f"{label}: phản hồi khi chọn sai viện dẫn nguồn '{phrase}'; chỉ nêu khái niệm cần ôn và hiểu lầm thường gặp")
        for opt in find_forbidden_options(list(q.options.values())):
            err(f"{label}: phương án chung chung bị cấm: '{opt}'")


def _check_distribution(questions: list[QuizQuestion], gate: str, result: GateResult, md_name: str, lesson: bool) -> None:
    """Phân bố vị trí đáp án đúng: cảnh báo ở quiz lesson (5 câu), lỗi ở bộ 45 câu session."""
    issue = answer_position_issue([q.answer for q in questions if "," not in q.answer])
    if issue:
        result.findings.append(Finding("warning" if lesson else "error", gate, issue, md_name))


def _check_matrix(rows: list[tuple], headers: tuple, set_label: str, gate: str, result: GateResult, xlsx_name: str) -> None:
    """Ma trận độ khó và nhóm của bộ session phải đúng ma trận đầu giờ hoặc cuối giờ của skill quizz_session."""
    di, ci = headers.index("difficulty"), headers.index("category")

    def norm(row: tuple) -> tuple[str, str]:
        diff = normalize_difficulty(row[di] if di < len(row) else None)
        return diff, str(row[ci] if ci < len(row) else "").strip().upper()

    actual = [norm(r) for r in rows]
    plans = {"dau_gio": ENTRANCE_PLAN, "cuoi_gio": EXIT_PLAN}
    candidates = [plans[set_label]] if set_label in plans else list(plans.values())
    expected = [[(d, c.upper()) for d, c in plan_sequence(plan)] for plan in candidates]
    if actual in expected:
        return
    where = " hoặc ".join(
        ", ".join(f"{n} câu độ khó {d} nhóm {c}" for n, d, c, _ in plan) for plan in candidates)
    result.findings.append(Finding(
        "error", gate, f"Ma trận độ khó/nhóm (cột difficulty, category) không đúng chuẩn quizz_session ({where})", xlsx_name))


def _outside_html_code(text: str) -> str:
    """Bỏ phần đã nằm trong <pre>/<code>: backtick ở đó là mã thật (template literal), không phải markdown."""
    return re.sub(r"<(pre|code)\b[^>]*>.*?</\1>", " ", text, flags=re.S)


def _check_guessing(rows: list[tuple], headers: tuple, gate: str, result: GateResult, xlsx_name: str) -> None:
    """Chống khoanh bừa trên hàng xlsx: đề ngắn, 4 phương án cùng cỡ, đáp án đúng không thường là phương án dài nhất.

    Dùng cho cả bộ session (14 cột, có `explanation_1..4`) và bộ lesson (16 cột)."""
    qi, ki = headers.index("question_content"), headers.index("isCorrect")
    ai = [headers.index(f"answer_{n}") for n in range(1, 5)]
    ei = [headers.index(f"explanation_{n}") for n in range(1, 5)] if "explanation_1" in headers else []
    cell = lambda row, i: "" if i >= len(row) or row[i] is None else str(row[i])
    items = []
    for n, row in enumerate(rows, 1):
        options = [cell(row, i) for i in ai]
        if any("`" in _outside_html_code(text) for text in [cell(row, qi), *options, *[cell(row, i) for i in ei]]):
            result.findings.append(Finding(
                "error", gate, f"Câu {n}: ô xlsx còn mã kiểu markdown (backtick); LMS cần HTML, xuất lại bằng core/quiz_excel.py", xlsx_name))
        for issue in (question_length_issue(cell(row, qi)), option_length_issue(options)):
            if issue:
                result.findings.append(Finding("error", gate, f"Câu {n}: {issue}", xlsx_name))
        if ei and any(not cell(row, i).strip() for i in ei):
            result.findings.append(Finding("warning", gate, f"Câu {n}: thiếu lời giải cho một số phương án (explanation_1..4)", xlsx_name))
        letter = _letter(row[ki] if ki < len(row) else None)
        if letter and "," not in letter:
            items.append((options, "ABCD".index(letter)))
    for issue in length_bias_issues(items):
        result.findings.append(Finding("error", gate, issue, xlsx_name))


def _check_session_types(rows: list[tuple], headers: tuple, gate: str, result: GateResult, xlsx_name: str) -> None:
    """Quiz session: type phải là MULTIPLE_CHOICE khi có nhiều đáp án đúng, SINGLE_CHOICE khi một đáp án (mẫu import cho phép cả hai)."""
    if "type" not in headers:
        return
    ti, ki = headers.index("type"), headers.index("isCorrect")
    for n, row in enumerate(rows, 1):
        kind = str(row[ti] if ti < len(row) and row[ti] is not None else "").strip() or "SINGLE_CHOICE"
        letters = _letter(row[ki] if ki < len(row) else None)
        want = "MULTIPLE_CHOICE" if "," in letters else "SINGLE_CHOICE"
        if letters and kind != want:
            result.findings.append(Finding(
                "error", gate, f"Câu {n}: type phải là {want} (isCorrect={letters}), hiện là {kind!r}", xlsx_name))


def _check_lesson_columns(rows: list[tuple], headers: tuple, gate: str, result: GateResult, xlsx_name: str) -> None:
    """Quiz lesson một đáp án theo mẫu import: type SINGLE_CHOICE, points 1 hoặc 20 (cùng giá trị cho cả bộ), answer_5/6 và right_1..6 để trống."""
    ti, pi = headers.index("type"), headers.index("points")
    empty = [headers.index(h) for h in ("answer_5", "answer_6", "right_1", "right_2", "right_3", "right_4", "right_5", "right_6")]
    seen_points: set[str] = set()
    for n, row in enumerate(rows, 1):
        get = lambda i: row[i] if i < len(row) else None
        if str(get(ti) or "").strip() != "SINGLE_CHOICE":
            result.findings.append(Finding("error", gate, f"Câu {n}: type phải là SINGLE_CHOICE, hiện là {get(ti)!r}", xlsx_name))
        points = str(get(pi) or "").strip()
        seen_points.add(points)
        if points not in LESSON_POINTS_ALLOWED:
            result.findings.append(Finding("error", gate, f"Câu {n}: points phải là {' hoặc '.join(LESSON_POINTS_ALLOWED)}, hiện là {get(pi)!r}", xlsx_name))
        if any(get(i) not in (None, "") for i in empty):
            result.findings.append(Finding("error", gate, f"Câu {n}: answer_5, answer_6 và right_1..right_6 phải để trống", xlsx_name))
    if len(seen_points) > 1:
        result.findings.append(Finding("error", gate, f"points phải cùng một giá trị cho cả bộ, hiện có {sorted(seen_points)}", xlsx_name))


def _check_set(md: Path | None, xlsx: Path | None, label: str, gate: str, result: GateResult,
               lesson: bool) -> int:
    expected_n = LESSON_QUESTIONS if lesson else SESSION_QUESTIONS
    headers = LESSON_HEADERS if lesson else SESSION_HEADERS
    pre = f"[bộ {label}] " if label else ""
    start = len(result.findings)
    questions: list[QuizQuestion] = []
    if md is not None:
        try:
            md_text = md.read_text(encoding="utf-8")
            questions = parse_quiz_md(md_text)
        except (OSError, UnicodeDecodeError) as exc:
            result.findings.append(Finding("error", gate, f"Không đọc được md: {exc}", md.name))
        else:
            _check_md(questions, expected_n, gate, result, md.name, lesson)
            _check_distribution(questions, gate, result, md.name, lesson)
            if not lesson:
                from core.harness.quiz_rules import near_duplicate_pairs

                # So chữ: từ 75% là lỗi; 60-75% thường là cùng một lỗi viết lại bằng mã khác, chỉ cảnh báo để người duyệt xem.
                for i, j, ratio in near_duplicate_pairs([q.stem for q in questions], threshold=0.6):
                    result.findings.append(Finding(
                        "error" if ratio >= 0.75 else "warning", gate,
                        f"Câu {questions[j].number} gần trùng câu {questions[i].number} (giống {ratio:.0%} phần đề); "
                        "mỗi tình huống, đoạn mã hay lỗi chỉ hỏi một lần", md.name))
            for issue in find_code_style_issues(md_text):
                result.findings.append(Finding("error", gate, issue, md.name))
    if xlsx is not None:
        rows = _read_rows(xlsx, LESSON_SHEET if lesson else SESSION_SHEET, gate, result)
        if rows is not None and _check_headers(rows, headers, gate, result, xlsx.name):
            data, blanks = _data_rows(rows)
            if blanks:
                result.findings.append(Finding(
                    "error", gate, f"xlsx có {blanks} hàng trống nằm giữa dữ liệu (làm lệch so khớp theo thứ tự)", xlsx.name))
            if len(data) != expected_n:
                result.findings.append(Finding(
                    "error", gate, f"xlsx phải có {expected_n} hàng dữ liệu, hiện có {len(data)}", xlsx.name))
            if md is not None and len(data) != len(questions):
                result.findings.append(Finding(
                    "error", gate, f"Số hàng dữ liệu xlsx ({len(data)}) khác số câu md ({len(questions)})", xlsx.name))
            if not lesson and len(data) == expected_n:
                set_kind = label or _set_token(xlsx.name) or (_set_token(md.name) if md is not None else "")
                _check_matrix(data, headers, set_kind, gate, result, xlsx.name)
            _check_guessing(data, headers, gate, result, xlsx.name)
            if not lesson:
                _check_session_types(data, headers, gate, result, xlsx.name)
            if lesson:
                _check_lesson_columns(data, headers, gate, result, xlsx.name)
            col = headers.index("isCorrect")
            for row, q in zip(data, questions):
                shown = row[col] if col < len(row) else None
                got = _letter(shown)
                if got != q.answer:
                    result.findings.append(Finding(
                        "error", gate,
                        f"Câu {q.number}: đáp án xlsx `isCorrect`={shown!r} ({got or 'không hợp lệ'}) "
                        f"khác đáp án md ({q.answer or 'thiếu'})", xlsx.name))
        marker = needs_review_path(xlsx)
        if marker.is_file():
            try:
                reasons = json.loads(marker.read_text(encoding="utf-8")).get("reasons", [])
            except (OSError, ValueError, AttributeError):
                reasons = []
            detail = "; ".join(str(r) for r in reasons[:3]) or "không đọc được lý do"
            # Quiz lesson bị người phản biện từ chối cả ba lần: nội dung sai, không chỉ là câu cần xem lại.
            result.findings.append(Finding(
                "error" if lesson else "warning", gate,
                f"Bộ quiz còn câu vi phạm sau 3 lần sinh, cần giảng viên duyệt tay ({marker.name}): {detail}", xlsx.name))
    if pre:
        result.findings[start:] = [replace(f, message=pre + f.message) for f in result.findings[start:]]
    return len(questions)


def _check_quiz(path: Path, kind: str, lesson: bool) -> GateResult:
    start = time.perf_counter()
    path = Path(path)
    result = GateResult(kind=kind, path=str(path), gate=kind)
    folder = path.parent if path.is_file() else path
    try:
        counts = {}
        for label, md, xlsx in _find_sets(folder, kind, result, by_token=not lesson):
            counts[label or "-"] = _check_set(md, xlsx, label, kind, result, lesson)
        result.detail["questions"] = counts
    except OSError as exc:
        result.findings.append(Finding("error", kind, f"Không đọc được thư mục quiz: {exc}", str(folder)))
    result.duration_s = time.perf_counter() - start
    return result


def check_quiz_lesson(path: Path, opts: VerifyOptions) -> GateResult:
    return _check_quiz(path, "quiz_lesson", lesson=True)


def check_quiz_session(path: Path, opts: VerifyOptions) -> GateResult:
    return _check_quiz(path, "quiz_session", lesson=False)


GATES["quiz_lesson"] = check_quiz_lesson
GATES["quiz_session"] = check_quiz_session
