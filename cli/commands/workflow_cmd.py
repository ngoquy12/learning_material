"""
cli/commands/workflow_cmd.py
Core orchestration workflow executor for LangGraph Multi-Agent Learning Content generation.
"""

import os
import sys
import json
from pathlib import Path
from typing import List, Dict, Any

from core.state import AgentState
from core.approvals import course_key_from_pm, is_session_asset_locked, is_state_artifact_locked
from core.resume import merge_resume_state
from core.lesson_summary import build_lesson_summary
from core.artifact_writer import WRITE_FAILED
from core.graph import PART_CONTENT, compile_learning_content_workflow, save_state_checkpoint, write_state_artifacts_to_disk
from core.course_layout import file_name, folder_name, to_long_path
from core.existing_content import (
    KEPT_NOTE,
    kept_parts,
    lesson_parts_on_disk,
    missing_parts,
    reading_path,
    requested_lesson_parts,
    session_quizzes_on_disk,
)
from core.persistence import lesson_checkpoint_key
from core.course_migration import LegacyLayoutError, ensure_ks26_layout
from core.course_titles import apply_english_titles, translate_course_titles
from cli.curriculum_parser import (
    parse_all_sessions,
    type_title_conflict,
    parse_lesson_filter,
    lesson_matches,
    run_session_level_assets,
    detect_tech_stack_from_curriculum,
    get_context_curriculum,
    initialize_skeleton_structure,
    project_structure_reviewer_agent,
    session_work_not_requested,
    session_dir_for,
    lesson_dir_for,
    is_exam_session,
    is_project_or_hackathon_session,
    is_practice_session
)
from cli.publisher import (
    generate_obsidian_vault,
    export_scorm_package_cli,
    show_cache_statistics,
    print_generation_summary,
    print_run_cost_report,
    handle_approval_command,
    handle_xapi_ingest,
    write_review_dashboard,
    stamp_course_version,
)
from core.artifact_status import ArtifactStatus, is_approved, is_failed, needs_human_review, skipped
from core.draft_guard import LESSON_DRAFTS, edited_files, replacing_draft, snapshot
from core.exceptions import PrerequisiteBlockedError
from core.run_results import Outcome, exit_code, lesson_row, stopped_row, unit_row, write_results
from core.course_nature import non_code_of_state
from core.renderers.reading_renderer import resolve_domain_engine
from core.semantic_cache import set_cache_namespace_prefix
from core.session_types import declared_session_type, detect_session_type, first_theory_lesson, is_theory_session, quiz_skip_reason, session_quiz_sets


# Nhãn bước dựng slide trong bảng kết quả và trang rà soát.
SLIDE_STEP = "Slide bài giảng"


def forbidden_with_future_sessions(forbidden_scope: str, sessions: list, session_id: str, max_chars: int = 9000) -> str:
    """Phạm vi cấm của PM cộng nội dung (tiêu đề, tiêu đề và chi tiết lesson) của MỌI buổi sau: kỹ thuật của buổi sau chưa được dùng.

    Dùng chung cho bài tập (lý thuyết, thực hành, mini project) và lab; trước đây bài tập lý thuyết chỉ nhận danh sách cấm cố định nên
    dạy trước kiểu dữ liệu của buổi sau, còn buổi thực hành bị cắt ở 25 mục."""
    idx = next((i for i, s in enumerate(sessions) if s.get("session_id") == session_id), len(sessions))
    later = sessions[idx + 1:]
    # Tiêu đề buổi và tiêu đề lesson của MỌI buổi sau đứng trước (ngắn, đủ nhận ra kỹ thuật); chi tiết lesson thêm sau nếu còn chỗ.
    titles = [s["title"] for s in later if s.get("title")] + [l["title"] for s in later for l in s.get("lessons", []) if l.get("title")]
    details = [l["details"] for s in later for l in s.get("lessons", []) if l.get("details")]
    combined = forbidden_scope or ""
    items = list(dict.fromkeys(titles + details))
    if items:
        future = "; ".join(items)[:max_chars]
        combined = f"{combined}; CÁC KIẾN THỨC BUỔI SAU TUYỆT ĐỐI CHƯA ĐƯỢC DÙNG: {future}".strip("; ")
    return combined


def course_roadmap_text(sessions: list) -> str:
    """Danh sách mọi session của PM (số, loại, tiêu đề): bài định hướng chỉ được nêu lộ trình có trong danh sách này."""
    return "\n".join(f"- {s.get('session_id', '')} ({s.get('session_type', '')}): {s.get('title', '')}" for s in sessions)
from agents.creators.exercise_package_creator import package_supported as _package_supported
from agents.creators.session_compiler_creator import publication_status


def _run_session_asset(summary, owner_session_id, label, fn, lock=None, course_key="", force=False, part=None, requested_parts=None, **kwargs):
    """
    Chạy một bước sinh tài nguyên cấp session; lỗi chỉ được ghi nhận, không làm dừng cả khóa.
    Trước đây một lỗi ở bài tập về nhà/bài giảng làm chết mọi buổi phía sau.

    `lock` là tên tài nguyên dùng với `--approve "<Buổi>/<tên>"`: nếu đã được giảng viên duyệt
    (và không có --force) thì bỏ qua, không sinh lại và không ghi đè.
    """
    # Chỉ sinh khi được yêu cầu: `--parts html` không được kéo theo 15 bài tập về nhà
    # (đã quan sát trong lần chạy thật: 15+ lượt gọi LLM không ai yêu cầu).
    if part and requested_parts is not None and part not in requested_parts:
        return None
    if lock:
        from core.approvals import is_session_asset_locked

        if is_session_asset_locked(lock, course_key, owner_session_id, force):
            print(f"  [Approval Lock] {owner_session_id} - {label}: đã được giảng viên duyệt, giữ nguyên (dùng --force để sinh lại).")
            return None
    try:
        return fn(**kwargs)
    except Exception as err:
        print(f"  [Session Asset Error] {owner_session_id} - {label}: {err}")
        summary.append(unit_row(owner_session_id, "", label, f"FAILED ({err})", outcome=Outcome.EXCEPTION, artifact=label, reason=str(err)))
        return None


def _stopped_lesson_row(session_id, lesson_id, title, err) -> dict:
    """Dòng báo cáo của một đơn vị dừng vì ngoại lệ, kèm thông báo trên màn hình; bị chặn bởi phép kiểm tiên quyết thì không phải lỗi."""
    if isinstance(err, PrerequisiteBlockedError):
        print(f"  [Tiên quyết] {session_id} {lesson_id}".rstrip() + f": bị chặn. {err.reason}")
        return stopped_row(session_id, lesson_id, title, err.reason, blocked=True)
    import traceback

    traceback.print_exception(type(err), err, err.__traceback__)
    print(f"❌ Error processing {session_id} - {lesson_id}: {err}")
    return stopped_row(session_id, lesson_id, title, err)


def _session_is_blocked(summary, session_id) -> bool:
    """Phép kiểm tiên quyết đã dừng ít nhất một đơn vị của buổi trong lượt chạy này."""
    return any(row["session_id"] == session_id and row["outcome"] is Outcome.BLOCKED for row in summary)


def _run_session_lab_guide(summary, session_id, session_title, session_dir, tech_stack, chosen_domain,
                           allowed_scope, forbidden_scope, course_key, force, requested_parts):
    """Bước cấp buổi: dựng `lab_guide.md` từ các bài đọc đã xong của buổi (chạy sau khi lesson có đủ, trước quiz buổi)."""
    from agents.creators.lab_guide_creator import generate_session_lab_guide

    print(f"  ---> [Bài thực hành] Đang dựng lab_guide.md cho {session_id}...")
    return _run_session_asset(
        summary, session_id, "Bài thực hành", generate_session_lab_guide,
        lock="practical_lab", course_key=course_key, force=force,
        part="practical_lab", requested_parts=requested_parts,
        session_title=session_title,
        tech_stack=tech_stack,
        session_dir=session_dir,
        chosen_domain=chosen_domain,
        allowed_scope=allowed_scope,
        forbidden_scope=forbidden_scope,
        session_id=session_id,
    )


def _keep_existing(state: AgentState, unit_dir: Path, cached_state, force: bool) -> bool:
    """
    Ghi vào state những phần đã có trên đĩa phải giữ (`kept_parts`). Trả True khi không còn phần nào phải
    sinh: khi đó không chạy workflow, state chỉ mang bài đọc đang có làm ngữ cảnh cho tài nguyên cấp buổi.
    """
    kept = kept_parts(unit_dir, cached_state, force)
    state["kept_parts"] = sorted(kept)
    if not kept:
        return False
    label = f"{state['session_id']} {state['lesson_id']}".strip()
    print(f"  [Giữ bản cũ] {label}: {', '.join(sorted(kept))}: {KEPT_NOTE} (dùng --force để sinh lại).")
    if missing_parts(state["requested_parts"], state["session_kind"], kept):
        return False
    # Không chạy gì cho lesson này, nhưng phần đang sửa dở từ lượt trước (vd. quiz) vẫn phải hiện trong báo cáo và mã thoát.
    recorded = (cached_state or {}).get("artifacts_status") or {}
    for part in _unrequested_parts(state, unit_dir) - kept:
        state["artifacts_status"][part] = recorded.get(part, ArtifactStatus.PENDING)
    _mark_unfinished_parts(state, unit_dir)
    state["artifacts_status"].update({part: ArtifactStatus.KEPT for part in kept})
    if "html" in kept:
        state["html_content"] = to_long_path(reading_path(unit_dir)).read_text(encoding="utf-8-sig", errors="replace")
    status, unfinished = publication_status(state)
    if unfinished:
        print(f"  [Chưa xong] {label}: phần còn dở từ lượt trước, lượt này không yêu cầu: {', '.join(unfinished)}.")
    state["artifacts_status"]["session"] = status if unfinished else ArtifactStatus.KEPT
    return True


