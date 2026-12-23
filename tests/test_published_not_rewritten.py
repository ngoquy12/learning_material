"""Lesson/session đã PUBLISHED nạp từ checkpoint không được ghi lại tài nguyên ra đĩa (bản sửa đúng chỗ trên đĩa phải còn)."""
import re
from pathlib import Path

SRC = (Path(__file__).resolve().parent.parent / "cli" / "commands" / "workflow_cmd.py").read_text(encoding="utf-8")


def test_moi_lan_nap_ban_da_xuat_ban_deu_bo_qua_ghi_dia():
    # Cả ba nhánh (tuần tự, song song, buổi không có lesson) quyết định dùng lại bản đã xuất bản qua một hàm.
    assert SRC.count("is already PUBLISHED.") == 1
    assert len(re.findall(r"must_run, \S+ = _prepare_unit\(", SRC)) == 3
    assert SRC.count("if not must_run:") + SRC.count("loaded_published = any(") == 3
    assert len(re.findall(r"\n\s*written = write_state_artifacts_to_disk\(final_state", SRC)) == 3
    # mọi lời gọi ghi đĩa ngay sau khi nạp checkpoint đều nằm trong nhánh else của `if loaded_published`
    for m in re.finditer(r"\n(\s*)written = write_state_artifacts_to_disk\(final_state", SRC):
        before = SRC[: m.start()].rstrip().splitlines()[-1].strip()
        assert before == "else:", before


def test_pham_vi_cam_gom_noi_dung_moi_buoi_sau():
    from cli.commands.workflow_cmd import forbidden_with_future_sessions

    sessions = [
        {"session_id": "Session 01", "title": "Nhập môn", "lessons": []},
        {"session_id": "Session 02", "title": "Mảng", "lessons": [{"title": "List", "details": "append, pop"}]},
        {"session_id": "Session 03", "title": "Hàng đợi", "lessons": [{"title": "Queue", "details": "enqueue, FIFO"}]},
    ]
    out = forbidden_with_future_sessions("CẤM: Heap", sessions, "Session 02")
    assert out.startswith("CẤM: Heap") and "Hàng đợi" in out and "enqueue, FIFO" in out
    assert "append, pop" not in out  # nội dung của chính buổi này không bị cấm
    assert forbidden_with_future_sessions("CẤM: Heap", sessions, "Session 03") == "CẤM: Heap"


def test_tieu_de_buoi_xa_khong_bi_cat_mat():
    from cli.commands.workflow_cmd import forbidden_with_future_sessions

    sessions = [{"session_id": "Session 01", "title": "A", "lessons": []}]
    sessions += [{"session_id": f"Session {n:02d}", "title": f"Buổi {n}",
                  "lessons": [{"title": f"Bài {n}", "details": "chi tiết rất dài " * 40}]} for n in range(2, 30)]
    sessions.append({"session_id": "Session 30", "title": "Buổi xa", "lessons": [{"title": "Kỹ thuật hai con trỏ", "details": "x"}]})
    out = forbidden_with_future_sessions("", sessions, "Session 01", max_chars=1500)
    assert "Kỹ thuật hai con trỏ" in out and "Buổi xa" in out
