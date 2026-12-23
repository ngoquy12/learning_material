#!/usr/bin/env python3
"""Dựng quiz của một lesson hoặc quiz session (đầu giờ, cuối giờ) từ spec JSON, bằng hàm xuất của repo.

  python .../build_quiz.py lesson  quiz_lesson.json  --out "<thư mục bài>/Quizz lesson"
  python .../build_quiz.py session quiz_session.json --out "<thư mục buổi>/Quizz session" [--dry]

Tác tử chỉ viết câu hỏi, đáp án đúng, nhiễu, lời giải. Script lo: nhãn loại câu theo STT, vị trí đáp án đúng (xoay xác định, cân
bằng), điểm, quiz.json, quiz.md và xlsx theo mẫu import LMS, kèm kiểm trước theo luật của cổng (độ dài, từ cấm, viện dẫn nguồn,
phương án cấm, đáp án đúng quá nổi bật).

Chạy từ gốc repo (cần core/ của dự án). Lược đồ spec: reference/lesson_spec.md. Mã thoát: 0 ghi được; 1 spec sai; 2 thiếu core/.
"""
from __future__ import annotations

import argparse
import copy
import json
import random
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = next((p for p in [HERE, *HERE.parents] if (p / "core" / "quiz_excel.py").exists()), None)
if REPO is None:
    print("Không thấy core/quiz_excel.py: chạy script này trong repo Learning-Material.")
    sys.exit(2)
sys.path.insert(0, str(REPO))

from core.harness.quiz_rules import (  # noqa: E402
    ENTRANCE_PLAN, EXIT_PLAN, LESSON_TAGS_NON_CODE, answer_position_issue, correct_is_unique_extreme, find_forbidden_options,
    find_referral_phrases, length_bias_issues, near_duplicate_pairs, option_length_issue, question_length_issue)
from core.harness.text_rules import find_banned_words, find_emoji  # noqa: E402
from core.quiz_engine import balance_session_answers  # noqa: E402
from core.quiz_excel import (  # noqa: E402
    export_lesson_quiz_to_excel, export_quiz_to_excel, write_lesson_quiz_markdown, write_session_quiz_markdown)

LESSON_BASE_POSITIONS = [0, 2, 1, 3, 0]  # A C B D A, xoay thêm theo số lesson để các lesson không trùng khuôn
POINTS_PER_LESSON_QUESTION = 20


def text_issues(label: str, blob: str) -> list[str]:
    out = []
    for p in find_referral_phrases(blob):
        out.append(f"{label}: viện dẫn nguồn {p!r}.")
    for w in find_banned_words(blob):
        out.append(f"{label}: từ cấm {w!r}.")
    if find_emoji(blob):
        out.append(f"{label}: có emoji.")
    return out


def build_lesson(spec: dict, out_dir: Path) -> int:
    errs: list[str] = []
    for k in ("course_code", "buoi", "lms_session", "lesson", "lesson_name", "items"):
        if k not in spec:
            errs.append(f"spec thiếu {k!r}.")
    if errs:
        print("Spec chưa đạt:", *errs, sep="\n - ")
        return 1
    items = spec["items"]
    if len(items) != 5:
        errs.append(f"quiz lesson cần đúng 5 câu (có {len(items)}).")
    out_items = []
    for n, it in enumerate(items, 1):
        for k in ("stem", "correct", "wrong", "explanation", "feedback"):
            if not it.get(k):
                errs.append(f"Câu {n}: thiếu {k!r}.")
        wrong = it.get("wrong") or []
        if len(wrong) != 3:
            errs.append(f"Câu {n}: cần đúng 3 phương án nhiễu (có {len(wrong)}).")
            continue
        target = (LESSON_BASE_POSITIONS[(n - 1) % 5] + int(spec["lesson"]) - 1) % 4
        options = list(wrong)
        options.insert(target, it["correct"])
        if issue := question_length_issue(it["stem"]):
            errs.append(f"Câu {n}: {issue}")
        if issue := option_length_issue(options):
            errs.append(f"Câu {n}: {issue}")
        for o in find_forbidden_options(options):
            errs.append(f"Câu {n}: phương án cấm {o!r}.")
        if not it["feedback"].startswith("Chưa chính xác"):
            errs.append(f"Câu {n}: phản hồi khi chọn sai nên mở bằng 'Chưa chính xác!' (mẫu của bộ).")
        errs += text_issues(f"Câu {n}", " ".join([it["stem"], *options, it["explanation"], it["feedback"]]))
        out_items.append({
            "stt": n, "question_type": LESSON_TAGS_NON_CODE[n - 1], "question": it["stem"], "options": options,
            "correct_option_index": target, "explanation": it["explanation"], "instant_feedback": it["feedback"],
            "time_limit_sec": 30, "points": POINTS_PER_LESSON_QUESTION})
    if errs:
        print("Spec chưa đạt:", *errs, sep="\n - ")
        return 1
    letters = ["ABCD"[q["correct_option_index"]] for q in out_items]
    if issue := answer_position_issue(letters):
        print("Cảnh báo vị trí đáp án:", issue)
    code, buoi, lms, les = spec["course_code"], int(spec["buoi"]), int(spec["lms_session"]), int(spec["lesson"])
    title = f"{code} - Session {lms:02d} - Lesson {les:02d}"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "quiz.json").write_text(json.dumps(out_items, ensure_ascii=False, indent=2), encoding="utf-8")
    write_lesson_quiz_markdown(out_items, str(out_dir / "quiz.md"), title)
    export_lesson_quiz_to_excel(out_items, str(out_dir / f"Quizz_Session{buoi:02d}_Lesson{les:02d}.xlsx"))
    print(f"Đã ghi {out_dir} | tên bộ đề trên LMS: {title} | vị trí đúng: {''.join(letters)}")
    return 0


