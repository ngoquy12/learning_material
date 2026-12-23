"""
core/artifact_writer.py — Đường ghi artifact cấp lesson ra đĩa.

Tách khỏi core/graph.py vì hai mối quan tâm khác hẳn nhau: graph.py mô tả ĐỒ THỊ
sản xuất (node nào chạy sau node nào), còn quyết định artifact nào ghi vào thư mục
nào là chuyện của tầng lưu trữ. Gộp chung khiến graph.py phình gần 800 dòng và
không còn đọc được đồ thị trong một màn hình.

Đây vẫn là ĐƯỜNG GHI ĐĨA DUY NHẤT cho artifact cấp lesson, và vẫn được tái xuất
từ core.graph để không phá các import sẵn có.
"""

import threading
from pathlib import Path
from typing import Dict, Optional

from core.course_layout import file_name, folder_name, to_long_path
from core.course_migration import LEGACY_DIR
from core.artifact_status import is_approved
from core.draft_guard import edited_files, replacing_draft, snapshot
from core.existing_content import KEPT_NOTE, is_placeholder
from core.state import DEFAULT_LESSON_PARTS, AgentState


def _quiz_title(state: AgentState, lesson_dir: Path) -> str:
    """Tên lesson (hoặc session khi không có lesson con) cho tiêu đề quiz.md, lấy từ PM trước, thư mục sau."""
    import json
    import re

    session_id, lesson_id = state.get("session_id", ""), state.get("lesson_id", "")
    try:
        sessions = json.loads(state.get("full_curriculum") or "[]")
    except (TypeError, ValueError):
        sessions = []
    for s in sessions if isinstance(sessions, list) else []:
        if not isinstance(s, dict) or s.get("session_id") != session_id:
            continue
        if not lesson_id:
            return str(s.get("title") or session_id)
        for l in s.get("lessons", []) or []:
            if isinstance(l, dict) and l.get("lesson_id") == lesson_id and l.get("title"):
                return str(l["title"])
    # Thư mục dạng "Lesson 01 - Tên bài": bỏ tiền tố mã.
    return re.sub(r"^(Lesson|Session)\s*\d+\s*-\s*", "", lesson_dir.name).strip() or lesson_dir.name


def _retire_questions_json(lesson_dir: Path) -> None:
    """
    `reading_questions.json` của luồng sinh cũ không được cập nhật nữa; để cạnh tệp md thì người đọc nhầm sẽ lấy câu hỏi
    lệch bài đọc. Khung rỗng thì xóa; tệp có nội dung chuyển vào `legacy/` (cùng cách đặt tên với core/course_migration.py),
    không đè bản đã chuyển trước đó.
    """
    folder = folder_name("reading_questions")
    old = lesson_dir / folder / "reading_questions.json"
    if not to_long_path(old).is_file():
        return
    if is_placeholder(old):
        to_long_path(old).unlink()
        return
    legacy = to_long_path(lesson_dir / LEGACY_DIR / folder)
    legacy.mkdir(parents=True, exist_ok=True)
    target, n = legacy / old.name, 1
    while target.exists():
        n += 1
        target = legacy / f"{old.stem}_{n}{old.suffix}"
    try:
        to_long_path(old).rename(target)
    except OSError as exc:
        print(f"  [Câu hỏi bài đọc] Không chuyển được {old.name} vào {LEGACY_DIR}/ (tệp đang mở?), để nguyên tại chỗ: {exc}")
        for created in (legacy, legacy.parent):
            if not any(created.iterdir()):
                created.rmdir()
        return
    print(f"  [Câu hỏi bài đọc] Chuyển {old.name} của luồng cũ vào {LEGACY_DIR}/{folder}/{target.name}")


# Đầu của giá trị trả về cho phần không ghi được; nơi gọi phải coi phần đó là hỏng.
WRITE_FAILED = "FAILED"

# Các nhánh quiz và câu hỏi bài đọc của cùng lesson chạy song song: băm hay chép tệp khi nhánh kia đang ghi dở sẽ sai.
_WRITE_LOCK = threading.Lock()


def write_state_artifacts_to_disk(state: AgentState, lesson_dir: Optional[Path] = None) -> Dict[str, str]:
    """Ghi các artifact cấp lesson trong `state`; xem `_write_state_artifacts`."""
    with _WRITE_LOCK:
        return _write_state_artifacts(state, lesson_dir)


