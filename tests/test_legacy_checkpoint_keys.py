"""
Checkpoint cũ (SQLite) có thể còn các khóa của thiết kế bài thực hành theo lesson.
Các khóa đó đã bị gỡ khỏi schema/reducer; nạp checkpoint cũ vẫn phải chạy và khóa lạ
bị bỏ qua (không được ghi ra đĩa, không làm hỏng việc gộp trạng thái).
"""

import importlib

from core.dag_engine import get_reducer, merge_branch_states, override
from core.resume import merge_resume_state
from core.schemas.agent_state_schema import validate_state

LEGACY_KEYS = {
    "practical_lab_markdown": "# Lab cũ",
    "practical_lab_html": "<html>lab cũ</html>",
    "lab_json": {"title": "Lab cũ"},
}


def _old_state():
    state = {
        "session_id": "Session 01",
        "lesson_id": "Lesson 01",
        "technology_stack": "python",
        "html_content": "<html>bài đọc</html>",
        "artifacts_status": {"html": "Approved", "practical_lab": "Approved"},
    }
    state.update(LEGACY_KEYS)
    return state


def test_checkpoint_cu_nap_duoc_va_qua_validate(tmp_path, monkeypatch):
    monkeypatch.setenv("STORAGE_DIR", str(tmp_path / "storage"))
    from core import paths, persistence

    paths.reset_path_cache()
    importlib.reload(persistence)
    try:
        persistence.save_checkpoint("legacy_keys", _old_state())
        loaded = persistence.load_checkpoint("legacy_keys")
        assert loaded is not None
        validate_state(loaded, caller="test")  # extra="allow": khóa lạ không bị từ chối
        assert loaded["html_content"] == "<html>bài đọc</html>"
    finally:
        paths.reset_path_cache()
        importlib.reload(persistence)


def test_khoa_cu_khong_con_trong_reducer_va_gop_van_chay():
    for key in LEGACY_KEYS:
        assert get_reducer(key) is override  # rơi về mặc định, không cần đăng ký
    fresh = {"requested_parts": ["quiz"], "artifacts_status": {"quiz": "Pending"}}
    merged = merge_resume_state(_old_state(), fresh)
    assert merged["requested_parts"] == ["quiz"]
    assert merged["artifacts_status"]["quiz"] == "Pending"
    out = merge_branch_states(merged, {"Quiz": {"quiz_json": [{"q": 1}]}})
    assert out["quiz_json"] == [{"q": 1}]


def test_khoa_cu_khong_duoc_ghi_ra_dia(tmp_path):
    from core.graph import write_state_artifacts_to_disk

    lesson_dir = tmp_path / "Session 01" / "Lesson 01"
    lesson_dir.mkdir(parents=True)
    state = _old_state()
    state["requested_parts"] = ["html", "quiz", "lab", "reading_questions", "video_script"]
    write_state_artifacts_to_disk(state, lesson_dir=lesson_dir)
    names = {p.name for p in lesson_dir.rglob("*") if p.is_file()}
    assert "reading.html" in names
    assert not any(n.startswith("practical_lab") for n in names)


def test_old_checkpoint_key_not_reused():
    from core.persistence import lesson_checkpoint_key

    key = lesson_checkpoint_key("IT-301", "Session 01", "Lesson 01")
    assert "ks26" in key and key != "IT-301_Session 01_Lesson 01"
    assert lesson_checkpoint_key("IT-301", "Session 01", "") != "IT-301_Session 01"
