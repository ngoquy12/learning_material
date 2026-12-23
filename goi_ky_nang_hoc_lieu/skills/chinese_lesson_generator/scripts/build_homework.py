#!/usr/bin/env python3
"""Dựng bài tập về nhà của một buổi (homework.md và homework.json) từ spec JSON.

  python .../build_homework.py homework_spec.json --out "<thư mục buổi>/Bài tập về nhà"

Script đánh số phần theo vị trí, đánh số câu P.i, kiểm điểm (tiêu chí của mỗi câu cộng đúng bằng điểm câu), bắt buộc mọi câu có
đáp án mẫu và tiêu chí chấm (trường tiêu chí của LMS để trống thì AI chấm không có căn cứ), kiểm từ cấm và emoji.
Câu trắc nghiệm được xáo vị trí phương án (cố định theo 'seed' hoặc tiêu đề); đặt "keep_option_order": true để giữ nguyên.
Lược đồ spec: reference/lesson_spec.md (mục "homework.json"). Mã thoát: 0 ghi được; 1 spec sai.
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = next((p for p in [HERE, *HERE.parents] if (p / "core" / "harness" / "text_rules.py").exists()), None)
if REPO is not None:
    sys.path.insert(0, str(REPO))
try:
    from core.harness import text_rules as TR
except Exception:  # ngoài repo: bỏ qua kiểm từ cấm, vẫn dựng được
    TR = None

LMS_TYPES = ("Ghi âm", "Trắc nghiệm", "Tự luận", "Nộp bài viết tay")
LEVELS = ("Dễ", "Trung bình", "Khá", "Giỏi")
LETTERS = "ABCD"


def crit_text(c, pts: int) -> tuple[str, list[str]]:
    """Trả (dòng inline, các gạch đầu dòng) và ném lỗi nếu điểm không khớp."""
    if isinstance(c, str):
        return c, []
    total = sum(int(p) for _, p in c)
    if total != pts:
        raise ValueError(f"tiêu chí cộng {total} điểm, câu có {pts} điểm")
    return "", [f"- {t} ({int(p)} điểm)." for t, p in c]


def move_correct(item: dict, target: int) -> dict:
    """Bản sao của câu trắc nghiệm, đáp án đúng nằm ở vị trí target (0..3), ba phương án còn lại giữ thứ tự.

    Chữ A đến D đứng riêng trong đáp án và tiêu chí chấm là tên phương án theo thứ tự trong spec, nên được đổi theo.
    """
    old = list(range(4))
    correct = old.pop(LETTERS.index(item["answer"][0]))
    old.insert(target, correct)
    new_letter = {LETTERS[was]: LETTERS[now] for now, was in enumerate(old)}

    def rename(text: str) -> str:
        return re.sub(r"(?<!\w)[A-D](?!\w)", lambda m: new_letter[m.group()], text)

    crit = item.get("criteria")
    if isinstance(crit, str):
        crit = rename(crit)
    elif crit:
        crit = [[rename(text), points] for text, points in crit]
    return {**item, "options": [item["options"][was] for was in old], "answer": rename(item["answer"]), "criteria": crit}


def build(spec: dict) -> tuple[str, dict, list[str]]:
    errs: list[str] = []
    pts = int(spec.get("points_per_question", 10))
    parts = spec.get("parts") or []
    if not spec.get("title"):
        errs.append("spec thiếu 'title'.")
    if len(parts) < 4:
        errs.append(f"cần ít nhất 4 phần (có {len(parts)}); khóa mẫu có 5 phần và vở viết.")
    summary, body, flat = [], [], []
    total = 0
    # Mỗi câu trắc nghiệm nhận một vị trí đáp án khác nhau (hết 4 vị trí mới lặp), cố định theo seed để dựng lại không đổi.
    positions = random.Random(str(spec.get("seed", spec.get("title", "")))).sample(range(4), 4)
    mc_seen = 0
    for pi, part in enumerate(parts, 1):
        for k in ("name", "lms_type", "level", "instruction", "items"):
            if not part.get(k):
                errs.append(f"Phần {pi}: thiếu {k!r}.")
        if part.get("lms_type") not in LMS_TYPES:
            errs.append(f"Phần {pi}: lms_type phải là một trong {LMS_TYPES}.")
        if part.get("level") not in LEVELS:
            errs.append(f"Phần {pi}: level phải là một trong {LEVELS}.")
        items = part.get("items") or []
        summary.append(f"| {pi} | {part.get('name')} | {part.get('lms_type')} | {part.get('level')} | {len(items)} | {len(items) * pts} |")
        body.append(f"## Phần {pi}. {part.get('name')}\n\n**Đề bài:** {part.get('instruction')}\n")
        for ii, it in enumerate(items, 1):
            label = f"{pi}.{ii}"
            if it.get("advanced"):
                label_h = f"{label} (nâng cao)"
            else:
                label_h = label
            for k in ("prompt", "answer", "criteria"):
                if not it.get(k):
                    errs.append(f"Câu {label}: thiếu {k!r} (đáp án mẫu và tiêu chí chấm là bắt buộc).")
            lines = [f"### Câu {label_h}", it.get("prompt", ""), ""]
            opts = it.get("options")
            if part.get("lms_type") == "Trắc nghiệm":
                if not opts or len(opts) != 4:
                    errs.append(f"Câu {label}: trắc nghiệm cần đúng 4 phương án.")
                else:
                    if str(it.get("answer", ""))[:1] not in tuple(LETTERS):
                        errs.append(f"Câu {label}: đáp án trắc nghiệm phải mở bằng chữ A đến D.")
                    elif not spec.get("keep_option_order"):
                        it = move_correct(it, positions[mc_seen % 4])
                        opts = it["options"]
                        mc_seen += 1
                    lines += [f"- {LETTERS[i]}. {o}" for i, o in enumerate(opts)] + [""]
                lines.append(f"**Đáp án đúng:** {it.get('answer', '')}")
            else:
                lines.append(f"**Đáp án mẫu:** {it.get('answer', '')}")
            try:
                inline, bullets = crit_text(it.get("criteria", ""), pts)
            except ValueError as e:
                errs.append(f"Câu {label}: {e}.")
                inline, bullets = "", []
            if bullets:
                lines += ["", f"**Tiêu chí chấm ({pts} điểm):**", *bullets]
            else:
                lines += ["", f"**Tiêu chí chấm ({pts} điểm):** {inline}"]
            body.append("\n".join(lines) + "\n")
            flat.append({"part": pi, "no": label, "type": part.get("lms_type"), "level": part.get("level"),
                         "prompt": it.get("prompt"), "options": opts, "answer": it.get("answer"), "criteria": it.get("criteria"), "points": pts})
            total += pts
        body.append("---\n")
    nb = spec.get("notebook")
    if nb:
        for k in ("instruction", "criteria"):
            if not nb.get(k):
                errs.append(f"Vở viết: thiếu {k!r}.")
        summary.append(f"| Vở viết | Vở viết bài tập | Nộp bài viết tay | Dễ | 1 | {pts} |")
        try:
            inline, bullets = crit_text(nb.get("criteria", ""), pts)
        except ValueError as e:
            errs.append(f"Vở viết: {e}.")
            inline, bullets = "", []
        extra = f"\n{nb['extra']}\n" if nb.get("extra") else ""
        crit = "\n".join(bullets) if bullets else inline
        body.append(f"## Vở viết bài tập\n\n**Đề bài:** {nb.get('instruction')}\n{extra}\n**Tiêu chí chấm ({pts} điểm):**\n{crit}\n\n---\n")
        flat.append({"part": "Vở viết", "type": "Nộp bài viết tay", "prompt": nb.get("instruction"), "criteria": nb.get("criteria"), "points": pts})
        total += pts
    else:
        errs.append("thiếu 'notebook' (vở viết bài tập).")
    head = (f"# Bài tập về nhà: {spec.get('title')}\n\nHình thức nộp: làm trên LMS. Mỗi câu {pts} điểm. "
            "Từ vựng và cấu trúc chỉ lấy trong các lesson của buổi này và các buổi trước.\n\n"
            "| Phần | Tên phần | Loại câu hỏi trong LMS | Mức | Số câu | Điểm |\n|---|---|---|---|---|---|\n" + "\n".join(summary) + "\n\n---\n\n")
    tail = ("Ghi chú vận hành: tiêu chí chấm ở trên cần được nhập vào trường tiêu chí chấm của từng câu trên LMS; "
            "trường trống thì AI chấm không có căn cứ.\n")
    md = head + "\n".join(body) + "\n" + tail
    if TR is not None:
        for w in TR.find_banned_words(md):
            errs.append(f"từ cấm: {w!r}.")
        if TR.find_emoji(md):
            errs.append("có emoji.")
    if re.search(r"\b[a-zü]{2,6}[1-5]\b", md):
        errs.append("có pinyin ghi số thanh; dùng dấu thanh.")
    return md, {"title": spec.get("title"), "points_per_question": pts, "total_points": total, "items": flat}, errs


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec")
    ap.add_argument("--out", required=True, help="thư mục 'Bài tập về nhà'")
    a = ap.parse_args()
    md, data, errs = build(json.loads(Path(a.spec).read_text(encoding="utf-8")))
    if errs:
        print("Spec chưa đạt:", *errs, sep="\n - ")
        return 1
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "homework.md").write_text(md, encoding="utf-8", newline="\n")
    (out / "homework.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Đã ghi {out}: {len(data['items'])} mục, {data['total_points']} điểm.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