def _qdict(item: dict) -> dict:
    opts = item["options"]
    q = {"question_content": item["stem"], "isCorrect": 1}
    for i, (text, expl) in enumerate(opts, 1):
        q[f"answer_{i}"], q[f"explanation_answer_{i}"] = text, expl
    return q


def _finalize(items: list[dict], plan) -> list[dict]:
    qs = [_qdict(i) for i in items]
    expected = sum(n for n, *_ in plan)
    if len(qs) != expected:
        raise ValueError(f"cần {expected} câu, có {len(qs)}.")
    idx = 0
    for count, diff, cat, bloom in plan:
        for _ in range(count):
            qs[idx].update({"STT": idx + 1, "difficulty": diff, "category": cat, "bloom": bloom})
            idx += 1
    return qs


def _precheck(name: str, qs: list[dict]) -> list[str]:
    errs, pairs = [], []
    for q in qs:
        n = q["STT"]
        opts = [q[f"answer_{i}"] for i in range(1, 5)]
        if len({o.strip() for o in opts}) != 4:
            errs.append(f"{name} câu {n}: có phương án trùng nhau.")
        for issue in (question_length_issue(q["question_content"]), option_length_issue(opts)):
            if issue:
                errs.append(f"{name} câu {n}: {issue}")
        for o in find_forbidden_options(opts):
            errs.append(f"{name} câu {n}: phương án cấm {o!r}.")
        errs += text_issues(f"{name} câu {n}", " ".join([q["question_content"], *opts, *(q[f"explanation_answer_{i}"] for i in range(1, 5))]))
        pairs.append((opts, int(q["isCorrect"]) - 1))
    longest = sum(correct_is_unique_extreme(o, i)[0] for o, i in pairs)
    shortest = sum(correct_is_unique_extreme(o, i)[1] for o, i in pairs)
    print(f"  {name}: đúng là dài nhất duy nhất {longest}/45 (tối đa 11), ngắn nhất duy nhất {shortest}/45 (tối đa 15)")
    for i, j, r in near_duplicate_pairs([q["question_content"] for q in qs], threshold=0.6):
        print(f"  {name}: gần trùng câu {qs[i]['STT']} và {qs[j]['STT']} ({r:.0%})")
    return errs


def build_session(spec: dict, out_dir: Path, dry: bool) -> int:
    for k in ("course_code", "buoi", "lms_session", "topic_slug", "entrance", "exit"):
        if k not in spec:
            print(f"Spec thiếu {k!r}.")
            return 1
    seed = int(spec.get("seed", 20260101 + int(spec["buoi"])))
    rng = random.Random(seed)
    try:
        ent = _finalize(spec["entrance"], ENTRANCE_PLAN)
        ext = _finalize(spec["exit"], EXIT_PLAN)
    except (ValueError, KeyError, TypeError) as e:
        print("Spec chưa đạt:", e)
        return 1
    for name, qs in (("đầu giờ", ent), ("cuối giờ", ext)):
        for q in qs:
            if any(len(it) != 2 for it in [(q[f"answer_{i}"], q[f"explanation_answer_{i}"]) for i in range(1, 5)]):
                print("Mỗi phương án cần (nội dung, lời giải).")
                return 1
    balance_session_answers(ent, rng)
    balance_session_answers(ext, rng)
    errs = _precheck("Đầu giờ", ent) + _precheck("Cuối giờ", ext)
    for name, qs in (("Đầu giờ", ent), ("Cuối giờ", ext)):
        print(f"  {name}: vị trí đáp án đúng", dict(sorted(Counter('ABCD'[int(q['isCorrect']) - 1] for q in qs).items())))
    if errs:
        print("Spec chưa đạt:", *errs, sep="\n - ")
        return 1
    if dry:
        print("Kiểm khô đạt, chưa ghi tệp.")
        return 0
    code, buoi, lms, slug = spec["course_code"], int(spec["buoi"]), int(spec["lms_session"]), spec["topic_slug"]
    out_dir.mkdir(parents=True, exist_ok=True)
    export_quiz_to_excel(ent, str(out_dir / f"Session{buoi:02d}._Quizz_Dau_Gio_{slug}.xlsx"))
    write_session_quiz_markdown(ent, str(out_dir / "quizz_dau_gio.md"), f"{code} - Session {lms:02d} - Entrance Quiz (Ngân hàng 45 câu)")
    export_quiz_to_excel(ext, str(out_dir / f"Session{buoi:02d}._Quizz_Cuoi_Gio_{slug}.xlsx"))
    write_session_quiz_markdown(ext, str(out_dir / "quizz_cuoi_gio.md"), f"{code} - Session {lms:02d} - Exit Quiz (Ngân hàng 45 câu)")
    print(f"Đã ghi {out_dir}. Chạy tiếp: python -m core.harness verify \"{out_dir}\" --kind quiz_session")
    return 0


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kind", choices=["lesson", "session"])
    ap.add_argument("spec")
    ap.add_argument("--out", required=True)
    ap.add_argument("--dry", action="store_true", help="session: chỉ kiểm, không ghi tệp")
    a = ap.parse_args()
    spec = json.loads(Path(a.spec).read_text(encoding="utf-8"))
    out = Path(a.out)
    return build_lesson(spec, out) if a.kind == "lesson" else build_session(copy.deepcopy(spec), out, a.dry)


if __name__ == "__main__":
    sys.exit(main())
