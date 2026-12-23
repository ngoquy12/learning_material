"""Quiz session: tệp md đúng chuẩn Claude cạnh tệp xlsx; buổi đầu của môn không có bộ đầu giờ."""
from pathlib import Path

from core.harness.gates.quiz import check_quiz_session
from core.harness.options import VerifyOptions
from core.harness.quiz_rules import EXIT_PLAN, plan_sequence
from core.quiz_excel import export_quiz_to_excel, write_session_quiz_markdown

EXIT_DIFFICULTY = [d for d, _ in plan_sequence(EXIT_PLAN)]


SCENES = [
    "Lan cộng điểm các bài kiểm tra", "Minh đếm số bước đi bộ mỗi ngày", "Câu lạc bộ cờ tổng hợp số ván thắng",
    "Một nhóm bạn chia tiền ăn sáng", "Thư viện lớp thống kê sách mượn", "Đội bóng tính tổng bàn thắng mùa giải",
    "Bạn Hà ghi lại số trang sách đọc", "Lớp học tính tổng số buổi vắng", "Gia đình cộng tiền điện các tháng",
    "Nhóm học tập tổng hợp thời gian ôn bài", "Một vườn rau đếm số cây đã trồng", "Bạn Nam cộng quãng đường đạp xe",
    "Câu lạc bộ nhảy tính số buổi tập", "Ban văn nghệ cộng số tiết mục", "Bạn Mai tổng hợp số bức ảnh đã chụp",
]


WORDS = ("sách", "vở", "bút", "điểm", "lớp", "bạn", "nhóm", "giờ", "ngày", "tuần", "bước", "trang", "cây", "hoa", "quả",
         "bóng", "cờ", "đàn", "ảnh", "vé", "xe", "đường", "phòng", "bàn", "ghế", "tủ", "áo", "giày", "mũ", "nước")


def _distinct_question(i: int) -> str:
    import random

    rnd = random.Random(i)
    words = " ".join(rnd.sample(WORDS, 20))
    return f"{rnd.choice(SCENES)} với {words}?"


def make_questions(n: int = 45):
    qs = []
    for i in range(1, n + 1):
        qs.append({
            # Mỗi câu một tình huống và một đoạn mã khác hẳn (cổng quiz_session bắt câu gần trùng).
            "question_content": _distinct_question(i),
            "answer_1": "Tổng các phần tử", "explanation_answer_1": "Đúng vì sum cộng mọi phần tử.",
            "answer_2": "Số phần tử", "explanation_answer_2": "Sai vì len mới đếm phần tử.",
            "answer_3": "Phần tử lớn nhất", "explanation_answer_3": "Sai vì max mới lấy lớn nhất.",
            "answer_4": "Danh sách rỗng", "explanation_answer_4": "Sai vì hàm trả về một số.",
            "isCorrect": (i % 4) + 1, "difficulty": EXIT_DIFFICULTY[i - 1], "category": "BAI_MOI",
        })
    return qs


def test_md_session_co_dung_cau_truc_va_qua_cong_quiz_session(tmp_path):
    qs = make_questions()
    xlsx = tmp_path / "exit_quiz.xlsx"
    md = tmp_path / "exit_quiz.md"
    export_quiz_to_excel(qs, str(xlsx))
    write_session_quiz_markdown(qs, str(md), "Quiz cuối giờ: Session 01 - Tổng quan")

    text = md.read_text(encoding="utf-8")
    assert text.startswith("# Quiz cuối giờ: Session 01 - Tổng quan")
    assert text.count("### Câu ") == 45
    assert "**Đáp án đúng:** B" in text  # câu 1: isCorrect = 2
    assert "- A: Đúng vì sum cộng mọi phần tử." in text  # lời giải từng phương án theo đúng thứ tự xlsx

    result = check_quiz_session(tmp_path, VerifyOptions())
    assert [f.message for f in result.findings if f.severity == "error"] == []


def test_md_khop_dap_an_voi_xlsx_sau_khi_xuat(tmp_path):
    """export_quiz_to_excel có thể xáo trộn câu hỏi tại chỗ; md phải được ghi từ cùng danh sách sau khi xuất."""
    qs = make_questions()
    xlsx = tmp_path / "exit_quiz.xlsx"
    export_quiz_to_excel(qs, str(xlsx))
    write_session_quiz_markdown(qs, str(tmp_path / "exit_quiz.md"), "Quiz cuối giờ: X")
    messages = [f.message for f in check_quiz_session(tmp_path, VerifyOptions()).findings]
    assert not any("khác đáp án md" in m for m in messages)


def test_nhom_theo_category(tmp_path):
    qs = make_questions(45)
    for q in qs[30:]:
        q["category"] = "BAI_CU"
    md = tmp_path / "q.md"
    write_session_quiz_markdown(qs, str(md), "T")
    text = md.read_text(encoding="utf-8")
    assert text.index("## Nhóm: Bài mới") < text.index("## Nhóm: Bài cũ")


def test_buoi_dau_khong_sinh_bo_dau_gio():
    from core.session_types import session_quiz_sets

    sessions = [{"session_id": f"Session {n:02d}", "title": t, "lessons": []} for n, t in ((1, "Biến"), (2, "Vòng lặp"))]
    assert session_quiz_sets(sessions, "Session 01") == ("exit_quiz",)
    assert session_quiz_sets(sessions, "Session 02") == ("entrance_quiz", "exit_quiz")
