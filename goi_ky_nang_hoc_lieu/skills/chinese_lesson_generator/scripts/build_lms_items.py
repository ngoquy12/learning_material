#!/usr/bin/env python3
"""Dựng hai loại mục đi kèm lesson từ spec JSON: câu hỏi bài đọc có đáp án, và câu hỏi popup trong video.

  python .../build_lms_items.py reading-questions rq.json --out "<thư mục bài>/Câu hỏi bài đọc"
  python .../build_lms_items.py popup popup.json --out "<thư mục bài>/Video"

reading-questions: đúng 3 câu (thông hiểu, vận dụng, phân tích), mỗi câu có đáp án 2-4 dòng gạch đầu dòng; ghi
reading_questions.md và reading_questions.json (dạng nhập thủ công vào hộp "Thêm câu hỏi" của LMS: câu hỏi và câu trả lời).
popup: đúng 3 câu trắc nghiệm một đáp án, mốc giây tăng dần và nằm trong video, mốc tua lùi nhỏ hơn mốc hiện; ghi
popup_questions.json đúng lược đồ của công cụ lms_set_lesson_video (content, type, options, points, timeInVideo, rewindToSec).

Lược đồ spec: reference/lesson_spec.md. Mã thoát: 0 ghi được; 1 spec sai.
"""
from __future__ import annotations

import argparse
import html
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = next((p for p in [HERE, *HERE.parents] if (p / "core" / "harness" / "text_rules.py").exists()), None)
if REPO is not None:
    sys.path.insert(0, str(REPO))
try:
    from core.harness import text_rules as TR
except Exception:
    TR = None


def text_errs(label: str, blob: str) -> list[str]:
    out = []
    if TR is not None:
        out += [f"{label}: từ cấm {w!r}." for w in TR.find_banned_words(blob)]
        if TR.find_emoji(blob):
            out.append(f"{label}: có emoji.")
    return out


def reading_questions(spec: dict, out: Path) -> int:
    errs: list[str] = []
    qs = spec.get("questions") or []
    if len(qs) != 3:
        errs.append(f"cần đúng 3 câu (có {len(qs)}).")
    md = [f"# Câu hỏi bài đọc: {spec.get('lesson_name', '')}".rstrip(), ""]
    data = []
    for n, q in enumerate(qs, 1):
        for k in ("question", "answer"):
            if not q.get(k):
                errs.append(f"Câu {n}: thiếu {k!r}.")
        ans = q.get("answer", "")
        lines = [ln for ln in str(ans).splitlines() if ln.strip()]
        if not 2 <= len(lines) <= 4 or any(not ln.lstrip().startswith("- ") or not ln.rstrip().endswith((".", "。", "？", "！", "?", "!")) for ln in lines):
            errs.append(f"Câu {n}: đáp án cần 2 đến 4 dòng, mỗi dòng mở bằng '- ' và kết thúc bằng dấu chấm (câu tiếng Hán kết thúc bằng 。 ？ ！).")
        errs += text_errs(f"Câu {n}", f"{q.get('question', '')} {ans}")
        md += [f"### Câu {n}", q.get("question", ""), "", "**Đáp án:**", *lines, "", "---", ""]
        data.append({"no": n, "question": q.get("question"), "answer": ans})
    if errs:
        print("Spec chưa đạt:", *errs, sep="\n - ")
        return 1
    out.mkdir(parents=True, exist_ok=True)
    (out / "reading_questions.md").write_text("\n".join(md), encoding="utf-8", newline="\n")
    (out / "reading_questions.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Đã ghi {out}")
    return 0


def popup(spec: dict, out: Path) -> int:
    errs: list[str] = []
    dur = spec.get("duration_sec")
    qs = spec.get("questions") or []
    if not isinstance(dur, int) or dur <= 0:
        errs.append("thiếu 'duration_sec' (độ dài video, giây).")
    if len(qs) != 3:
        errs.append(f"cần đúng 3 câu (có {len(qs)}).")
    seed = int(spec.get("seed", 1))
    rng = random.Random(seed)
    last = -1
    result = []
    for n, q in enumerate(qs, 1):
        for k in ("stem", "correct", "wrong", "time", "rewind"):
            if k not in q:
                errs.append(f"Câu {n}: thiếu {k!r}.")
        if errs and any(e.startswith(f"Câu {n}:") for e in errs):
            continue
        wrong = q["wrong"]
        if len(wrong) != 3:
            errs.append(f"Câu {n}: cần đúng 3 phương án nhiễu.")
            continue
        t, rw = int(q["time"]), int(q["rewind"])
        if not (0 < t < dur):
            errs.append(f"Câu {n}: mốc {t}s nằm ngoài video {dur}s.")
        if t <= last:
            errs.append(f"Câu {n}: mốc giây phải tăng dần.")
        if not (0 <= rw < t):
            errs.append(f"Câu {n}: mốc tua lùi {rw}s phải nhỏ hơn mốc hiện {t}s.")
        last = t
        options = [(w, False) for w in wrong]
        options.insert(rng.randrange(4), (q["correct"], True))
        errs += text_errs(f"Câu {n}", " ".join([q["stem"], *[o for o, _ in options]]))
        result.append({"content": f"<p>{html.escape(q['stem'], quote=False)}</p>", "type": "SINGLE_CHOICE", "points": 10,
                       "timeInVideo": t, "rewindToSec": rw,
                       "options": [{"content": html.escape(o, quote=False), "isCorrect": ok} for o, ok in options]})
    if errs:
        print("Spec chưa đạt:", *errs, sep="\n - ")
        return 1
    out.mkdir(parents=True, exist_ok=True)
    (out / "popup_questions.json").write_text(json.dumps({"durationTime": dur, "questions": result}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Đã ghi {out / 'popup_questions.json'}: 3 câu, mốc {[r['timeInVideo'] for r in result]}.")
    return 0


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kind", choices=["reading-questions", "popup"])
    ap.add_argument("spec")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    spec = json.loads(Path(a.spec).read_text(encoding="utf-8"))
    return reading_questions(spec, Path(a.out)) if a.kind == "reading-questions" else popup(spec, Path(a.out))


if __name__ == "__main__":
    sys.exit(main())