def _unrequested_parts(state: AgentState, unit_dir: Path) -> set:
    """Phần giai đoạn 1 có tệp trên đĩa và hợp với loại buổi mà lượt này không yêu cầu (kịch bản video thuộc giai đoạn 3)."""
    stage_1 = requested_lesson_parts(["html", "quiz"], state["session_kind"])
    return (lesson_parts_on_disk(unit_dir) & stage_1) - requested_lesson_parts(state["requested_parts"], state["session_kind"])


def _mark_unfinished_parts(state: AgentState, unit_dir: Path) -> None:
    """
    `unfinished_parts`: phần không được yêu cầu, có tệp trên đĩa mà chưa đạt. Lượt này không sinh và không kiểm chúng, nhưng chúng
    không thành Skipped và lesson không PUBLISHED. Phần giữ từ bản cũ (`kept_parts`) và phần giảng viên đã duyệt không tính.
    """
    statuses, unfinished = state["artifacts_status"], []
    for part in sorted(_unrequested_parts(state, unit_dir) - set(state["kept_parts"])):
        status = statuses.get(part)
        if is_state_artifact_locked({**state, "force_rebuild": False}, part):
            statuses[part] = ArtifactStatus.APPROVED
        elif is_failed(status) or needs_human_review(status):
            unfinished.append(part)
        elif not is_approved(status):
            statuses[part] = ArtifactStatus.PENDING
            unfinished.append(part)
    state["unfinished_parts"] = unfinished


def course_dir_for_pm(excel_path: str) -> Path:
    """Thư mục môn của một tệp PM: PM nằm trong output/pms/<môn>/ thì là chính thư mục đó, ngược lại output/pms/<tên tệp PM>."""
    path = Path(excel_path)
    if "pms" in path.parent.parts and path.parent.name != "pms":
        return path.parent
    return Path("output") / "pms" / path.stem.replace("PM_Generated_", "").replace("_Updated", "").strip()


def _prepare_unit(state: AgentState, unit_dir: Path, cached_state, force: bool) -> tuple:
    """
    Quyết định với lesson (hoặc buổi không có lesson con): (state, có phải chạy workflow không, kết quả nếu đã rõ).

    Không bao giờ sinh đè bản đã có người sửa (core/draft_guard.py); `--force` sinh lại mọi phần được yêu cầu.
    """
    label = f"{state['session_id']} {state['lesson_id']}".strip()
    state.update(edited_parts={}, replaced_drafts={}, unfinished_parts=[], is_non_code=non_code_of_state(state),
                 lesson_dir=str(to_long_path(unit_dir)))
    published = bool(cached_state) and cached_state.get("artifacts_status", {}).get("session") == ArtifactStatus.PUBLISHED
    missing = set()
    if published and not force:
        # Điểm lưu không thắng đĩa: phần được yêu cầu mà không còn trên đĩa (hoặc chưa từng sinh) thì phải sinh.
        missing = missing_parts(state["requested_parts"], state["session_kind"], lesson_parts_on_disk(unit_dir))
        if not missing:
            print(f"  [Checkpoint] {label} is already PUBLISHED. Using cached state.")
            return cached_state, False, Outcome.PUBLISHED_EARLIER
        print(f"  [Checkpoint] {label} đã PUBLISHED nhưng trên đĩa thiếu {', '.join(sorted(missing))}: sinh phần thiếu, giữ các phần còn lại.")
    if _keep_existing(state, unit_dir, cached_state, force):
        return state, False, None
    if cached_state and not force:
        print(f"  [Checkpoint] Found intermediate checkpoint for {label}. Resuming...")
        state = merge_resume_state(cached_state, state)
        if published:
            _forget_missing_parts(state, missing)
        else:
            _protect_edited_parts(state, unit_dir, cached_state.get("edited_parts") or {})
        _mark_unfinished_parts(state, unit_dir)
    elif force:
        _recall_unrequested_parts(state, unit_dir, cached_state)
    return state, True, None


def _recall_unrequested_parts(state: AgentState, unit_dir: Path, cached_state) -> None:
    """
    `--force` sinh lại phần được yêu cầu từ đầu, nhưng điều đã biết về các phần khác không được mất: phần còn hỏng, còn dở hay chờ
    duyệt giữ lesson chưa xuất bản, phần đã đạt vẫn là đã đạt, và dấu lần ghi cuối còn đó để lượt sau nhận ra bản sửa tay.
    """
    cached = cached_state or {}
    statuses, parts = cached.get("artifacts_status") or {}, _unrequested_parts(state, unit_dir)
    unfinished = {part for part in parts if is_failed(statuses.get(part)) or needs_human_review(statuses.get(part))}
    state["kept_parts"] = sorted((kept_parts(unit_dir, cached_state, False) & parts) - unfinished)
    state["artifacts_status"].update({part: statuses[part] for part in parts if part in statuses})
    state["written_hashes"] = {part: h for part, h in (cached.get("written_hashes") or {}).items() if part in parts}
    _protect_edited_parts(state, unit_dir, cached.get("edited_parts") or {}, parts)
    _mark_unfinished_parts(state, unit_dir)


def _record_failed_writes(final_state: AgentState, written: dict) -> None:
    """Phần không ghi được ra đĩa là phần hỏng: báo trong kết quả, và điểm lưu không còn là PUBLISHED nên lượt sau làm lại."""
    failed = {part: note for part, note in written.items() if str(note).startswith(WRITE_FAILED)}
    if not failed:
        return
    statuses = final_state.setdefault("artifacts_status", {})
    for part, note in failed.items():
        statuses[part] = statuses["session"] = ArtifactStatus.FAILED
        final_state.setdefault("review_logs", []).append({"source": "Disk_Writer", "feedback": f"'{part}': {note}"})
    save_state_checkpoint(final_state)


def _forget_missing_parts(state: AgentState, missing: set) -> None:
    """Bỏ kết quả cũ của phần đã mất khỏi đĩa để nó được sinh lại thật, không phải ghi lại từ điểm lưu."""
    # Lesson đang sửa dở thì không còn là PUBLISHED: bị ngắt giữa chừng, lượt sau phải chạy tiếp chứ không bỏ qua.
    state["artifacts_status"]["session"] = ArtifactStatus.PENDING
    for part in missing:
        state["artifacts_status"][part] = ArtifactStatus.PENDING
        for key in PART_CONTENT[part]:
            state.pop(key, None)
    if "html" in missing:
        # Quiz và câu hỏi soạn theo bài đọc cũ: giữ tệp, nhưng phải kiểm lại với bài đọc mới thay vì coi là đã đạt.
        for part in sorted({"quiz", "reading_questions"} & set(state["kept_parts"])):
            state["kept_parts"].remove(part)
            state["edited_parts"][part] = "được soạn theo bài đọc cũ, còn bài đọc vừa được sinh lại"
            state["artifacts_status"][part] = ArtifactStatus.PENDING


def _protect_edited_parts(state: AgentState, unit_dir: Path, to_review: dict, only: set = frozenset(LESSON_DRAFTS)) -> None:
    """
    Chia các phần dở của lượt trước thành bản đã sửa tay (`edited_parts`) và bản nháp của pipeline (`replaced_drafts`).
    `to_review`: `edited_parts` của lượt trước; phần nào lượt đó chưa kịp kiểm lại (bị ngắt) thì vẫn chỉ kiểm lại, không sinh.
    `only`: chỉ xét các phần này.
    """
    recorded = state.get("written_hashes") or {}
    for part in sorted(lesson_parts_on_disk(unit_dir) & set(LESSON_DRAFTS) & only - set(state["kept_parts"])):
        changed = edited_files(unit_dir, part, recorded.get(part), state["technology_stack"])
        if not changed and part in to_review and state["artifacts_status"].get(part) == ArtifactStatus.PENDING:
            state["edited_parts"][part] = to_review[part]
        elif not changed and part == "reading_questions" and "html" not in state["edited_parts"] and all(
                is_approved(state["artifacts_status"].get(p)) for p in ("html", part)):
            # Khác bài đọc và quiz, nhánh câu hỏi không tự bỏ qua phần đã đạt: nói rõ ở đây để không sinh lại.
            state["edited_parts"][part] = "đã đạt ở lượt trước và bài đọc không đổi"
        elif not changed:
            state["replaced_drafts"][part] = recorded[part]
        elif part in recorded:
            state["edited_parts"][part] = f"đã được sửa tay ({', '.join(changed)})"
            state["artifacts_status"][part] = ArtifactStatus.PENDING
        else:
            state["edited_parts"][part] = "không có dấu lần ghi cuối (điểm lưu cũ) nên coi như đã sửa tay"


