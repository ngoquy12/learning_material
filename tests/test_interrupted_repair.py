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


def _run_parts(state):
    """Chạy các nhánh không gọi LLM của một lượt mà mọi phần được yêu cầu đã đạt, rồi tới bước xuất bản."""
    from agents.creators.session_compiler_creator import session_compiler_agent
    from core.graph import skip_unrequested

    for part in ("html", "quiz", "reading_questions", "video_script"):
        if part not in state["requested_parts"]:
            skip_unrequested(state, part)
    return session_compiler_agent(state)["artifacts_status"]


@pytest.mark.parametrize("status, on_disk, session", [
    ("Pending", True, "Pending"), ("Skipped", True, "Pending"), ("FAILED", True, "FAILED"), ("Pending Human Review", True, "Pending Human Review"),
    ("Approved", True, "PUBLISHED"), ("Pending", False, "PUBLISHED"), ("Skipped", False, "PUBLISHED")])
def test_unrequested_part_on_disk_must_be_approved_before_publishing(tmp_path, status, on_disk, session):
    _write(tmp_path, "lesson_quiz")
    cached = _published(tmp_path, "Lesson 01")
    cached["artifacts_status"].update(session="Pending", quiz=status, video_script="Pending")
    if not on_disk:
        (tmp_path / "lesson_quiz" / "quiz.json").unlink()
    state, must_run, _ = _prepare_unit({**_fresh("Lesson 01"), "requested_parts": ["html"]}, tmp_path, cached, False)
    assert must_run
    statuses = _run_parts(state)
    assert statuses["session"] == session
    expected = "Skipped" if not on_disk else "Pending" if status == "Skipped" else status
    assert str(statuses["quiz"]) == expected  # phần đã đạt vẫn là đã đạt, không thành Skipped


def test_unrequested_video_script_does_not_hold_the_lesson(tmp_path):
    """Kịch bản video thuộc giai đoạn 3: không tham gia quy tắc này."""
    _write(tmp_path, "lesson_quiz")
    (tmp_path / folder_name("video")).mkdir()
    (tmp_path / folder_name("video") / "SCRIPT.md").write_text("Lời giảng của video.\n" * 5, encoding="utf-8")
    cached = _published(tmp_path, "Lesson 01")
    cached["artifacts_status"].update(session="Pending", video_script="Pending")
    state, *_ = _prepare_unit(_fresh("Lesson 01"), tmp_path, cached, False)
    statuses = _run_parts(state)
    assert (statuses["session"], statuses["video_script"]) == ("PUBLISHED", "Skipped")


def test_all_requested_parts_kept_still_reports_the_unfinished_one(tmp_path):
    """Bài đọc được giữ nên không phải chạy gì, nhưng quiz đang sửa dở vẫn phải hiện trong báo cáo và mã thoát."""
    from core.run_results import exit_code, lesson_row

    _write(tmp_path, "lesson_quiz")
    cached = _published(tmp_path, "Lesson 01")
    cached["artifacts_status"].update(session="Pending", quiz="Pending")
    cached["kept_parts"] = ["html", "reading_questions"]
    state, must_run, _ = _prepare_unit({**_fresh("Lesson 01"), "requested_parts": ["html"]}, tmp_path, cached, False)
    row = lesson_row(state, "Session 02", "Lesson 01", "t", tmp_path, {"html": "a", "quiz": "b", "video_script": "c"}, "")
    assert not must_run and row["parts"]["quiz"] == "Pending" and exit_code([row]) == 1


@pytest.mark.parametrize("html, session, after", [
    ("Pending Human Review", "Pending Human Review", "Pending Human Review"), ("FAILED", "FAILED", "FAILED"), ("Pending", "Pending", "Pending"),
    ("Approved", "Pending Human Review", "PUBLISHED"), ("Skipped", "PUBLISHED", "PUBLISHED"), (None, None, "PUBLISHED")])
def test_forced_run_of_the_quiz_remembers_the_reading(tmp_path, html, session, after):
    """`--parts quiz --force`: bài đọc còn dở giữ lesson chưa xuất bản; đã đạt, đã xuất bản hoặc không có điểm lưu thì không."""
    _write(tmp_path, "lesson_quiz")
    cached = _published(tmp_path, "Lesson 01")
    cached["artifacts_status"].update(html=html, session=session)
    fresh = {**_fresh("Lesson 01"), "requested_parts": ["quiz"], "force_rebuild": True}
    state, must_run, _ = _prepare_unit(fresh, tmp_path, cached if html else None, True)
    assert must_run and "quiz" not in {*state["kept_parts"], *state["edited_parts"]}  # phần được yêu cầu vẫn được sinh lại
    assert str(state["artifacts_status"].get("quiz", "Pending")) == "Pending"
    if html in ("Pending", "FAILED", "Pending Human Review"):
        assert state["written_hashes"]["html"] == cached["written_hashes"]["html"]  # lượt sau còn biết bài đọc có bị sửa tay không
    assert _run_parts(state)["session"] == after


def test_part_approved_by_the_lecturer_does_not_hold_a_forced_run(tmp_path, monkeypatch):
    monkeypatch.setattr("cli.commands.workflow_cmd.is_state_artifact_locked", lambda state, part: part == "html" and not state["force_rebuild"])
    _write(tmp_path, "lesson_quiz")
    cached = _published(tmp_path, "Lesson 01")
    cached["artifacts_status"].update(html="Pending Human Review", session="Pending Human Review")
    state, *_ = _prepare_unit({**_fresh("Lesson 01"), "requested_parts": ["quiz"], "force_rebuild": True}, tmp_path, cached, True)
    assert _run_parts(state)["session"] == "PUBLISHED"
