#!/usr/bin/env python3
"""Kiểm cả gói học liệu tiếng Trung của một buổi: có đủ tệp không, từng tệp có qua cổng của nó không.

  python goi_ky_nang_hoc_lieu/skills/chinese_lesson_generator/scripts/check_pack.py "output/HSK_0_3/Session 07 - ..." [--harness] [--pinyin] [--strict]

Với mỗi thư mục `Lesson NN - ...`: Bài đọc/reading.html (chạy check_chinese_reading.py), Quizz lesson (quiz.json 5 câu, quiz.md, xlsx),
Câu hỏi bài đọc/reading_questions.md (3 câu), Video/popup_questions.json (3 câu). Cấp buổi: Bài tập về nhà/homework.md,
Quizz session (2 xlsx, 2 md). Thiếu mục tùy chọn là CẢNH BÁO; --strict đổi mọi thiếu thành LỖI.
--harness chạy thêm `python -m core.harness verify` cho quiz lesson và quiz session; --pinyin chạy check_pinyin.py (cần pypinyin).
Kết quả soát pinyin là phỏng đoán nên in thành CẢNH BÁO phải đọc tay (--strict mới tính là lỗi, mã thoát 1).
Mã thoát: 0 không có lỗi; 1 có lỗi. Chưa chạy công cụ nào thì in rõ "BỎ QUA", không tính là đạt.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = next((p for p in [HERE, *HERE.parents] if (p / "core" / "harness").exists()), None)


def run(cmd: list[str]) -> tuple[int, str]:
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=REPO)
    return r.returncode, (r.stdout + r.stderr).strip()


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("session_dir")
    ap.add_argument("--harness", action="store_true")
    ap.add_argument("--pinyin", action="store_true")
    ap.add_argument("--strict", action="store_true")
    a = ap.parse_args()
    root = Path(a.session_dir)
    if not root.is_dir():
        print("Không thấy thư mục", root)
        return 1
    errors: list[str] = []
    warns: list[str] = []
    skipped: list[str] = []

    def need(path: Path, label: str, optional: bool = False) -> bool:
        if path.exists():
            return True
        (warns if optional and not a.strict else errors).append(f"thiếu {label}: {path.relative_to(root)}")
        return False

    lessons = sorted(d for d in root.iterdir() if d.is_dir() and re.match(r"Lesson \d+", d.name))
    if not lessons:
        errors.append("không có thư mục 'Lesson NN - ...'.")
    for ld in lessons:
        tag = ld.name.split(" - ")[0]
        kind = "ngu_am" if re.search(r"ngữ âm|vận mẫu|thanh điệu|thanh mẫu", ld.name, re.I) else "bai_khoa"
        rd = ld / "Bài đọc" / "reading.html"
        if need(rd, f"{tag} bài đọc"):
            code, out = run([sys.executable, str(HERE / "check_chinese_reading.py"), str(rd), "--type", kind])
            if code != 0:
                errors.append(f"{tag} bài đọc không qua check_chinese_reading.py:\n    " + out.replace("\n", "\n    "))
            elif "CẢNH BÁO" in out:
                warns.append(f"{tag} bài đọc: " + "; ".join(ln for ln in out.splitlines() if ln.startswith("CẢNH BÁO")))
        qd = ld / "Quizz lesson"
        if need(qd / "quiz.json", f"{tag} quiz.json") and need(qd / "quiz.md", f"{tag} quiz.md"):
            items = json.loads((qd / "quiz.json").read_text(encoding="utf-8"))
            if len(items) != 5:
                errors.append(f"{tag} quiz.json có {len(items)} câu, cần 5.")
            if not list(qd.glob("*.xlsx")):
                errors.append(f"{tag} quiz lesson thiếu tệp xlsx.")
            if a.harness:
                code, out = run([sys.executable, "-m", "core.harness", "verify", str(qd), "--kind", "quiz_lesson"])
                if code != 0:
                    (skipped if code == 2 else errors).append(f"{tag} cổng quiz_lesson mã {code}:\n    " + out[-600:].replace("\n", "\n    "))
        rq = ld / "Câu hỏi bài đọc" / "reading_questions.md"
        if need(rq, f"{tag} câu hỏi bài đọc", optional=True):
            n = len(re.findall(r"^### Câu \d", rq.read_text(encoding="utf-8"), re.M))
            if n != 3:
                errors.append(f"{tag} reading_questions.md có {n} câu, cần 3.")
        pp = ld / "Video" / "popup_questions.json"
        if need(pp, f"{tag} câu hỏi popup video", optional=True):
            d = json.loads(pp.read_text(encoding="utf-8"))
            if len(d.get("questions", [])) != 3:
                errors.append(f"{tag} popup_questions.json không có đúng 3 câu.")
    need(root / "Bài tập về nhà" / "homework.md", "bài tập về nhà", optional=True)
    qs = root / "Quizz session"
    if need(qs, "Quizz session", optional=True):
        for pat in ("*Dau_Gio*.xlsx", "*Cuoi_Gio*.xlsx", "quizz_dau_gio.md", "quizz_cuoi_gio.md"):
            if not list(qs.glob(pat)):
                errors.append(f"Quizz session thiếu {pat}.")
        if a.harness:
            code, out = run([sys.executable, "-m", "core.harness", "verify", str(qs), "--kind", "quiz_session"])
            if code != 0:
                (skipped if code == 2 else errors).append(f"cổng quiz_session mã {code}:\n    " + out[-600:].replace("\n", "\n    "))
    if a.pinyin:
        code, out = run([sys.executable, str(HERE / "check_pinyin.py"), str(root)])
        if code == 2:
            skipped.append("check_pinyin.py: thiếu pypinyin")
        elif code != 0:
            # Soát pinyin là phỏng đoán: báo nhầm với chữ Hán đứng cạnh từ tiếng Việt, số điện thoại đọc yāo, biến điệu thanh có chủ ý.
            # Nên mặc định là cảnh báo PHẢI ĐỌC TAY; --strict mới tính là lỗi.
            msg = ("soát pinyin nêu các dòng sau, phải đọc từng dòng (có thể là báo nhầm, không được bỏ qua):\n    "
                   + "\n    ".join(ln for ln in out.splitlines() if "LỖI" in ln)[:1500])
            (errors if a.strict else warns).append(msg)
    else:
        skipped.append("check_pinyin.py (thêm --pinyin)")
    if not a.harness:
        skipped.append("cổng harness của quiz (thêm --harness)")

    for w in warns:
        print("CẢNH BÁO:", w)
    for s in skipped:
        print("BỎ QUA:", s)
    for e in errors:
        print("LỖI:", e)
    print(f"Gói {root.name}: {len(lessons)} lesson, {len(errors)} lỗi, {len(warns)} cảnh báo, {len(skipped)} mục bỏ qua.")
    print("Số nét và nghĩa vẫn phải đối chiếu tay (check_strokes.py cần mạng).")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