def execute_course_workflow(args) -> int:
    """
    Executes the full course material generation workflow across sessions and lessons.

    Trả mã thoát: 1 nếu còn đơn vị hỏng, bị chặn hoặc chờ người duyệt (sau khi đã chạy hết mọi đơn vị), 0 nếu không.
    """
    excel_path = args.pm

    # Thao tác quản trị (duyệt / xuất hồ sơ kiểm định) xử lý trước mọi thứ khác:
    # người dùng chạy chúng sau khi đọc trang rà soát, không phải để sinh nội dung.
    if handle_approval_command(args):
        return 0

    if handle_xapi_ingest(args):
        return 0

    if args.cache_stats:
        show_cache_statistics()
        return 0

    if args.scorm:
        export_scorm_package_cli(
            excel_path,
            xapi_endpoint=getattr(args, "xapi_endpoint", ""),
            xapi_auth=getattr(args, "xapi_auth", ""),
        )
        return 0

    if not os.path.exists(excel_path):
        print(f"Error: Excel PM file not found at {excel_path}")
        return 0

    if args.obsidian:
        sessions = parse_all_sessions(excel_path)
        generate_obsidian_vault(excel_path, sessions)
        return 0

    if args.scaffold:
        from scripts.scaffold_course_resources import scaffold_course_resources
        scaffold_course_resources(excel_path, str(course_dir_for_pm(excel_path)))
        return 0

    requested_parts = [p.strip().lower() for p in args.parts.split(",")] if args.parts != "all" else ["html", "quiz", "practical_lab", "slide", "video_script", "homework"]
    _known_parts = {"html", "quiz", "practical_lab", "slide", "video_script", "video", "homework", "reading_questions"}
    _unknown_parts = [p for p in requested_parts if p not in _known_parts]
    if _unknown_parts:
        print(f"[CẢNH BÁO] --parts có giá trị không hợp lệ, không có tác dụng và bị bỏ qua: {', '.join(_unknown_parts)}. Giá trị hợp lệ: {', '.join(sorted(_known_parts))} hoặc all.")
    requested_sessions = [s.strip().lower() for s in args.session.split(",")] if args.session != "all" else ["all"]
    _wanted_lessons = parse_lesson_filter(getattr(args, "lesson", ""))

    # --domain: đặt một lần cho cả lần chạy, trước mọi chỗ chọn domain bên dưới
    # (nhánh song song chạy bằng thread nên cùng thấy chế độ này).
    from core.domain_knowledge import set_domain_mode
    try:
        domain_mode = set_domain_mode(getattr(args, "domain", "auto"))
    except ValueError as exc:
        print(f"Lỗi: {exc}")
        return 0
    if domain_mode != "auto":
        print(f"Chế độ domain: {domain_mode}")

    print(f"Loading spreadsheet: {excel_path}")
    all_sessions = parse_all_sessions(excel_path)
    sessions = all_sessions
    print(f"Successfully loaded {len(all_sessions)} sessions from spreadsheet.")
    if "all" not in requested_sessions:
        sessions = [s for s in all_sessions if any(rs in s["session_id"].lower() for rs in requested_sessions)]
        print(f"Filtered to {len(sessions)} sessions matching {requested_sessions}.")

    workflow = compile_learning_content_workflow()
    # Tính trên toàn bộ PM: chạy --session một buổi sau không biến nó thành lesson đầu môn.
    first_lesson = first_theory_lesson(all_sessions)

    course_dir = course_dir_for_pm(excel_path)
    # Kiểm trước khi tạo thư mục và trước mọi lời gọi LLM.
    try:
        ensure_ks26_layout(course_dir)
    except LegacyLayoutError as exc:
        print(f"Lỗi: {exc}")
        sys.exit(1)
    course_dir.mkdir(parents=True, exist_ok=True)
    course_dir_name = f"pms/{course_dir.name}"

    # Cô lập semantic cache theo khoá học. Không có bước này thì hai khoá khác nhau
    # đều có "Session 01 / Lesson 01", và cơ chế đối sánh mờ có thể trả nội dung của
    # khoá này cho khoá kia. Đặt MỘT LẦN ở đây, trước khi bất kỳ luồng nào chạy.
    set_cache_namespace_prefix(course_dir.name)

    # Mở sổ đo chi phí cho lượt chạy này (token, số lượt gọi, tỷ lệ cache).
    from core.run_metrics import start_run
    start_run(f"{course_dir.name} | {args.session}")

    tech_stack = args.tech_stack.strip().lower() if getattr(args, "tech_stack", "") else ""
    if not tech_stack or tech_stack == "auto":
        tech_stack = detect_tech_stack_from_curriculum(all_sessions, excel_path)
        print(f"🤖 [Auto-Detected Tech Stack] Tự động trích xuất công nghệ từ giáo trình Excel: {tech_stack}")
    else:
        print(f"Detected course technology stack: {tech_stack}")
    if "html" in requested_parts:
        # Bộ dựng bài đọc cần biết công nghệ: phát hiện ở đây, không để tới lúc dựng trang, khi đã tốn lời gọi LLM.
        try:
            resolve_domain_engine(tech_stack)
        except ValueError as exc:
            print(f"Lỗi: {exc}")
            return 1

    if not args.approve_pm:
        print("\n=========================================")
        print(">>> Giai đoạn 0: Thẩm định PM Input <<<")
        print("=========================================")
        from agents.reviewer_agents import pm_reviewer_agent
        full_curriculum_json = json.dumps(all_sessions, ensure_ascii=False)
        report = pm_reviewer_agent(full_curriculum_json, tech_stack)
        
        report_path = course_dir / "pm_review_report.md"
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(report)
        print(f"\n[CHỜ DUYỆT PM] Hệ thống đã đánh giá file PM và xuất báo cáo tại {report_path}.")
        
        choice = input("Bạn có muốn AI tự động chỉnh sửa file Excel PM dựa trên các đề xuất này không? (y/n): ")
        if choice.strip().lower() == 'y':
            from agents.reviewer_agents import pm_updater_agent
            print("Đang tiến hành cập nhật PM...")
            updated_json = pm_updater_agent(full_curriculum_json, report, tech_stack)
            
            from core.pm_updater_excel import export_updated_pm_to_excel
            import json as json_lib
            try:
                clean_json = updated_json.replace("```json", "").replace("```", "").strip()
                parsed_json = json_lib.loads(clean_json)
                new_excel_path = str(Path(excel_path).with_name(f"{Path(excel_path).stem}_AI_Updated.xlsx"))
                export_updated_pm_to_excel(parsed_json, excel_path, new_excel_path)
                print(f"Đã lưu file PM mới tại: {new_excel_path}")
                print("Vui lòng chạy lại hệ thống với file Excel mới (--pm) và cờ --approve-pm!")
            except Exception as e:
                print(f"Lỗi khi cập nhật file Excel: {e}")
            return 0
        else:
            print("Vui lòng xem báo cáo, tự điều chỉnh file PM và chạy lại với cờ --approve-pm!")
            return 0

    # Một lượt dịch cho TOÀN môn (không phải danh sách đã lọc): `sessions` dùng chung dict nên cũng nhận title_en.
    # Buổi bị bỏ qua theo --parts không được tạo thư mục nên không cần tên; nếu tính cả chúng thì lượt nào cũng gọi LLM dịch lại.
    named_sessions = [s for s in all_sessions if not session_work_not_requested(s, requested_parts)]
    apply_english_titles(all_sessions, translate_course_titles(named_sessions, course_dir))

    # Lộ trình, buổi liền kề và kiểm tra tiên quyết luôn tính trên cả môn: `sessions` chỉ còn các buổi của --session.
    from core.graph import reset_prerequisite_cache
    course_curriculum = json.dumps(all_sessions, ensure_ascii=False)
    reset_prerequisite_cache()

    # Ảnh chụp tệp .md có sẵn: bước chuẩn hóa cuối lượt chạy không được sửa tệp mà lượt này không ghi.
    md_before = {p: p.read_bytes() for p in to_long_path(course_dir).rglob("*.md")}
    initialize_skeleton_structure(all_sessions, course_dir, requested_parts, args.session.strip().lower())
    project_structure_reviewer_agent(all_sessions, course_dir, requested_parts, args.session.strip().lower())

    # Kết quả của MỌI đơn vị trong lượt chạy (core/run_results.py): báo cáo cuối, trang rà soát và mã thoát đều lấy từ đây.
    summary = []

    for session in sessions:
        session_id = session["session_id"]
        session_title = session.get("title", "")

        if "all" not in requested_sessions and not any(rs in session_id.lower() for rs in requested_sessions):
            continue

        print(f"\n=====================================================================")
        print(f"PROCESSING SESSION: {session_id} - {session_title}")
        print(f"=====================================================================")

        is_exam = is_exam_session(session)
        is_project_or_hackathon = is_project_or_hackathon_session(session)
        is_practice = is_practice_session(session)

        # Loại buổi được xác định MỘT LẦN tại đây, nơi duy nhất còn đầy đủ dữ liệu PM
        # (tên buổi, hình thức, mã buổi), rồi truyền xuống state. Các pipeline phía
        # sau chỉ đọc khai báo này thay vì tự đoán lại từ mã buổi.
        session_kind = detect_session_type(session).value
        print(f"  [Session Kind] {session_id} được phân loại là: {session_kind}")
        conflict = type_title_conflict(session)
        if conflict:
            print(f"  [CẢNH BÁO] {conflict}")
        if declared_session_type(session) == "COMBINED":
            choice = ("bài thi" if is_exam else "dự án" if is_project_or_hackathon
                      else "buổi thực hành (sinh bộ bài thực hành)" if is_practice else "buổi bài đọc")
            print(f"  [Session Kind] {session_id} ghi hình thức ghép '{session.get('session_type')}': xử lý như {choice}.")
        if "quiz" in requested_parts and run_session_level_assets(_wanted_lessons) and not is_theory_session(session):
            print(f"  [Session Quiz] {session_id} không có quiz đầu/cuối giờ: {quiz_skip_reason(session)}.")

        # Một phép kiểm chung cho mọi nhánh dưới đây, trước khi tạo thư mục hay gọi LLM.
        skipped_work = session_work_not_requested(session, requested_parts)
        if skipped_work:
            print(f"  [Bỏ qua buổi] {session_id}: bỏ qua {skipped_work} vì --parts không gồm homework hoặc practical_lab.")
            summary.append(unit_row(session_id, "", session_title, "SKIPPED", note="Skipped (Not In --parts)", requested=requested_parts,
                                    reason=f"{skipped_work}: --parts không gồm homework hoặc practical_lab"))
            continue

        if is_exam:
            session_dir = session_dir_for(course_dir, session)
            session_dir.mkdir(parents=True, exist_ok=True)

            if not args.approve_pm:
                print(f"\n  ---> [Exam Session] PM chưa được duyệt (approve-pm), chỉ tạo khung thư mục cho: {session_id} - {session_title}")
                (session_dir / folder_name("exam_practical")).mkdir(parents=True, exist_ok=True)
                (session_dir / folder_name("exam_mcq")).mkdir(parents=True, exist_ok=True)
                (session_dir / folder_name("exam_oral")).mkdir(parents=True, exist_ok=True)
                summary.append(unit_row(session_id, "", session_title, skipped("PM chưa duyệt, chỉ tạo khung"), note="Skipped (Exam Session)"))
                continue

            title_lower = session_title.lower()
            exam_session_indices = [i for i, s in enumerate(all_sessions) if is_exam_session(s)]
            cur_all_idx = next((i for i, s in enumerate(all_sessions) if s["session_id"] == session_id), -1)
            if "cuối" in title_lower or "final" in title_lower:
                is_final = True
            elif "giữa" in title_lower or "midterm" in title_lower:
                is_final = False
            else:
                is_final = bool(exam_session_indices) and cur_all_idx == exam_session_indices[-1]

            prior_sessions_for_exam = all_sessions[:cur_all_idx] if cur_all_idx >= 0 else []
            future_sessions_for_exam = all_sessions[cur_all_idx + 1:] if cur_all_idx >= 0 else []

            previous_lessons_text = ""
            theory_titles = []
            for s in prior_sessions_for_exam:
                theory_titles.append(s.get("title", ""))
                for l in s.get("lessons", []):
                    previous_lessons_text += f"- {l['lesson_id']}: {l['title']} ({l.get('details', '')})\n"

            allowed_items = []
            for s in prior_sessions_for_exam:
                if s.get("allowed_scope"):
                    allowed_items.append(s["allowed_scope"])
                for l in s.get("lessons", []):
                    if l.get("title"):
                        allowed_items.append(l["title"])
                    if l.get("details"):
                        allowed_items.append(l["details"])
            allowed_scope_str = "; ".join(dict.fromkeys(x for x in allowed_items if x))

            forbidden_items = []
            if not is_final:
                for s in future_sessions_for_exam:
                    if s.get("title"):
                        forbidden_items.append(s["title"])
                    for l in s.get("lessons", []):
                        if l.get("title"):
                            forbidden_items.append(l["title"])
                        if l.get("details"):
                            forbidden_items.append(l["details"])
            forbidden_scope_str = "; ".join(dict.fromkeys(forbidden_items[:40]))

            curriculum_context_title = f"{session_title} " + " ".join(theory_titles)

            from core.domain_knowledge import get_domain_for_session as _get_domain_for_session_exam
            exam_domain_id = _get_domain_for_session_exam(session_id, session_title).get("domain_id", "")

            exam_type_label = "Thi Cuối Môn" if is_final else "Thi Giữa Môn"
            print(f"\n  ---> [Exam Session] Generating {exam_type_label} (Đề thi thực hành / trắc nghiệm / vấn đáp) for: {session_id} - {session_title}")

            from agents.exam_agents import generate_exam_session
            exam_reason = ""
            try:
                exam_result = generate_exam_session(
                    session_id=session_id,
                    session_title=session_title,
                    session_dir_path=str(session_dir),
                    tech_stack=tech_stack,
                    previous_lessons_text=previous_lessons_text,
                    curriculum_context_title=curriculum_context_title,
                    is_final=is_final,
                    session_info={"forbidden_scope": forbidden_scope_str, "allowed_scope": allowed_scope_str},
                    chosen_domain=exam_domain_id
                )
                if exam_result.get("approved"):
                    exam_status = "APPROVED"
                else:
                    exam_status = str(ArtifactStatus.PENDING_HUMAN_REVIEW)
                    exam_reason = str(exam_result.get("review_feedback", ""))
                    print(f"  [Exam Session] Bộ đề CHƯA qua reviewer, cần giảng viên rà lại: {exam_result.get('review_feedback', '')}")
            except Exception as e:
                print(f"  [Exam Session Error] {session_id}: {e}")
                exam_status, exam_reason = f"FAILED ({e})", str(e)

            summary.append(unit_row(session_id, "", session_title, exam_status, note="Skipped (Exam Session)", reason=exam_reason,
                                    html_file=f"Generated ({exam_type_label})", quiz_file=f"Generated ({exam_type_label})"))
            continue

        if is_project_or_hackathon or is_practice:
            print(f"\n  ---> Processing Session-Level: {session_id} - {session_title}")
            
            if args.approve_pm:
                try:
                    session_dir = session_dir_for(course_dir, session)
                    session_dir.mkdir(parents=True, exist_ok=True)

                    prior_sessions = []
                    for s in all_sessions:
                        if s["session_id"] == session_id:
                            break
                        prior_sessions.append(s)

                    previous_lessons_text = ""
                    latest_theory_session_text = ""
                    if prior_sessions:
                        latest_s = prior_sessions[-1]
                        latest_theory_session_text = f"Session: {latest_s.get('session_id', '')} - {latest_s.get('title', '')}\n"
                        for l in latest_s.get("lessons", []):
                            latest_theory_session_text += f"  * {l.get('lesson_id', '')}: {l.get('title', '')} ({l.get('details', '')})\n"

                        for s in prior_sessions:
                            for l in s.get("lessons", []):
                                previous_lessons_text += f"- {l['lesson_id']}: {l['title']} ({l.get('details', '')})\n"

                    combined_forbidden = forbidden_with_future_sessions(session.get("forbidden_scope", ""), all_sessions, session_id)

                    session_payload = dict(session)
                    session_payload["forbidden_scope"] = combined_forbidden
                    session_payload["allowed_scope"] = previous_lessons_text

                    from core.domain_knowledge import get_domain_for_session as _get_domain_for_session
                    project_practice_domain_id = _get_domain_for_session(session_id, session_title).get("domain_id", "")

                    is_mini_project = (str(session.get("session_code", "")).strip().upper() == "MINI_PROJECT"
                                       or str(session.get("session_type", "")).strip().lower() == "mini project")
                    if is_mini_project and _package_supported(tech_stack, session_title):
                        # Môn có bộ chạy test: một gói mini project (starter + test công khai, đáp án, test ẩn) qua cổng mini_project.
                        print(f"  [Mini project] Sinh gói mini project có kiểm thử cho: {session_title}")
                        from agents.creators.mini_project_creator import generate_mini_project_package
                        generate_mini_project_package(
                            session_id=session_id,
                            session_title=session_title,
                            session_dir=session_dir,
                            tech_stack=tech_stack,
                            previous_lessons_text=previous_lessons_text,
                            forbidden_scope=combined_forbidden,
                            allowed_scope=session.get("allowed_scope", "") or previous_lessons_text,
                            chosen_domain=project_practice_domain_id,
                            session_requirements=session.get("details", ""),
                            archive_root=Path("storage") / "archive" / "mini_project_cu",
                        )
                    elif is_project_or_hackathon:
                        print(f"  [Project/Hackathon] Generating Mini Project templates via Agent for: {session_title}")
                        from agents.project_agents import generate_mini_project_session
                        generate_mini_project_session(
                            session_id=session_id,
                            session_title=session_title,
                            session_dir_path=str(session_dir),
                            tech_stack=tech_stack,
                            previous_lessons_text=previous_lessons_text,
                            session_info=session_payload,
                            chosen_domain=project_practice_domain_id
                        )
                    elif is_practice and _package_supported(tech_stack, session_title):
                        # Môn có bộ chạy test: 5 gói bài tập (starter, đáp án mẫu, pytest) qua cổng nghiệm thu, như bài tập về nhà.
                        print(f"  [Practice] Sinh 5 gói bài tập thực hành có kiểm thử cho: {session_title}")
                        from agents.creators.practice_package_creator import generate_practice_suite
                        generate_practice_suite(
                            session_id=session_id,
                            session_title=session_title,
                            session_dir=session_dir,
                            tech_stack=tech_stack,
                            previous_lessons_text=previous_lessons_text,
                            forbidden_scope=combined_forbidden,
                            allowed_scope=session.get("allowed_scope", "") or previous_lessons_text,
                            chosen_domain=project_practice_domain_id,
                            session_requirements=session.get("details", ""),
                            archive_root=Path("storage") / "archive" / "bai_tap_thuc_hanh_cu",
                        )
                    elif is_practice:
                        print(f"  [Practice] Generating practice exercises via Agent for: {session_title}")
                        from agents.practice_agents import generate_practice_session_exercises
                        generate_practice_session_exercises(
                            session_id=session_id,
                            session_title=session_title,
                            session_dir_path=str(session_dir),
                            tech_stack=tech_stack,
                            previous_lessons_text=previous_lessons_text,
                            latest_theory_session=latest_theory_session_text,
                            forbidden_scope=combined_forbidden,
                            allowed_scope=previous_lessons_text,
                            chosen_domain=project_practice_domain_id
                        )
                except Exception as e:
                    summary.append(_stopped_lesson_row(session_id, "", session_title, e))
                    continue

                summary.append(unit_row(
                    session_id, "", session_title, "APPROVED", note="Skipped (Project/Practice)", requested=requested_parts,
                    html_file="Generated Project Templates" if is_project_or_hackathon else "Generated Practice Assignments"))
                continue

        if session["lessons"]:
            previous_lessons = []
            lessons_by_id = {l["lesson_id"]: l for l in session["lessons"]}
            
            from core.domain_knowledge import get_domain_for_session
            session_domain_data = get_domain_for_session(session_id, session_title)
            session_domain_id = session_domain_data.get("domain_id", "SHOPEE_FOOD")
            session_domain_name = session_domain_data.get("name_vi", "Hệ thống Đặt đồ ăn ShopeeFood")
            print(f"\n  ================================================================================")
            print(f"  [Session Domain Anchor] Session {session_id} - {session_title}")
            print(f"  -> Trục nghiệp vụ thống nhất 100%: {session_domain_name} ({session_domain_id})")
            print(f"  ================================================================================\n")

            # Check if Parallel Batch Execution is enabled via --parallel
            if getattr(args, "parallel", False):
                print(f"\n  ---> [Parallel Batch] Preparing parallel generation for Session: {session_id} ({len(session['lessons'])} lessons)")
                batch_states = []
                already_completed_states = []
                outcomes = {}  # lesson đã xuất bản từ lượt trước
                
                for idx, lesson in enumerate(session["lessons"]):
                    lesson_id = lesson["lesson_id"]
                    if not lesson_matches(lesson_id, _wanted_lessons):
                        continue
                    try:
                        lesson_title = lesson["title"]
                        lesson_details = lesson.get("details", "")
                        expected_output = lesson.get("expected_output", "")

                        # Bài đọc phải bị giới hạn đúng phạm vi kiến thức đã học tính đến lesson này —
                        # tái dùng CHÍNH XÁC cơ chế đã dùng cho quiz (calculate_lesson_scope_contract),
                        # trước đây reading generation không nhận forbidden_scope/allowed_scope nào cả.
                        from core.scope_calculator import calculate_lesson_scope_contract
                        _syllabus_for_scope = {"sessions": all_sessions}
                        _s_idx_for_scope = next((i for i, s in enumerate(all_sessions) if s["session_id"] == session_id), 0)
                        _allowed_set, _forbidden_set = calculate_lesson_scope_contract(_syllabus_for_scope, _s_idx_for_scope, idx)

                        state: AgentState = {
                            "session_id": session_id,
                            "lesson_id": lesson_id,
                            "lesson_title": lesson_title,
                            "session_title_en": session.get("title_en", ""),
                            "lesson_title_en": lesson.get("title_en", ""),
                            "pm_input": json.dumps(lesson, ensure_ascii=False),
                            "full_curriculum": json.dumps(get_context_curriculum(all_sessions, session_id), ensure_ascii=False),
                            "course_curriculum": course_curriculum,
                            "course_roadmap": course_roadmap_text(all_sessions),
                            "time_reference": {"weeks": 1, "hours_per_week": 10},
                            "learning_outcomes": {},
                            "program_structure": {},
                            "core_ssot": {
                                "session_title": lesson_title,
                                "lesson_details": lesson_details,
                                "expected_output": expected_output
                            },
                            "previous_lessons": previous_lessons.copy(),
                            "allowed_scope": sorted(_allowed_set),
                            "forbidden_scope": sorted(_forbidden_set),
                            "scope_source": "full_course",
                            "session_kind": session_kind,
                            "is_first_lesson": (session_id, lesson_id) == first_lesson,
                            "artifacts_status": {
                                "html": ArtifactStatus.PENDING, "slide": ArtifactStatus.PENDING,
                                "quiz": ArtifactStatus.PENDING, "video_script": ArtifactStatus.PENDING,
                                "session": ArtifactStatus.PENDING
                            },
                            "course_dir_name": course_dir_name,
                            "course_key": course_key_from_pm(excel_path),
                            "technology_stack": tech_stack,
                            "session_domain": session_domain_data,
                            "chosen_domain": session_domain_id,
                            "html_content": "", "slide_markdown": "", "quiz_json": {},
                            "video_script_markdown": "", "review_logs": [],
                            "requested_parts": requested_parts,
                            "force_rebuild": args.force,
                            "pm_approved": args.approve_pm
                        }

                        from core.persistence import load_checkpoint
                        checkpoint_key = lesson_checkpoint_key(course_dir.name, session_id, lesson_id)
                        cached_state = load_checkpoint(checkpoint_key)
                        state, must_run, outcomes[lesson_id] = _prepare_unit(
                            state, lesson_dir_for(session_dir_for(course_dir, session), lesson), cached_state, args.force)
                        (batch_states if must_run else already_completed_states).append(state)
                    except Exception as e:
                        # Lỗi lúc chuẩn bị chỉ hỏng riêng lesson này; các lesson khác của buổi vẫn chạy.
                        summary.append(_stopped_lesson_row(session_id, lesson_id, lesson["title"], e))

                # Execute pending batch states concurrently
                executed_states = []
                if batch_states:
                    from core.batch_runner import execute_lessons_batch_parallel
                    batch_concurrency = getattr(args, "concurrency", 4)
                    executed_states = execute_lessons_batch_parallel(
                        batch_states,
                        lambda st: workflow.run(st),
                        max_workers=batch_concurrency
                    )
                
                all_final_states = already_completed_states + executed_states
                
                # Post-process disk writes for all final states
                for final_state in all_final_states:
                    lesson_id = final_state.get("lesson_id", "")
                    lesson_title = final_state.get("lesson_title", "")
                    
                    if "batch_error" in final_state:
                        # Lesson dừng vì ngoại lệ: không có gì mới để ghi, cũng không làm ngữ cảnh cho phần cấp buổi.
                        summary.append(stopped_row(session_id, lesson_id, lesson_title, final_state["batch_error"],
                                                   blocked=bool(final_state.get("batch_blocked"))))
                        continue

                    try:
                        session_dir = session_dir_for(course_dir, session)
                        lesson_dir = lesson_dir_for(session_dir, lessons_by_id[lesson_id])
                        lesson_dir.mkdir(parents=True, exist_ok=True)

                        loaded_published = any(final_state is done for done in already_completed_states)
                        if loaded_published:
                            # Đã xuất bản: giữ nguyên tệp trên đĩa (có thể đã sửa đúng chỗ), không ghi lại từ checkpoint.
                            written = {"html": str(lesson_dir / folder_name("reading") / "reading.html"),
                                       "quiz": str(lesson_dir / folder_name("lesson_quiz")), "video_script": "Skipped"}
                        else:
                            written = write_state_artifacts_to_disk(final_state, lesson_dir=lesson_dir)
                            _record_failed_writes(final_state, written)
                        summary.append(lesson_row(dict(final_state, requested_parts=requested_parts), session_id, lesson_id, lesson_title,
                                                  lesson_dir, written, "Moved to Session Level", outcomes.get(lesson_id)))

                        rich_summary = build_lesson_summary(lesson_title, final_state)

                        previous_lessons.append({
                            "lesson_id": lesson_id,
                            "title": lesson_title,
                            "html_summary": rich_summary
                        })
                    except Exception as e:
                        summary.append(_stopped_lesson_row(session_id, lesson_id, lesson_title, e))
            else:
                # Standard Sequential Execution (Default)
                for idx, lesson in enumerate(session["lessons"]):
                    lesson_id = lesson["lesson_id"]
                    if not lesson_matches(lesson_id, _wanted_lessons):
                        continue
                    try:
                        lesson_title = lesson["title"]
                        lesson_details = lesson.get("details", "")
                        expected_output = lesson.get("expected_output", "")

                        print(f"\n  ---> Processing: {session_id} - {lesson_id}: {lesson_title}")

                        from core.scope_calculator import calculate_lesson_scope_contract
                        _syllabus_for_scope = {"sessions": all_sessions}
                        _s_idx_for_scope = next((i for i, s in enumerate(all_sessions) if s["session_id"] == session_id), 0)
                        _allowed_set, _forbidden_set = calculate_lesson_scope_contract(_syllabus_for_scope, _s_idx_for_scope, idx)

                        state: AgentState = {
                            "session_id": session_id,
                            "lesson_id": lesson_id,
                            "lesson_title": lesson_title,
                            "session_title_en": session.get("title_en", ""),
                            "lesson_title_en": lesson.get("title_en", ""),
                            "pm_input": json.dumps(lesson, ensure_ascii=False),
                            "full_curriculum": json.dumps(get_context_curriculum(all_sessions, session_id), ensure_ascii=False),
                            "course_curriculum": course_curriculum,
                            "course_roadmap": course_roadmap_text(all_sessions),
                            "time_reference": {
                                "weeks": 1,
                                "hours_per_week": 10
                            },
                            "learning_outcomes": {},
                            "program_structure": {},
                            "core_ssot": {
                                "session_title": lesson_title,
                                "lesson_details": lesson_details,
                                "expected_output": expected_output
                            },
                            "previous_lessons": previous_lessons.copy(),
                            "allowed_scope": sorted(_allowed_set),
                            "forbidden_scope": sorted(_forbidden_set),
                            "scope_source": "full_course",
                            "session_kind": session_kind,
                            "is_first_lesson": (session_id, lesson_id) == first_lesson,
                            "artifacts_status": {
                                "html": ArtifactStatus.PENDING,
                                "slide": ArtifactStatus.PENDING,
                                "quiz": ArtifactStatus.PENDING,
                                "video_script": ArtifactStatus.PENDING,
                                "session": ArtifactStatus.PENDING
                            },
                            "course_dir_name": course_dir_name,
                            "course_key": course_key_from_pm(excel_path),
                            "technology_stack": tech_stack,
                            "session_domain": session_domain_data,
                            "chosen_domain": session_domain_id,
                            "html_content": "",
                            "slide_markdown": "",
                            "quiz_json": {},
                            "video_script_markdown": "",
                            "review_logs": [],
                            "requested_parts": requested_parts,
                            "force_rebuild": args.force,
                            "pm_approved": args.approve_pm
                        }


                        if args.approve_pm and (is_project_or_hackathon or is_practice):
                            session_dir = session_dir_for(course_dir, session)
                            lesson_dir = lesson_dir_for(session_dir, lessons_by_id[lesson_id])
                            lesson_dir.mkdir(parents=True, exist_ok=True)

                            if is_project_or_hackathon:
                                print(f"  [Skip] Skipping AI generation for Project/Hackathon: {lesson_title}")
                                (lesson_dir / folder_name("entrance_test")).mkdir(exist_ok=True)
                                (lesson_dir / folder_name("srs")).mkdir(exist_ok=True)
                                (lesson_dir / folder_name("mini_project")).mkdir(exist_ok=True)
                            elif is_practice:
                                print(f"  [Skip] Skipping AI generation for Practice Session: {lesson_title}")
                                (lesson_dir / folder_name("practice_exercises")).mkdir(exist_ok=True)

                            summary.append(unit_row(session_id, lesson_id, lesson_title, "APPROVED", note="Skipped (Project/Practice)"))
                            continue
                    except Exception as e:
                        summary.append(_stopped_lesson_row(session_id, lesson_id, lesson["title"], e))
                        continue

                    # Run the pipeline for normal lessons
                    try:
                        from core.persistence import load_checkpoint
                        checkpoint_key = lesson_checkpoint_key(course_dir.name, session_id, lesson_id)
                        cached_state = load_checkpoint(checkpoint_key)
                        final_state, must_run, outcome = _prepare_unit(
                            state, lesson_dir_for(session_dir_for(course_dir, session), lessons_by_id[lesson_id]), cached_state, args.force)
                        if must_run:
                            final_state = workflow.run(final_state)
                        
                        session_dir = session_dir_for(course_dir, session)
                        lesson_dir = lesson_dir_for(session_dir, lessons_by_id[lesson_id])
                        lesson_dir.mkdir(parents=True, exist_ok=True)

                        if not must_run:
                            # Lesson đã xuất bản: tệp trên đĩa là bản chuẩn (có thể đã được sửa đúng chỗ sau khi xuất bản).
                            # Không ghi lại từ checkpoint, nếu không mọi chỉnh sửa trên đĩa bị trả về bản cũ.
                            written = {"html": str(lesson_dir / folder_name("reading") / "reading.html"),
                                       "quiz": str(lesson_dir / folder_name("lesson_quiz")), "video_script": "Skipped"}
                        else:
                            written = write_state_artifacts_to_disk(final_state, lesson_dir=lesson_dir)
                            _record_failed_writes(final_state, written)
                        summary.append(lesson_row(dict(final_state, requested_parts=requested_parts), session_id, lesson_id, lesson_title,
                                                  lesson_dir, written, "Skipped (Moved to Session Level)",
                                                  outcome))

                        rich_summary = build_lesson_summary(lesson_title, final_state)

                        previous_lessons.append({
                            "lesson_id": lesson_id,
                            "title": lesson_title,
                            "html_summary": rich_summary
                        })

                    except Exception as e:
                        summary.append(_stopped_lesson_row(session_id, lesson_id, lesson_title, e))

            session_blocked = _session_is_blocked(summary, session_id)
            if session_blocked:
                print(f"  [Tiên quyết] {session_id}: buổi bị chặn nên không sinh tài nguyên cấp buổi (quiz buổi, bài tập, slide, bài thực hành).")

            # Automatically generate Session-Level Assets (Session Slides & Session Homework Exercises)
            if args.approve_pm and not session_blocked and run_session_level_assets(_wanted_lessons) and not (is_project_or_hackathon or is_practice):
                session_dir = session_dir_for(course_dir, session)
                session_dir.mkdir(parents=True, exist_ok=True)
                
                session_lessons_text = f"Chi tiết kiến thức thực tế đã được duyệt sản xuất trong bài học ({session_title}):\n"
                for pl in previous_lessons:
                    session_lessons_text += f"\n=========================================\n"
                    session_lessons_text += f"BÀI HỌC {pl['lesson_id']}: {pl['title']}\n"
                    session_lessons_text += f"{pl['html_summary']}\n"
                
                from agents.homework_agents import generate_session_homework
                
                print(f"\n  ---> [Session Generator] Tự động sinh Bài giảng trên lớp & Bộ Bài tập Session cho {session_id} theo Domain [{session_domain_name}]...")
                session_forbidden_scope = forbidden_with_future_sessions(session.get("forbidden_scope", ""), all_sessions, session_id)
                _run_session_asset(summary, session_id, "Bài tập về nhà", generate_session_homework,
                    lock="homework", course_key=course_key_from_pm(excel_path), force=args.force,
                    part="homework", requested_parts=requested_parts,
                    session_id=session_id,
                    session_title=session_title,
                    session_dir_path=str(session_dir),
                    tech_stack=tech_stack,
                    previous_lessons_text=session_lessons_text,
                    forbidden_scope=session_forbidden_scope,
                    allowed_scope=session.get("allowed_scope", ""),
                    chosen_domain=session_domain_id
                )
                
                if "slide" in requested_parts:
                    # 1. Sinh Slide bài giảng PowerPoint (.pptx) & Outline theo chuẩn Create_Slide 3-Skill; outline này là đầu vào của slides.html
                    try:
                        from agents.creators.slide_deck_creator import generate_session_slide_deck
                        slide_deck_dir = session_dir / folder_name("slide_pptx")
                        print(f"  ---> [Slide bài giảng] Đang sinh file PowerPoint (.pptx) & Outline cho {session_id}...")
                        _run_session_asset(
                            summary, session_id, SLIDE_STEP, generate_session_slide_deck,
                            lock="slide", course_key=course_key_from_pm(excel_path), force=args.force,
                            session_title=session_title,
                            course_name=course_dir.name,
                            tech_stack=tech_stack,
                            target_dir=slide_deck_dir,
                            session_dir=session_dir,
                            chosen_domain=session_domain_id,
                            allowed_scope=session.get("allowed_scope", ""),
                            forbidden_scope=session_forbidden_scope
                        )
                    except Exception as e_slide:
                        print(f"  ⚠️ [Slide bài giảng] Lỗi khi sinh Slide PowerPoint: {e_slide}")
                        summary.append(unit_row(session_id, "", SLIDE_STEP, f"FAILED ({e_slide})", outcome=Outcome.EXCEPTION, artifact=SLIDE_STEP, reason=str(e_slide)))

                    # 2. Sinh Bài giảng trên lớp (slides.html) từ outline của bước 1; thiếu outline thì chỉ còn bản dashboard Visualizer
                    from agents.classroom_lecture_generator_agent import classroom_lecture_generator_agent
                    _run_session_asset(summary, session_id, "Bài giảng trên lớp", classroom_lecture_generator_agent.generate_lecture,
                        lock="lecture", course_key=course_key_from_pm(excel_path), force=args.force,
                        session_id=session_id,
                        session_title=session_title,
                        session_dir_path=str(session_dir),
                        tech_stack=tech_stack,
                        previous_lessons_text=session_lessons_text,
                        chosen_domain=session_domain_id,
                        forbidden_scope=session_forbidden_scope
                    )

                _run_session_lab_guide(
                    summary, session_id, session_title, session_dir, tech_stack, session_domain_id,
                    session.get("allowed_scope", ""), session_forbidden_scope,
                    course_key_from_pm(excel_path), args.force, requested_parts,
                )
        else:
            # Session with no sub-lessons
            state: AgentState = {
                "session_id": session_id,
                "lesson_id": "",
                "session_title_en": session.get("title_en", ""),
                "pm_input": json.dumps(session, ensure_ascii=False),
                "full_curriculum": json.dumps(get_context_curriculum(all_sessions, session_id), ensure_ascii=False),
                "course_curriculum": course_curriculum,
                "course_roadmap": course_roadmap_text(all_sessions),
                "time_reference": {"weeks": 1, "hours_per_week": 10},
                "learning_outcomes": {},
                "program_structure": {},
                "core_ssot": {"session_title": session_title, "lesson_details": "", "expected_output": ""},
                "previous_lessons": [],
                "session_kind": session_kind,
                "artifacts_status": {k: ArtifactStatus.PENDING for k in ("html", "slide", "quiz", "video_script", "session")},
                "course_dir_name": course_dir_name,
                        "course_key": course_key_from_pm(excel_path),
                "technology_stack": tech_stack,
                "html_content": "",
                "slide_markdown": "",
                "quiz_json": {},
                "video_script_markdown": "",
                "review_logs": [],
                "requested_parts": requested_parts,
                "force_rebuild": args.force,
                "pm_approved": args.approve_pm
            }

            try:
                from core.persistence import load_checkpoint
                checkpoint_key = lesson_checkpoint_key(course_dir.name, session_id, "")
                cached_state = load_checkpoint(checkpoint_key)
                final_state, must_run, outcome = _prepare_unit(state, session_dir_for(course_dir, session), cached_state, args.force)
                if must_run:
                    final_state = workflow.run(final_state)
                session_dir = session_dir_for(course_dir, session)
                session_dir.mkdir(parents=True, exist_ok=True)

                # Session không có lesson con: artifact ghi thẳng vào thư mục session (bản đã xuất bản thì giữ nguyên tệp trên đĩa).
                if not must_run:
                    written = {"html": str(session_dir / folder_name("reading") / "reading.html"),
                               "quiz": str(session_dir / folder_name("practice_quiz")), "video_script": "Skipped"}
                else:
                    written = write_state_artifacts_to_disk(final_state, lesson_dir=session_dir)
                    _record_failed_writes(final_state, written)
                summary.append(lesson_row(dict(final_state, requested_parts=requested_parts), session_id, "", session_title, session_dir,
                                          written, "Skipped (Temporarily Commented Out)",
                                          outcome))

                if args.approve_pm and not (is_project_or_hackathon or is_practice):
                    rich_summary = build_lesson_summary(session_title, final_state)
                        
                    session_lessons_text = rich_summary
                    
                    from agents.homework_agents import generate_session_homework
                    
                    session_forbidden_scope = forbidden_with_future_sessions(session.get("forbidden_scope", ""), all_sessions, session_id)
                    
                    from core.domain_knowledge import get_domain_for_session
                    sess_domain = get_domain_for_session(session_id, session_title)
                    
                    _run_session_asset(summary, session_id, "Bài tập về nhà", generate_session_homework,
                        lock="homework", course_key=course_key_from_pm(excel_path), force=args.force,
                        part="homework", requested_parts=requested_parts,
                        session_id=session_id,
                        session_title=session_title,
                        session_dir_path=str(session_dir),
                        tech_stack=tech_stack,
                        previous_lessons_text=session_lessons_text,
                        forbidden_scope=session_forbidden_scope,
                        allowed_scope=session.get("allowed_scope", ""),
                        chosen_domain=sess_domain.get("domain_id")
                    )
                    if "slide" in requested_parts:
                        # Buổi không có lesson con cũng đi qua bước Slide bài giảng trước: outline của nó là đầu vào của slides.html.
                        try:
                            from agents.creators.slide_deck_creator import generate_session_slide_deck
                            _run_session_asset(
                                summary, session_id, SLIDE_STEP, generate_session_slide_deck,
                                lock="slide", course_key=course_key_from_pm(excel_path), force=args.force,
                                session_title=session_title,
                                course_name=course_dir.name,
                                tech_stack=tech_stack,
                                target_dir=session_dir / folder_name("slide_pptx"),
                                session_dir=session_dir,
                                chosen_domain=sess_domain.get("domain_id"),
                                allowed_scope=session.get("allowed_scope", ""),
                                forbidden_scope=session_forbidden_scope
                            )
                        except Exception as e_slide:
                            print(f"  ⚠️ [Slide bài giảng] Lỗi khi sinh Slide PowerPoint: {e_slide}")
                            summary.append(unit_row(session_id, "", SLIDE_STEP, f"FAILED ({e_slide})", outcome=Outcome.EXCEPTION, artifact=SLIDE_STEP, reason=str(e_slide)))
                        from agents.classroom_lecture_generator_agent import classroom_lecture_generator_agent
                        _run_session_asset(summary, session_id, "Bài giảng trên lớp", classroom_lecture_generator_agent.generate_lecture,
                            lock="lecture", course_key=course_key_from_pm(excel_path), force=args.force,
                            session_id=session_id,
                            session_title=session_title,
                            session_dir_path=str(session_dir),
                            tech_stack=tech_stack,
                            previous_lessons_text=session_lessons_text,
                            chosen_domain=sess_domain.get("domain_id"),
                            forbidden_scope=session_forbidden_scope
                        )

                    _run_session_lab_guide(
                        summary, session_id, session_title, session_dir, tech_stack, sess_domain.get("domain_id"),
                        session.get("allowed_scope", ""), session_forbidden_scope,
                        course_key_from_pm(excel_path), args.force, requested_parts,
                    )

            except Exception as e:
                summary.append(_stopped_lesson_row(session_id, "", session_title, e))
                if isinstance(e, PrerequisiteBlockedError):
                    print(f"  [Tiên quyết] {session_id}: buổi bị chặn nên không sinh tài nguyên cấp buổi (quiz buổi, bài tập, slide, bài thực hành).")

        if _session_is_blocked(summary, session_id):
            continue  # tài nguyên cấp buổi dựng từ các lesson đã bị chặn: không sinh, đã báo ở trên

        # Quiz đầu giờ và cuối giờ: chỉ buổi lý thuyết, tính trên toàn bộ PM (không phải danh sách đã lọc).
        quiz_sets = session_quiz_sets(all_sessions, session_id)
        if "quiz" in requested_parts and run_session_level_assets(_wanted_lessons):
            # Bộ thật đang có ở buổi không sinh bộ đó (vd. bộ đầu giờ của buổi lý thuyết đầu tiên): chỉ báo, không xóa.
            for extra in sorted(session_quizzes_on_disk(session_dir_for(course_dir, session)) - set(quiz_sets)):
                print(f"  [Session Quiz] {session_id} đang có bộ {extra} nhưng buổi này không sinh bộ đó: giữ nguyên, không xóa.")
        if quiz_sets and "quiz" in requested_parts and run_session_level_assets(_wanted_lessons):
            print(f"  ---> Generating Session-Level Quizzes (Entrance & Exit) for {session_id}...")
            session_title_str = next((s["title"] for s in sessions if s["session_id"] == session_id), "")
            failures = []
            quiz_status, quiz_paths = {}, {}
            try:
                session_dir = session_dir_for(course_dir, session)
                session_dir.mkdir(parents=True, exist_ok=True)

                # Mỗi bộ một thư mục riêng; tệp .md, .xlsx và tệp đánh dấu cần duyệt nằm cùng thư mục.
                entrance_dir = session_dir / folder_name("entrance_quiz")
                exit_dir = session_dir / folder_name("exit_quiz")
                entrance_path = entrance_dir / file_name("entrance_quiz", "xlsx")
                exit_path = exit_dir / file_name("exit_quiz", "xlsx")

                from core.quiz_engine import count_valid_session_questions, generate_entrance_quiz, generate_exit_quiz
                from core.harness.quiz_rules import SESSION_QUIZ_SIZE, needs_review_path
                from core.persistence import load_checkpoint, save_checkpoint
                from core.quiz_excel import QuizWriteError, write_session_quiz_set
                from core.quiz_engine import review_edited_session_quiz

                current_topic = session_title_str
                s_idx = next((i for i, s in enumerate(all_sessions) if s["session_id"] == session_id), 0)

                # "Bài cũ" cho quizz đầu giờ phải là BÀI HỌC GẦN NHẤT của session lý thuyết gần nhất
                # (không phải nguyên cả session N-1, và phải bỏ qua các session Project/Hackathon/
                # Thực hành/Kiểm tra — những buổi không có nội dung lý thuyết để kiểm tra đầu giờ).
                # Đồng thời gom thêm bối cảnh các session lý thuyết trước đó (không chỉ 1 session)
                # để LLM có đủ ngữ cảnh ra đề "bài cũ" đa dạng, tránh bó hẹp vào đúng 1 lesson.
                previous_topic = "Tổng quan"
                previous_topics_context_list: list = []
                previous_lesson_titles: list = []
                for back_idx in range(s_idx - 1, -1, -1):
                    cand = all_sessions[back_idx]
                    if not is_theory_session(cand):
                        continue
                    cand_lessons = cand.get("lessons", [])
                    cand_topic = cand_lessons[-1]["title"] if cand_lessons else cand.get("title", "")
                    if not previous_topics_context_list:
                        previous_topic = cand_topic  # bài học gần nhất — trọng số chính
                        # Nhóm "bài cũ" xoay vòng qua MỌI lesson của buổi lý thuyết gần nhất (trước đây chỉ lesson cuối nên
                        # 30 câu cùng xoay quanh một chủ đề).
                        previous_lesson_titles = [l.get("title", "") for l in cand_lessons if l.get("title")]
                    previous_topics_context_list.append(cand_topic)
                    if len(previous_topics_context_list) >= 8:  # đủ ngữ cảnh, tránh prompt phình to
                        break

                previous_topics_context_str = "; ".join(previous_topics_context_list)
                # Nội dung của chính buổi này: nhóm "bài cũ" không được dùng; nhóm "bài mới" và bộ cuối giờ chỉ hỏi điều bài đọc đã dạy.
                current_session_scope = "; ".join(
                    f"{l.get('title', '')} ({l.get('details', '')})" if l.get("details") else str(l.get("title", ""))
                    for l in all_sessions[s_idx].get("lessons", [])) or current_topic
                from core.lesson_summary import session_reading_digest
                reading_digest = session_reading_digest(session_dir)

                from core.scope_calculator import calculate_lesson_scope_contract
                syllabus_data = {"sessions": all_sessions}
                num_lessons = len(all_sessions[s_idx].get("lessons", []))
                allowed_set, forbidden_set = calculate_lesson_scope_contract(syllabus_data, s_idx, max(0, num_lessons - 1))

                forbidden_scope_str = ", ".join(sorted(forbidden_set))
                allowed_scope_str = ", ".join(sorted(allowed_set))

                if is_session_asset_locked("session_quiz", course_key_from_pm(excel_path), session_id, args.force):
                    print(f"  [Approval Lock] {session_id} - Quiz đầu/cuối giờ đã được giảng viên duyệt, giữ nguyên.")
                    quiz_locked = True
                else:
                    quiz_locked = False
                # Bộ đã có trên đĩa được giữ (không có điểm lưu cho quiz buổi), trừ khi --force.
                quiz_kept = set() if args.force or quiz_locked else session_quizzes_on_disk(session_dir)
                # Bộ chờ duyệt: bản nháp của pipeline thì sinh lại, bản có người sửa thì giữ và kiểm lại (core/draft_guard.py).
                quiz_key = lesson_checkpoint_key(course_dir.name, session_id, "session_quizzes")
                quiz_hashes = dict((load_checkpoint(quiz_key) or {}).get("written_hashes") or {})
                quiz_drafts = {}
                for kind in sorted(quiz_kept & set(quiz_sets)):
                    set_xlsx = to_long_path(session_dir / folder_name(kind) / file_name(kind, "xlsx"))
                    if not needs_review_path(set_xlsx).is_file():
                        continue
                    if edited_files(session_dir, kind, quiz_hashes.get(kind), tech_stack):
                        review_edited_session_quiz(set_xlsx, forbidden_scope_str, f"{session_id} {kind}")
                    else:
                        quiz_drafts[kind] = quiz_hashes[kind]
                        print(f"  [Session Quiz] {session_id} {kind}: bản nháp chờ duyệt, không ai sửa từ lần ghi cuối: sinh lại.")
                quiz_kept -= set(quiz_drafts)
                if quiz_kept:
                    print(f"  [Giữ bản cũ] {session_id} {', '.join(sorted(quiz_kept))}: {KEPT_NOTE} (dùng --force để sinh lại).")
                if quiz_locked:
                    entrance_qs = exit_qs = None
                else:
                    entrance_qs = exit_qs = None
                    if "entrance_quiz" not in quiz_sets:
                        print(f"  [Session Quiz] {session_id} là buổi lý thuyết đầu tiên, chưa có bài cũ: chỉ sinh bộ cuối giờ.")
                    elif "entrance_quiz" not in quiz_kept:
                        entrance_qs = generate_entrance_quiz(
                            session_id=session_id,
                            current_topic=current_topic,
                            previous_topic=previous_topic,
                            previous_topics_context=previous_topics_context_str,
                            tech_stack=tech_stack,
                            forbidden_scope=forbidden_scope_str,
                            allowed_scope=allowed_scope_str,
                            current_session_scope=current_session_scope,
                            reading_digest=reading_digest,
                            previous_lessons=previous_lesson_titles,
                            current_lessons=[l.get("title", "") for l in all_sessions[s_idx].get("lessons", []) if l.get("title")],
                        )
                    if "exit_quiz" not in quiz_kept:
                        exit_qs = generate_exit_quiz(
                            session_id=session_id,
                            current_topic=current_topic,
                            tech_stack=tech_stack,
                            forbidden_scope=forbidden_scope_str,
                            allowed_scope=allowed_scope_str,
                            reading_digest=reading_digest,
                            current_lessons=[l.get("title", "") for l in all_sessions[s_idx].get("lessons", []) if l.get("title")],
                        )
            
                    # Mỗi bộ ghi độc lập: bộ thiếu câu không được thay bộ đang có, cũng không để lại tệp rỗng.
                    for kind, label, questions, folder, xlsx in (
                        ("entrance_quiz", "đầu giờ", entrance_qs, entrance_dir, entrance_path),
                        ("exit_quiz", "cuối giờ", exit_qs, exit_dir, exit_path),
                    ):
                        if questions is None:
                            continue
                        valid = count_valid_session_questions(questions)
                        if valid < SESSION_QUIZ_SIZE:
                            failures.append(f"bộ {label} chỉ có {valid}/{SESSION_QUIZ_SIZE} câu hợp lệ nên không ghi, "
                                            "tệp đang có được giữ nguyên; chạy lại để sinh")
                            quiz_status[kind] = ArtifactStatus.FAILED
                            continue
                        try:
                            with replacing_draft(session_dir, kind, quiz_drafts.get(kind), tech_stack):
                                write_session_quiz_set(questions, xlsx, folder / file_name(kind, "md"),
                                                       f"Quiz {label}: {session_title_str}")
                            quiz_hashes[kind] = snapshot(session_dir, kind, tech_stack)
                            save_checkpoint(quiz_key, {"written_hashes": quiz_hashes})
                        except QuizWriteError as write_err:
                            failures.append(f"bộ {label}: {write_err}")
                            quiz_status[kind] = ArtifactStatus.FAILED
                for kind in quiz_sets:
                    folder = session_dir / folder_name(kind)
                    quiz_paths[kind] = str(folder)
                    if kind in quiz_status:
                        continue
                    if not quiz_locked and needs_review_path(to_long_path(folder / file_name(kind, "xlsx"))).is_file():
                        quiz_status[kind] = ArtifactStatus.PENDING_HUMAN_REVIEW
                    elif kind in quiz_kept:
                        quiz_status[kind] = ArtifactStatus.KEPT
                    else:
                        quiz_status[kind] = ArtifactStatus.APPROVED
            except Exception as quiz_err:
                failures.append(str(quiz_err))
            if failures:
                # Một lỗi sinh quiz đầu/cuối giờ không được làm dừng cả khóa; ghi nhận để rà lại.
                print(f"  [Session Quiz Error] {session_id}: {'; '.join(failures)}")
                overall = f"FAILED ({'; '.join(failures)})"
            else:
                overall = next((s for s in (ArtifactStatus.PENDING_HUMAN_REVIEW, ArtifactStatus.APPROVED) if s in quiz_status.values()),
                               ArtifactStatus.KEPT)
            summary.append(unit_row(session_id, "", f"{session_title_str} (Quiz đầu/cuối giờ)", overall, artifact="session_quiz",
                                    quiz_file="ERROR" if failures else "; ".join(quiz_paths.values()), reason="; ".join(failures),
                                    requested=requested_parts, parts=quiz_status, paths=quiz_paths))

    # Chuẩn hóa nhãn ngôn ngữ và thụt lề của các khối mã trong tệp .md (core/code_style.py).
    try:
        from core.code_style import normalize_markdown_tree
        fixed_md = normalize_markdown_tree(to_long_path(course_dir), tech_stack, unchanged=md_before)
        if fixed_md:
            print(f"  [Chuẩn mã nguồn] Đã chuẩn hóa nhãn ngôn ngữ/thụt lề khối mã trong {len(fixed_md)} tệp .md")
    except Exception as style_err:
        print(f"  ⚠️ [Chuẩn mã nguồn] Bỏ qua bước chuẩn hóa fence: {style_err}")

    # Đánh số phiên bản TRƯỚC khi dựng trang rà soát: trang rà soát chỉ là công cụ
    # quản trị, không phải học liệu, nên nó không được tính vào ảnh chụp phiên bản.
    stamp_course_version(course_dir.name, course_dir)
    write_review_dashboard(course_dir.name, summary, course_dir)
    print_run_cost_report()
    print_generation_summary(summary)
    if getattr(args, "results_file", ""):
        write_results(summary, args.results_file, requested_parts)
    return exit_code(summary)