def _write_state_artifacts(
    state: AgentState,
    lesson_dir: Optional[Path] = None
) -> Dict[str, str]:
    """
    Ghi mọi artifact cấp lesson đang có trong state ra đĩa.

    ĐÂY LÀ ĐƯỜNG GHI ĐĨA DUY NHẤT cho artifact cấp lesson. Trước đây
    cli/commands/workflow_cmd.py tự viết lại toàn bộ logic này 3 lần (nhánh tuần tự,
    nhánh song song, nhánh session không có lesson con) — mỗi lần thêm một loại tài
    nguyên mới phải sửa 4 chỗ, và thực tế đã trôi khỏi nhau.

    Args:
        state: AgentState chứa các artifact đã sinh.
        lesson_dir: Thư mục lesson đích. Nếu None thì suy ra từ state qua get_lesson_dir().
            Caller nào đã tự tính thư mục phải truyền vào đây, để không phụ thuộc vào
            việc 2 cách suy ra thư mục có trùng nhau hay không.

    Returns:
        Dict ánh xạ tên artifact -> đường dẫn đã ghi, hoặc "Skipped" nếu bỏ qua.
        Caller dùng kết quả này để dựng báo cáo, thay vì tự suy lại đường dẫn.
    """
    from agents.creator_agents import get_lesson_dir
    import json

    written: Dict[str, str] = {
        "html": "Skipped",
        "quiz": "Skipped",
        "reading_questions": "Skipped",
        "video_script": "Skipped",
    }

    try:
        if lesson_dir is None:
            lesson_dir = get_lesson_dir(state)
        lesson_dir.mkdir(parents=True, exist_ok=True)
    except Exception as e:
        print(f"  [Write Disk Warning] Không xác định được thư mục lesson: {e}")
        contents = {"html": "html_content", "quiz": "quiz_json", "reading_questions": "reading_questions_markdown",
                    "video_script": "video_script_markdown"}
        return {part: f"{WRITE_FAILED} ({e})" if state.get(contents[part]) else "Skipped" for part in written}

    requested_parts = state.get("requested_parts") or DEFAULT_LESSON_PARTS

    # Tài nguyên giảng viên đã duyệt (--approve) không bao giờ bị ghi đè, trừ khi --force.
    from core.approvals import LOCKABLE_ARTIFACTS, is_state_artifact_locked

    # Bài thực hành không còn là tài nguyên cấp lesson (nay là lab_guide.md cấp buổi): không xét khóa ở đây.
    locked = {a for a in LOCKABLE_ARTIFACTS if a != "practical_lab" and is_state_artifact_locked(state, a)}
    for a in locked:
        print(f"  [Approval Lock] '{a}' đã được giảng viên duyệt: giữ nguyên bản trên đĩa.")
    # Học liệu đã có trên đĩa từ trước (core/existing_content.py) được bảo vệ như bản đã khóa.
    kept = set(state.get("kept_parts") or []) - locked
    for a in sorted(kept):
        print(f"  [Giữ bản cũ] '{a}': {KEPT_NOTE}, không ghi lại.")
    # Phần có thể đã sửa tay (core/draft_guard.py) chỉ được kiểm lại, không bao giờ ghi đè.
    edited = set(state.get("edited_parts") or {}) - locked - kept
    locked |= kept | edited
    tech_stack = str(state.get("technology_stack") or "")
    drafts = state.get("replaced_drafts") or {}

    def record(part: str) -> None:
        """Cất băm của bản vừa ghi để lượt sau biết tệp có bị sửa tay hay không."""
        state["written_hashes"] = {**(state.get("written_hashes") or {}), part: snapshot(lesson_dir, part, tech_stack)}

    def write_reading_markdown(html_path: Path, html_sub: Path) -> None:
        """reading.md song hành cùng reading.html theo chuẩn LMS."""
        try:
            from agents.creators.quiz_creator import extract_lang_tag
            from core.course_nature import non_code_of_state
            from core.renderers.reading_markdown import convert_html_to_markdown

            md_content = convert_html_to_markdown(
                str(html_path), default_lang=extract_lang_tag(str(state.get("technology_stack") or ""), non_code_of_state(state))
            )
            md_path = html_sub / file_name("reading", "md")
            md_path.write_text(md_content, encoding="utf-8")
            written["markdown"] = str(md_path)
        except Exception as me:
            print(f"  [Write Disk Warning] Lỗi sinh reading.md: {me}")
            written["html"] = f"{WRITE_FAILED} (reading.md: {me})"

    # Mỗi artifact ghi trong try riêng: một artifact lỗi không được làm chết những
    # artifact còn lại. Trước đây cả khối nằm chung 1 try — chỉ cần lab thiếu
    # tech_stack là require_tech_stack raise, và video script phía sau im lặng
    # không bao giờ được ghi.

    # 1. Bài đọc HTML
    if "html" in requested_parts and state.get("html_content") and "html" not in locked:
        try:
            html_sub = lesson_dir / folder_name("reading")
            html_sub.mkdir(parents=True, exist_ok=True)
            html_path = html_sub / file_name("reading", "html")
            with replacing_draft(lesson_dir, "html", drafts.get("html"), tech_stack):
                html_path.write_text(state["html_content"], encoding="utf-8")
                written["html"] = str(html_path)
                write_reading_markdown(html_path, html_sub)
            record("html")
        except Exception as e:
            print(f"  [Write Disk Warning] Lỗi ghi reading.html: {e}")
            written["html"] = f"{WRITE_FAILED} ({e})"

    if "html" in edited and is_approved((state.get("artifacts_status") or {}).get("html")):
        # Bài đọc sửa tay đã đạt: reading.md theo kịp bản sửa, trừ khi chính reading.md cũng được sửa.
        recorded = (state.get("written_hashes") or {}).get("html") or {}
        markdown = f"{folder_name('reading')}/{file_name('reading', 'md')}"
        if markdown in recorded and markdown not in edited_files(lesson_dir, "html", recorded, tech_stack):
            html_sub = lesson_dir / folder_name("reading")
            write_reading_markdown(html_sub / file_name("reading", "html"), html_sub)
            fresh = snapshot(lesson_dir, "html", tech_stack).get(markdown, "")
            state["written_hashes"] = {**state["written_hashes"], "html": {**recorded, markdown: fresh}}

    # 2. Quizz (JSON + Excel)
    if "quiz" in requested_parts and state.get("quiz_json") and "quiz" not in locked:
        try:
            s_num_str = state.get("session_id", "").replace(" ", "")
            l_num_str = state.get("lesson_id", "").replace(" ", "")

            if l_num_str:
                quiz_sub = lesson_dir / folder_name("lesson_quiz")
                excel_name = file_name("lesson_quiz", "xlsx", state.get("session_id", ""), state.get("lesson_id", ""))
            else:
                # Session không có lesson con: quiz thuộc về cả session (buổi thực hành),
                # nên đặt thẳng trong thư mục session và đặt tên theo buổi thay vì theo lesson.
                quiz_sub = lesson_dir / folder_name("practice_quiz")
                excel_name = f"Quizz_{s_num_str}_Thuc_hanh.xlsx"

            from core.quiz_excel import export_lesson_quiz_to_excel, write_lesson_quiz_markdown, write_together

            quiz_data = state.get("quiz_json", {})
            if isinstance(quiz_data, dict):
                quiz_items = quiz_data.get("lesson_quiz") or quiz_data.get("quiz") or []
            else:
                quiz_items = quiz_data

            json_path = quiz_sub / file_name("lesson_quiz", "json")

            def write_json(path: Path) -> None:
                path.write_text(json.dumps(state["quiz_json"], ensure_ascii=False, indent=2), encoding="utf-8")

            if not quiz_items:
                # Bộ rỗng không bao giờ thay bộ đang có.
                print("  [Write Disk Warning] Quiz không có câu nào: không ghi.")
            else:
                # quiz.md cùng nội dung với quiz.json (thay tệp giữ chỗ lúc dựng khung) để cổng quiz_lesson và
                # giảng viên đọc được; xlsx là bản import LMS. Ba tệp được ghi trọn bộ hoặc giữ nguyên cả.
                title = _quiz_title(state, lesson_dir)
                with replacing_draft(lesson_dir, "quiz", drafts.get("quiz"), tech_stack):
                    write_together([
                        (quiz_sub / excel_name, lambda path: export_lesson_quiz_to_excel(quiz_items, str(path))),
                        (json_path, write_json),
                        (quiz_sub / file_name("lesson_quiz", "md"),
                         lambda path: write_lesson_quiz_markdown(quiz_items, str(path), title)),
                    ])
                record("quiz")
                written["quiz"] = str(quiz_sub / excel_name)
        except Exception as e:
            print(f"  [Write Disk Warning] Lỗi ghi quiz: {e}")
            written["quiz"] = f"{WRITE_FAILED} ({e})"

    # 4. Câu hỏi bài đọc
    if (state.get("reading_questions_markdown") or state.get("reading_questions_json")) and "reading_questions" not in locked:
        try:
            rq_sub = lesson_dir / folder_name("reading_questions")
            rq_sub.mkdir(parents=True, exist_ok=True)
            rq_md = state.get("reading_questions_markdown")
            if not rq_md and state.get("reading_questions_json"):
                from agents.creators.reading_questions_creator import format_reading_questions_to_markdown
                rq_md = format_reading_questions_to_markdown(state["reading_questions_json"])
            if rq_md:
                rq_path = rq_sub / file_name("reading_questions", "md")
                with replacing_draft(lesson_dir, "reading_questions", drafts.get("reading_questions"), tech_stack):
                    rq_path.write_text(rq_md, encoding="utf-8")
                written["reading_questions"] = str(rq_path)
                record("reading_questions")
                _retire_questions_json(lesson_dir)
        except Exception as e:
            print(f"  [Write Disk Warning] Lỗi ghi câu hỏi bài đọc: {e}")
            written["reading_questions"] = f"{WRITE_FAILED} ({e})"

    # 5. Kịch bản video
    wants_video = "video" in requested_parts or "video_script" in requested_parts
    if wants_video and state.get("video_script_markdown") and "video_script" not in locked:
        try:
            video_sub = lesson_dir / folder_name("video")
            video_sub.mkdir(parents=True, exist_ok=True)
            video_path = video_sub / "SCRIPT.md"
            video_path.write_text(state["video_script_markdown"], encoding="utf-8")
            written["video_script"] = str(video_path)
        except Exception as e:
            print(f"  [Write Disk Warning] Lỗi ghi kịch bản video: {e}")
            written["video_script"] = f"{WRITE_FAILED} ({e})"

    for a in locked:
        if not str(written.get(a, "")).startswith(WRITE_FAILED):
            written[a] = "Kept" if a in kept | edited else "Locked"
    return written
