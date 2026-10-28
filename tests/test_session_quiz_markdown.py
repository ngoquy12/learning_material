"""Quiz session: tệp md đúng chuẩn Claude cạnh tệp xlsx; buổi đầu của môn không có bộ đầu giờ."""
from pathlib import Path

from core.harness.gates.quiz import check_quiz_session
from core.harness.options import VerifyOptions
from core.harness.quiz_rules import EXIT_PLAN, plan_sequence
from core.quiz_excel import export_quiz_to_excel, write_session_quiz_markdown

EXIT_DIFFICULTY = [d for d, _ in plan_sequence(EXIT_PLAN)]


def make_questions(n: int = 45):
    qs = []
    for i in range(1, n + 1):
        qs.append({
            "question_content": f"Câu hỏi số {i}:\n\n```python\ndef total(items):\n    return sum(items)\n```\n\nKết quả là gì?",
            "answer_1": "Tổng các phần tử", "explanation_answer_1": "Đúng vì sum cộng mọi phần tử.",
            "answer_2": "Số phần tử", "explanation_answer_2": "Sai vì len mới đếm phần tử.",
            "answer_3": "Phần tử lớn nhất", "explanation_answer_3": "Sai vì max mới lấy lớn nhất.",
            "answer_4": "Danh sách rỗng", "explanation_answer_4": "Sai vì hàm trả về một số.",
            "isCorrect": (i % 4) + 1, "difficulty": EXIT_DIFFICULTY[i - 1], "category": "BÀI MỚI",
        })
    return qs


def test_md_session_co_dung_cau_truc_va_qua_cong_quiz_session(tmp_path):
    qs = make_questions()
    xlsx = tmp_path / "Session01._Quizz_Cuoi_Gio_Tong_quan.xlsx"
    md = tmp_path / "quizz_cuoi_gio.md"
    export_quiz_to_excel(qs, str(xlsx))
    write_session_quiz_markdown(qs, str(md), "Quizz cuối giờ: Session 01 - Tổng quan")

    text = md.read_text(encoding="utf-8")
    assert text.startswith("# Quizz cuối giờ: Session 01 - Tổng quan")
    assert text.count("### Câu ") == 45
    assert "**Đáp án đúng:** B" in text  # câu 1: isCorrect = 2
    assert "- A: Đúng vì sum cộng mọi phần tử." in text  # lời giải từng phương án theo đúng thứ tự xlsx

    result = check_quiz_session(tmp_path, VerifyOptions())
    assert [f.message for f in result.findings if f.severity == "error"] == []


def test_md_khop_dap_an_voi_xlsx_sau_khi_xuat(tmp_path):
    """export_quiz_to_excel có thể xáo trộn câu hỏi tại chỗ; md phải được ghi từ cùng danh sách sau khi xuất."""
    qs = make_questions()
    xlsx = tmp_path / "Session01._Quizz_Cuoi_Gio_X.xlsx"
    export_quiz_to_excel(qs, str(xlsx))
    write_session_quiz_markdown(qs, str(tmp_path / "quizz_cuoi_gio.md"), "Quizz cuối giờ: X")
    messages = [f.message for f in check_quiz_session(tmp_path, VerifyOptions()).findings]
    assert not any("khác đáp án md" in m for m in messages)


def test_nhom_theo_category(tmp_path):
    qs = make_questions(45)
    for q in qs[30:]:
        q["category"] = "BÀI CŨ"
    md = tmp_path / "q.md"
    write_session_quiz_markdown(qs, str(md), "T")
    text = md.read_text(encoding="utf-8")
    assert text.index("## Nhóm: BÀI MỚI") < text.index("## Nhóm: BÀI CŨ")


def test_buoi_dau_khong_sinh_bo_dau_gio():
    from cli.commands.workflow_cmd import needs_entrance_quiz

    assert needs_entrance_quiz([]) is False
    assert needs_entrance_quiz(["Bài trước"]) is True
