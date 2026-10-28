"""scripts/review_course.py: gom kết quả cổng harness của cả môn thành một báo cáo markdown."""
import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "review_course.py"


def load():
    spec = importlib.util.spec_from_file_location("review_course", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def result(kind, errors=(), skipped=""):
    return {
        "kind": kind,
        "path": "x",
        "skipped_reason": skipped,
        "findings": [{"severity": "error", "message": m} for m in errors],
    }


def test_tong_hop_pass_fail_skip_theo_session_va_loai():
    mod = load()
    per_session = {
        "Session 01": [result("reading"), result("quiz_lesson", ["Câu 1: viện dẫn 'Mục 2'"]), result("exercise", skipped="thiếu pytest")],
        "Session 02": [result("unknown")],
    }
    table = mod.summarize(per_session)
    assert table["Session 01"]["reading"] == "pass"
    assert table["Session 01"]["quiz_lesson"] == "fail"
    assert table["Session 01"]["exercise"] == "skip"
    assert table["Session 02"] == {"unknown": "chưa có cổng"}


def test_nhieu_ket_qua_cung_loai_fail_neu_co_mot_loi():
    mod = load()
    table = mod.summarize({"Session 01": [result("reading"), result("reading", ["lỗi"]), result("reading")]})
    assert table["Session 01"]["reading"] == "fail 1/3"


def test_thong_bao_loi_duoc_gom_theo_tan_suat_sau_khi_bo_phan_thay_doi():
    mod = load()
    per_session = {
        "Session 01": [result("quiz_lesson", ["Câu 1: phản hồi viện dẫn nguồn 'Mục N'", "Câu 2: phản hồi viện dẫn nguồn 'Mục N'"])],
        "Session 03": [result("quiz_lesson", ["Câu 5: phản hồi viện dẫn nguồn 'Mục N'"])],
    }
    top = mod.top_messages(per_session, limit=3)
    assert top[0][0] == "Câu #: phản hồi viện dẫn nguồn 'Mục N'" and top[0][1] == 3


def test_bao_cao_markdown_co_bang_va_muc_loi_pho_bien(tmp_path):
    mod = load()
    per_session = {"Session 01": [result("reading", ["Phát hiện từ cấm 'làm chủ'"]), result("quiz_lesson")]}
    text = mod.render_markdown(per_session, review_files={"Session 01": ["Bài tập/tai_lieu_giang_vien/can_duyet_tay.md"]})
    assert "| Session 01 |" in text and "reading" in text and "quiz_lesson" in text
    assert "Phát hiện từ cấm" in text and "can_duyet_tay.md" in text


def test_thu_muc_mon_rong_khong_loi(tmp_path):
    mod = load()
    assert mod.session_dirs(tmp_path) == []
    out = tmp_path / "review.md"
    assert mod.main([str(tmp_path), "--out", str(out), "--no-run"]) == 0
    assert out.exists()
