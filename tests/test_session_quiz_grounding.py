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
    old = [c for c in calls if c["category"] == "BAI_CU"]
    new = [c for c in calls if c["category"] != "BAI_CU"]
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
    quiz_engine.generate_quiz_batch_via_llm("Độ phức tạp", "python/core", 1, "ADVANCED_APPLICATION", "BAI_CU", 1,
                                            exclude_scope="Tư duy đệ quy", reading_digest="Mục 2: cắt lát tạo bản sao")
    assert seen and "KHÔNG dùng khái niệm" in seen[0] and "Tư duy đệ quy" in seen[0]
    assert "cắt lát tạo bản sao" in seen[0]


def test_tom_tat_bai_doc_cua_buoi_tu_dia(tmp_path):
    for n, title in ((1, "Tư duy đệ quy"), (2, "Call stack")):
        d = tmp_path / f"Lesson 0{n} - {title}" / "reading"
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


def test_cac_lo_xoay_vong_qua_lesson_va_nho_cau_da_co(monkeypatch):
    calls = []

    def fake_batch(**kwargs):
        calls.append(kwargs)
        return [{"question_content": f"Câu về {kwargs['topic_name']} số {len(calls)}-{i}"} for i in range(kwargs["count"])]

    monkeypatch.setattr(quiz_engine, "generate_quiz_batch_via_llm", fake_batch)
    monkeypatch.setattr(quiz_engine, "balance_session_answers", lambda qs: None)
    qs = quiz_engine.generate_exit_quiz("Session 03", "Đệ quy", "python/core", current_lessons=["L1", "L2", "L3", "L4"])
    assert len(qs) == 45 and all(c["count"] <= 3 for c in calls)
    topics = [c["topic_name"] for c in calls]
    assert {"L1", "L2", "L3", "L4"} <= set(topics) and max(topics.count(t) for t in set(topics)) - min(topics.count(t) for t in set(topics)) <= 1
    assert calls[0]["avoid_questions"] == [] and len(calls[-1]["avoid_questions"]) == 42


def test_bai_cu_xoay_qua_lesson_cua_buoi_truoc(monkeypatch):
    calls = capture(monkeypatch)
    quiz_engine.generate_entrance_quiz("Session 03", "Đệ quy", "Độ phức tạp không gian", "python/core",
                                       previous_lessons=["A", "B", "C", "D"], current_lessons=["X", "Y"])
    old = {c["topic_name"] for c in calls if c["category"] == "BAI_CU"}
    new = {c["topic_name"] for c in calls if c["category"] != "BAI_CU"}
    assert old == {"A", "B", "C", "D"} and new == {"X", "Y"}


def test_cong_bat_cau_gan_trung():
    from core.harness.quiz_rules import near_duplicate_pairs

    base = "Một lập trình viên cài đặt phương thức chèn phần tử insert_at cho lớp mảng động như sau, kết quả in ra là gì?"
    stems = [base, base.replace("insert_at", "insert"), "Độ phức tạp thời gian của việc truy cập phần tử theo chỉ số trong list là bao nhiêu?"]
    pairs = near_duplicate_pairs(stems, threshold=0.6)
    assert [(i, j) for i, j, _ in pairs] == [(0, 1)]
