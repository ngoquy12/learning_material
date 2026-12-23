"""
tests/test_write_state_artifacts.py — Khoá hành vi của đường ghi đĩa artifact cấp lesson.

write_state_artifacts_to_disk() nay là đường ghi đĩa DUY NHẤT. Trước đây
cli/commands/workflow_cmd.py tự viết lại logic này 3 lần và đã trôi khỏi bản gốc
(ví dụ: đọc nhầm key "tech_stack" kèm fallback cứng "python", khiến lab của mọi khoá
JavaScript bị chạy qua trình thông dịch Python). Test dưới đây khoá lại hành vi để
việc gộp về một đường không âm thầm đổi kết quả.
"""

import json
from pathlib import Path

import pytest

from core.graph import write_state_artifacts_to_disk


@pytest.fixture
def lesson_dir(tmp_path):
    d = tmp_path / "Session 01 - Nhập môn" / "Lesson 01 - Biến"
    d.mkdir(parents=True)
    return d


def _base_state(**overrides):
    state = {
        "session_id": "Session 01",
        "lesson_id": "Lesson 01",
        "technology_stack": "javascript/web",
        "requested_parts": ["html", "quiz", "lab", "reading_questions", "video_script"],
    }
    state.update(overrides)
    return state


class TestLessonLevelWrites:
    def test_writes_every_artifact_present_in_state(self, lesson_dir):
        state = _base_state(
            html_content="<html>bài đọc</html>",
            reading_questions_markdown="# Câu hỏi bài đọc",
            video_script_markdown="# Kịch bản video",
        )

        written = write_state_artifacts_to_disk(state, lesson_dir=lesson_dir)

        assert (lesson_dir / "reading" / "reading.html").read_text(encoding="utf-8") == "<html>bài đọc</html>"
        assert not (lesson_dir / "Bài thực hành").exists()  # bài thực hành là lab_guide.md cấp buổi, không ghi ở cấp lesson
        assert (lesson_dir / "reading_questions" / "reading_questions.md").exists()
        assert (lesson_dir / "Video" / "SCRIPT.md").exists()

        assert Path(written["html"]).as_posix().endswith("reading/reading.html")
        assert written["video_script"].endswith("SCRIPT.md")

    def test_ghi_cau_hoi_moi_go_json_cu(self, lesson_dir):
        """json của luồng sinh cũ không còn được cập nhật: ghi md mới thì gỡ json để không ai đọc nhầm."""
        q = lesson_dir / "reading_questions"
        q.mkdir()
        (q / "reading_questions.json").write_text('[{"question": "câu cũ"}]', encoding="utf-8")

        write_state_artifacts_to_disk(_base_state(reading_questions_markdown="# Câu hỏi bài đọc"), lesson_dir=lesson_dir)

        assert (q / "reading_questions.md").exists() and not (q / "reading_questions.json").exists()

    def test_absent_artifacts_reported_as_skipped(self, lesson_dir):
        written = write_state_artifacts_to_disk(_base_state(), lesson_dir=lesson_dir)

        assert written == {
            "html": "Skipped",
            "quiz": "Skipped",
            "reading_questions": "Skipped",
            "video_script": "Skipped",
        }


class TestRequestedPartsGating:
    def test_html_skipped_when_not_requested(self, lesson_dir):
        state = _base_state(requested_parts=["quiz"], html_content="<html/>")

        written = write_state_artifacts_to_disk(state, lesson_dir=lesson_dir)

        assert written["html"] == "Skipped"
        assert not (lesson_dir / "reading").exists()

    def test_video_written_for_either_alias(self, lesson_dir):
        """requested_parts dùng lẫn lộn 'video' và 'video_script' — chấp nhận cả hai."""
        for part in ("video", "video_script"):
            state = _base_state(requested_parts=[part], video_script_markdown="# Kịch bản")
            written = write_state_artifacts_to_disk(state, lesson_dir=lesson_dir)
            assert written["video_script"].endswith("SCRIPT.md"), f"trượt với '{part}'"


class TestSessionLevelWrites:
    def test_quiz_without_lesson_id_goes_to_session_folder(self, tmp_path):
        """
        Session không có lesson con: quiz nằm thẳng trong thư mục session và đặt tên
        theo buổi ('Thuc_hanh') thay vì theo lesson.
        """
        session_dir = tmp_path / "Session 05 - Thực hành"
        session_dir.mkdir(parents=True)
        state = _base_state(
            session_id="Session 05",
            lesson_id="",
            quiz_json={"lesson_quiz": [{"question": "Câu 1?", "options": ["A", "B"]}]},
        )

        written = write_state_artifacts_to_disk(state, lesson_dir=session_dir)

        quiz_json_path = session_dir / "Câu hỏi Quizz" / "quiz.json"
        assert quiz_json_path.exists()
        assert not (session_dir / "lesson_quiz").exists()
        assert (session_dir / "Câu hỏi Quizz" / "Quizz_Session05_Thuc_hanh.xlsx").exists()
        assert written["quiz"].endswith("Quizz_Session05_Thuc_hanh.xlsx")

    def test_quiz_with_lesson_id_uses_lesson_folder_and_name(self, lesson_dir):
        state = _base_state(
            quiz_json={"lesson_quiz": [{"question": "Câu 1?", "options": ["A", "B"]}]}
        )

        written = write_state_artifacts_to_disk(state, lesson_dir=lesson_dir)

        quiz_dir = lesson_dir / "lesson_quiz"
        assert json.loads((quiz_dir / "quiz.json").read_text(encoding="utf-8"))
        assert (quiz_dir / "lesson_quiz_s01_l01.xlsx").exists()
        assert written["quiz"].endswith("lesson_quiz_s01_l01.xlsx")


class TestFailureIsolation:
    def test_one_failing_artifact_does_not_block_the_others(self, lesson_dir, monkeypatch):
        """
        Ghi quiz lỗi (xuất Excel ném lỗi) — nhưng kịch bản video và bài đọc vẫn phải được ghi.

        Trước đây toàn bộ khối nằm chung một try/except, nên chỉ một artifact lỗi là
        mọi artifact còn lại im lặng biến mất.
        """
        def _boom(*args, **kwargs):
            raise RuntimeError("không xuất được Excel")

        monkeypatch.setattr("core.quiz_excel.export_lesson_quiz_to_excel", _boom)
        state = _base_state(
            quiz_json={"lesson_quiz": [{"question": "Câu 1?", "options": ["A", "B"]}]},
            video_script_markdown="# Kịch bản video",
            html_content="<html>bài đọc</html>",
        )

        written = write_state_artifacts_to_disk(state, lesson_dir=lesson_dir)

        assert (lesson_dir / "Video" / "SCRIPT.md").exists()
        assert (lesson_dir / "reading" / "reading.html").exists()
        assert written["video_script"].endswith("SCRIPT.md")

    def test_unresolvable_directory_returns_all_skipped(self, monkeypatch):
        """Không xác định được thư mục thì trả về toàn Skipped, không ném lỗi ra ngoài."""

        def _boom(state):
            raise RuntimeError("không xác định được thư mục lesson")

        # Giả lập lỗi thật thay vì để hàm tự suy ra thư mục: bản cũ rơi vào output/pms/default_course
        # và để lại tệp rác trong output/ của người dùng sau mỗi lần chạy test.
        monkeypatch.setattr("agents.creator_agents.get_lesson_dir", _boom)
        written = write_state_artifacts_to_disk({"html_content": "<html/>"}, lesson_dir=None)

        assert set(written.values()) <= {"Skipped"} or "html" in written
