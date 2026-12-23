"""CÔNG CỤ PHỤ: xuất quiz lesson (quiz.md) sang tệp Excel 4 cột kiểu QLDT.

LƯU Ý ĐỊNH DẠNG: tệp này KHÔNG phải tệp nhập LMS mà pipeline đang dùng. Pipeline
(`core/quiz_excel.py`, `core/artifact_writer.py`) ghi `Quizz_SessionXX_LessonYY.xlsx` với sheet
`Template Import Quiz` 16 cột. Công cụ này ghi định dạng 4 cột (questionName | point | answerName |
isCorrect) vào tệp có hậu tố `_QLDT4col`, để không đè tệp của pipeline. Chỉ dùng khi hệ thống nhận
đúng định dạng 4 cột.

Định dạng nhập lấy từ tệp mẫu thật của hệ thống QLDT (Rikkei):
    Sheet tên SSxx_Lyy, 4 cột: questionName | point | answerName | isCorrect
    Mỗi câu chiếm 4 dòng (A, B, C, D). Dòng đầu của câu ghi "Câu N: <đề>" và điểm;
    cột isCorrect là TRUE ở đúng một phương án, để trống ở các phương án còn lại.
    Tổng điểm 100, chia đều cho số câu (5 câu: mỗi câu 20 điểm).

Tệp còn có sheet thứ hai "Chi tiết" (không dùng để nhập) chứa dạng câu, đáp án,
giải thích, phản hồi khi chọn sai và thời gian, để người duyệt đối chiếu.

Đầu vào quiz.md chấp nhận cả hai khuôn:
    Khuôn của pipeline:  ### Câu N (QUESTION_TYPE) / A. ... D. ... / **Đáp án đúng:** X
    Khuôn cũ của gói:    ## Câu N (<nhãn tiếng Việt> – <QUESTION_TYPE>) / - A. ... / **Đáp án: X**
    Sau mỗi câu: **Giải thích:** ... và **Phản hồi khi chọn sai:** ...
    (đề có thể có khối mã ```python ... ```)

Cách dùng:
    python export_quiz_xlsx.py "<.../Quizz lesson/quiz.md>" --session 1 --lesson 1
    -> ghi "<.../Quizz lesson/Quizz_Session01_Lesson01_QLDT4col.xlsx>"
Tùy chọn: --out <tệp xlsx>, --keep-fences (giữ ``` trong đề), --keep-backticks (giữ dấu ` quanh mã trong sheet nhập).
Mặc định sheet nhập là văn bản thuần: bỏ dấu ``` và dấu `, giữ nguyên các dòng mã; sheet "Chi tiết" giữ nguyên Markdown.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

try:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font
except ImportError:  # pragma: no cover
    sys.exit("Thiếu thư viện openpyxl: pip install openpyxl")

TYPES = ("SYNTAX", "EXECUTION_FLOW", "CODE_TRACE", "COMPARISON", "TRAP_PREDICTION")
HEAD = re.compile(r"^#{2,3}\s+Câu\s+(\d+)\s*\((.*?)\)\s*$", re.M)


def parse_quiz(md: str, keep_fences: bool) -> list[dict]:
    heads = list(HEAD.finditer(md))
    if not heads:
        raise ValueError("Không tìm thấy tiêu đề dạng '### Câu N (...)' trong quiz.md")
    questions = []
    for i, h in enumerate(heads):
        block = md[h.end(): heads[i + 1].start() if i + 1 < len(heads) else len(md)]
        label = h.group(2)
        qtype = next((t for t in TYPES if t in label), "")
        opts = re.findall(r"^(?:- )?([ABCD])\. (.+)$", block, re.M)
        if [o[0] for o in opts] != list("ABCD"):
            raise ValueError(f"Câu {h.group(1)}: cần đúng 4 phương án A-D, đang có {[o[0] for o in opts]}")
        ans = re.search(r"\*\*Đáp án(?: đúng)?:(?:\*\*)?\s*([ABCD])", block)
        if not ans:
            raise ValueError(f"Câu {h.group(1)}: thiếu dòng Đáp án (**Đáp án đúng:** X)")
        expl = re.search(r"\*\*Giải thích:\*\*\s*(.+)", block)
        fb = re.search(r"\*\*Phản hồi khi chọn sai:\*\*\s*(.+)", block)
        stem = re.split(r"\n(?:- )?A\. ", block, maxsplit=1)[0].strip()
        if not keep_fences:
            stem = re.sub(r"```[a-zA-Z]*\n", "", stem).replace("```", "").strip()
        stem = re.sub(r"\n{3,}", "\n\n", stem)
        questions.append({
            "stt": int(h.group(1)), "type": qtype, "label": label, "stem": stem,
            "options": [o[1].strip() for o in opts], "answer": ans.group(1),
            "explanation": expl.group(1).strip() if expl else "",
            "feedback": fb.group(1).strip() if fb else "",
        })
    return questions


def check(questions: list[dict]) -> list[str]:
    problems = []
    if len(questions) != 5:
        problems.append(f"Quiz lesson cần đúng 5 câu, đang có {len(questions)}")
    types = [q["type"] for q in questions]
    if types != list(TYPES)[: len(types)]:
        problems.append(f"Thứ tự dạng câu cần là {TYPES}, đang là {types}")
    answers = [q["answer"] for q in questions]
    if len(set(answers)) == 1:
        problems.append("Mọi câu có cùng vị trí đáp án đúng")
    return problems


sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from core.lms_html import to_lms_html  # noqa: E402


def write_xlsx(questions: list[dict], out: Path, session: int, lesson: int, time_sec: int) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = f"SS{session:02d}_L{lesson:02d}"
    ws.append(["questionName", "point", "answerName", "isCorrect"])
    point = 100 // len(questions)
    for q in questions:
        for k, (letter, text) in enumerate(zip("ABCD", q["options"])):
            ws.append([
                to_lms_html(q["stem"]) if k == 0 else None,
                point if k == 0 else None,
                to_lms_html(text),
                True if letter == q["answer"] else None,
            ])
    for col, width in zip("ABCD", (60, 10, 77, 10)):
        ws.column_dimensions[col].width = width
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")

    detail = wb.create_sheet("Chi tiết")
    detail.append(["STT", "Dạng câu", "Câu hỏi", "A", "B", "C", "D", "Đáp án", "Giải thích", "Phản hồi khi chọn sai", "Thời gian (giây)"])
    for q in questions:
        detail.append([q["stt"], q["label"], q["stem"], *q["options"], q["answer"], q["explanation"], q["feedback"], time_sec])
    for cell in detail[1]:
        cell.font = Font(bold=True)
    for col, width in zip("ABCDEFGHIJK", (6, 26, 60, 30, 30, 30, 30, 8, 50, 50, 10)):
        detail.column_dimensions[col].width = width
    for row in detail.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    out.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out)


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("quiz_md", type=Path)
    ap.add_argument("--session", type=int, required=True)
    ap.add_argument("--lesson", type=int, required=True)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--time", type=int, default=30, help="Thời gian mỗi câu, mặc định 30 giây")
    a = ap.parse_args()
    questions = parse_quiz(a.quiz_md.read_text(encoding="utf-8"), keep_fences=True)
    problems = check(questions)
    out = a.out or a.quiz_md.with_name(f"Quizz_Session{a.session:02d}_Lesson{a.lesson:02d}_QLDT4col.xlsx")
    write_xlsx(questions, out, a.session, a.lesson, a.time)
    print(f"Đã ghi {out} ({len(questions)} câu, đáp án: {''.join(q['answer'] for q in questions)})")
    for p in problems:
        print(f"Cảnh báo: {p}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
