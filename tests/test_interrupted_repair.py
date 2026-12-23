"""Sửa một lesson hoặc buổi đã PUBLISHED rồi bị ngắt: lượt sau chạy tiếp, phần được giữ không mất và không sinh lại."""
import pytest

from cli.commands.workflow_cmd import _prepare_unit
from core.artifact_status import ArtifactStatus
from core.course_layout import folder_name
from core.draft_guard import snapshot
from core.run_results import Outcome

PAGE = "<html><body>" + "<p>Nội dung bài đọc đã duyệt của lesson.</p>" * 30 + "</body></html>"


def _fresh(lesson_id, kind="THEORY"):
    return {"session_id": "Session 02", "lesson_id": lesson_id, "technology_stack": "python/core", "session_kind": kind,
            "requested_parts": ["html", "quiz"], "core_ssot": {"session_title": "Vòng lặp"}, "artifacts_status": {}}


def _write(unit, quiz_folder):
    for name, text in (("reading/reading.html", PAGE), ("reading_questions/reading_questions.md", "Câu hỏi về bài đọc.\n" * 20),
                       (f"{quiz_folder}/quiz.json", '[{"question": "Câu 1?", "options": ["a", "b"]}]')):
        (unit / name).parent.mkdir(parents=True, exist_ok=True)
        (unit / name).write_text(text, encoding="utf-8")


def _published(unit, lesson_id):
    parts = ("html", "quiz", "reading_questions")
    return {**_fresh(lesson_id), "html_content": PAGE, "quiz_json": [{"question": "Câu 1?"}],
            "artifacts_status": {**dict.fromkeys(parts, "APPROVED"), "session": "PUBLISHED"},
            "written_hashes": {p: snapshot(unit, p, "python/core") for p in parts}}


@pytest.mark.parametrize("lesson_id, quiz_folder", [("Lesson 01", folder_name("lesson_quiz")), ("", folder_name("practice_quiz"))], ids=["lesson", "buoi-khong-lesson"])
def test_unit_under_repair_is_not_published(tmp_path, lesson_id, quiz_folder):
    _write(tmp_path, quiz_folder)
    cached = _published(tmp_path, lesson_id)
    assert _prepare_unit(_fresh(lesson_id), tmp_path, cached, False)[1:] == (False, Outcome.PUBLISHED_EARLIER)

    page = tmp_path / "reading" / "reading.html"
    page.unlink()
    state, must_run, _ = _prepare_unit(_fresh(lesson_id), tmp_path, cached, False)
    assert must_run and state["artifacts_status"]["session"] == ArtifactStatus.PENDING
    assert cached["artifacts_status"]["session"] == "PUBLISHED"
    assert set(state["edited_parts"]) == {"quiz", "reading_questions"}

    # Bị ngắt khi bài đọc mới đã đạt còn quiz, câu hỏi chưa được kiểm lại: vẫn chỉ kiểm lại, không sinh.
    page.write_text(PAGE.replace("đã duyệt", "vừa sinh"), encoding="utf-8")
    state["written_hashes"] = {**state["written_hashes"], "html": snapshot(tmp_path, "html", "python/core")}
    state["artifacts_status"]["html"] = "APPROVED"
    again, must_run, _ = _prepare_unit(_fresh(lesson_id), tmp_path, state, False)
    assert must_run and set(again["edited_parts"]) == {"quiz", "reading_questions"}
    assert "sửa tay" not in " ".join(again["edited_parts"].values())


def test_kept_parts_survive_an_interrupted_repair(tmp_path):
    _write(tmp_path, "lesson_quiz")
    cached = _published(tmp_path, "Lesson 01")
    for path in (tmp_path / "lesson_quiz").iterdir():
        path.unlink()
    state, *_ = _prepare_unit(_fresh("Lesson 01"), tmp_path, cached, False)
    assert state["kept_parts"] == ["html", "reading_questions"]
    again, must_run, _ = _prepare_unit(_fresh("Lesson 01"), tmp_path, state, False)
    assert must_run and again["kept_parts"] == ["html", "reading_questions"]
    assert again["artifacts_status"]["html"] == "APPROVED" and again["artifacts_status"]["quiz"] == ArtifactStatus.PENDING


def test_draft_rejected_in_the_previous_run_is_still_regenerated(tmp_path):
    """Chỉ phần chưa kịp kiểm lại mới được giữ để kiểm; phần đã kiểm và chưa đạt theo quy tắc bản nháp như cũ."""
    _write(tmp_path, "lesson_quiz")
    cached = _published(tmp_path, "Lesson 01")
    cached["artifacts_status"].update(session="PENDING_HUMAN_REVIEW", quiz="PENDING_HUMAN_REVIEW")
    cached["edited_parts"] = {"quiz": "được soạn theo bài đọc cũ"}
    state, *_ = _prepare_unit(_fresh("Lesson 01"), tmp_path, cached, False)
    assert "quiz" in state["replaced_drafts"] and "quiz" not in state["edited_parts"]
