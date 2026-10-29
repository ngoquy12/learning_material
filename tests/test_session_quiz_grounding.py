"""Quiz đầu/cuối giờ: nhóm "bài cũ" không dùng nội dung buổi hiện tại; "bài mới" và cuối giờ bám bài đọc của buổi."""
from core import quiz_engine
from core.lesson_summary import session_reading_digest


def capture(monkeypatch):
    calls = []

    def fake_batch(**kwargs):
        calls.append(kwargs)
        return [{"question_content": "x"} for _ in range(kwargs["count"])]

    monkeypatch.setattr(quiz_engine, "generate_quiz_batch_via_llm", fake_batch)
    monkeypatch.setattr(quiz_engine, "balance_session_answers", lambda qs: None)
    return calls


def test_bai_cu_cam_noi_dung_buoi_hien_tai_bai_moi_bam_bai_doc(monkeypatch):
    calls = capture(monkeypatch)
    quiz_engine.generate_entrance_quiz("Session 03", "Đệ quy", "Độ phức tạp không gian", "python/core",
                                       current_session_scope="Tư duy đệ quy; Call stack", reading_digest="TÓM TẮT BÀI ĐỌC")
    old = [c for c in calls if c["category"] == "BÀI CŨ"]
    new = [c for c in calls if c["category"] != "BÀI CŨ"]
    assert old and new
    assert all(c["exclude_scope"] == "Tư duy đệ quy; Call stack" and c["reading_digest"] == "" for c in old)
    assert all(c["exclude_scope"] == "" and c["reading_digest"] == "TÓM TẮT BÀI ĐỌC" for c in new)


def test_cuoi_gio_bam_bai_doc(monkeypatch):
    calls = capture(monkeypatch)
    quiz_engine.generate_exit_quiz("Session 03", "Đệ quy", "python/core", reading_digest="TÓM TẮT")
    assert calls and all(c["reading_digest"] == "TÓM TẮT" for c in calls)


def test_prompt_chua_lenh_cam_va_noi_dung_bai_doc(monkeypatch):
    seen = []
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    monkeypatch.setattr("core.llm.call_llm", lambda **kw: seen.append(kw["system_prompt"]) or "[]")
    quiz_engine.generate_quiz_batch_via_llm("Độ phức tạp", "python/core", 1, 4, "BÀI CŨ", 1,
                                            exclude_scope="Tư duy đệ quy", reading_digest="Mục 2: cắt lát tạo bản sao")
    assert seen and "KHÔNG dùng khái niệm" in seen[0] and "Tư duy đệ quy" in seen[0]
    assert "cắt lát tạo bản sao" in seen[0]


def test_tom_tat_bai_doc_cua_buoi_tu_dia(tmp_path):
    for n, title in ((1, "Tư duy đệ quy"), (2, "Call stack")):
        d = tmp_path / f"Lesson 0{n} - {title}" / "Bài đọc"
        d.mkdir(parents=True)
        (d / "reading.html").write_text(f"<h2>{title} mục chính</h2><p>Đoạn mở đầu về {title}.</p>", encoding="utf-8")
    digest = session_reading_digest(tmp_path)
    assert "Lesson 01 - Tư duy đệ quy" in digest and "Call stack mục chính" in digest
    assert session_reading_digest(tmp_path / "khong_co") == ""


def test_muc_cam_co_gach_noi_khong_bi_cat_thanh_tu_le():
    q = {"question_content": "Độ phức tạp Big-O của vòng lặp đơn là gì?", "answer_1": "O(n)", "answer_2": "O(1)",
         "answer_3": "O(n^2)", "answer_4": "O(log n)"}
    errors = quiz_engine._batch_errors([q], "big-ω, big-θ, định nghĩa hình thức big-o, tracemalloc")
    assert not any("vi phạm khái niệm cấm" in e for e in errors), errors
    q2 = dict(q, question_content="Dùng tracemalloc để đo bộ nhớ")
    assert any("tracemalloc" in e for e in quiz_engine._batch_errors([q2], "big-ω, tracemalloc"))
