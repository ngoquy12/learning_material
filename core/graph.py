# core/graph.py
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Any, Optional
from core.dag_engine import Workflow, parallel, component, merge_branch_states
from core.state import AgentState, DEFAULT_LESSON_PARTS
from core.artifact_writer import write_state_artifacts_to_disk
from core.course_layout import folder_name, to_long_path
from core.persistence import lesson_checkpoint_key, save_checkpoint
from core.existing_content import KEPT_NOTE, is_placeholder_html, read_text, reading_path
from core.artifact_status import ArtifactStatus, is_approved, is_failed, needs_human_review, skipped
from core.retry_feedback import clear_retry_feedback, set_retry_feedback
from core.exceptions import GenerationError, PrerequisiteBlockedError
from core.scope_gate import STATUS_SCOPE_WARNING, audit_artifact_scope, record_scope_audit
from core.session_types import SessionType, detect_session_type, is_part_allowed
from agents import (
    objective_architect_agent, scheduler_agent, knowledge_base_agent,
    html_writer_agent, html_ux_reviewer,
    quiz_agent, sandbox_testing_agent,
    session_compiler_agent,
    lessons_learned_agent, knowledge_memory_agent, get_relevant_memories_for_creator,
    pm_reviewer_agent, objective_reviewer_agent
)

def save_state_checkpoint(state: AgentState):
    """Helper to save checkpoint with lesson-specific key if lesson_id is present, isolated by course."""
    course = state.get("course_dir_name", "").replace("pms/", "").strip("/")
    key = lesson_checkpoint_key(course, state.get('session_id', 'default'), state.get('lesson_id', ''))
    save_checkpoint(key, state)

# Tái xuất để tương thích ngược: cli/commands/workflow_cmd.py và
# tests/test_write_state_artifacts.py đang import hàm ghi đĩa từ core.graph.
__all__ = ["write_state_artifacts_to_disk", "compile_learning_content_workflow"]


@component
def node_pm_review(state: AgentState) -> AgentState:
    """Giai đoạn 0: Review PM Input trước khi cho phép chạy"""
    if not state.get("pm_approved", False):
        import os
        from core.state import require_tech_stack
        full_curriculum = state.get("full_curriculum", state.get("pm_input"))
        report = pm_reviewer_agent(full_curriculum, require_tech_stack(state, "node_pm_review"))
        report_path = os.path.join("output", "pm_review_report.md")
        os.makedirs(os.path.dirname(report_path), exist_ok=True)
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(report)
        raise ValueError(
            f"\n[CHỜ DUYỆT PM] Hệ thống đã đánh giá file PM và xuất báo cáo tại {report_path}.\n"
            f"Hãy xem báo cáo và điều chỉnh file PM. Sau khi PM đã duyệt, hãy truyền tham số pm_approved=True vào state để tiếp tục tiến trình!"
        )
    return state

# Kết quả kiểm tra tiên quyết theo (môn, công nghệ, PM): đồ thị chạy riêng cho từng lesson nhưng phép kiểm là của cả môn.
_PREREQUISITE_RESULTS: dict = {}
_PREREQUISITE_LOCK = threading.Lock()


def reset_prerequisite_cache() -> None:
    """Gọi ở đầu mỗi lượt chạy CLI."""
    with _PREREQUISITE_LOCK:
        _PREREQUISITE_RESULTS.clear()


@component
def node_prerequisite_check(state: AgentState) -> AgentState:
    """
    Giai đoạn 0.5: Kiểm tra tính tuần tự tri thức (Prerequisite Guard)
    Phân tích toàn bộ curriculum, xây dựng dependency graph và phát hiện
    vi phạm tiên quyết trước khi tốn bất kỳ token nào sinh nội dung.
    BLOCKER violations → dừng các lesson của buổi giữ vi phạm và yêu cầu sửa PM; buổi khác vẫn chạy.
    Vi phạm không gắn được với buổi nào thì mọi lesson dừng.
    """
    import json
    import os

    # Chỉ chạy khi được yêu cầu hoặc ở lần đầu tiên của session
    if state.get("prerequisite_checked"):
        return state

    # Cả môn, không phải cửa sổ ba buổi `full_curriculum`: kiến thức dạy ở buổi xa hơn sẽ bị coi là thiếu và chặn nhầm.
    curriculum_str = state.get("course_curriculum") or state.get("full_curriculum", "[]")
    try:
        sessions = json.loads(curriculum_str)
    except Exception:
        sessions = []

    if not sessions:
        return state

    from core.state import require_tech_stack
    tech_stack = require_tech_stack(state, "node_prerequisite_check")
    course_dir_name = state.get("course_dir_name", "Unknown_Course")
    course_dir = os.path.join("output", course_dir_name)
    if state.get("lesson_dir"):
        unit_dir = Path(state["lesson_dir"])
        course_dir = str(unit_dir.parents[1] if state.get("lesson_id") else unit_dir.parent)
    report_path = os.path.join(course_dir, "prerequisite_report.md")

    from agents.prerequisite_guard_agent import run_prerequisite_check_for_pm
    cache_key = (course_dir_name, tech_stack, curriculum_str)
    with _PREREQUISITE_LOCK:
        if cache_key not in _PREREQUISITE_RESULTS:
            _PREREQUISITE_RESULTS[cache_key] = run_prerequisite_check_for_pm(
                sessions=sessions,
                tech_stack=tech_stack,
                output_report_path=report_path,
            )
            is_valid, prereq_result = _PREREQUISITE_RESULTS[cache_key]
            if not is_valid and prereq_result.get("blocked_sessions") and not prereq_result.get("unassigned_blockers"):
                print(f"  [Tiên quyết] Vi phạm BLOCKER ở {', '.join(prereq_result['blocked_sessions'])}: "
                      f"lesson của các buổi này bị dừng. Báo cáo: {report_path}")
        is_valid, prereq_result = _PREREQUISITE_RESULTS[cache_key]

    # Lưu dependency graph vào state để Obsidian Linker dùng sau
    state["prerequisite_data"] = prereq_result

    session_id = state.get("session_id", "")
    blocked = prereq_result.get("blocked_sessions") or []
    stops_all = bool(prereq_result.get("unassigned_blockers")) or not blocked
    if not is_valid and (stops_all or session_id in blocked):
        blocker_count = prereq_result.get("stats", {}).get("blocker_count", 0)
        where = "" if stops_all else f"{session_id}: "
        raise PrerequisiteBlockedError(
            f"\n[PM CHƯA ĐẠT CHUẨN TUẦN TỰ] {where}PrerequisiteGuardAgent phát hiện {blocker_count} vi phạm BLOCKER trong cả môn.\n"
            f"Báo cáo chi tiết: {report_path}\n"
            f"Vui lòng sửa PM để đảm bảo tính tuần tự tri thức trước khi biên dịch học liệu!",
            reason=f"PM chưa đạt chuẩn tuần tự kiến thức, xem {report_path}",
        )

    state["prerequisite_checked"] = True
    return state

def ensure_dynamic_scope_calculated(state: AgentState) -> AgentState:
    """Dynamically computes allowed_scope and forbidden_scope sets from syllabus tree and attaches to state."""
    if not state or not isinstance(state, dict):
        return state

    # CLI đã tính phạm vi trên TOÀN KHÓA. `full_curriculum` trong state chỉ là cửa sổ
    # 3 session (để tránh tràn context) nên tính lại từ nó sẽ làm mất mọi khái niệm của
    # các buổi sau buổi kế tiếp khỏi danh sách cấm, và ghi đè kết quả đúng.
    if state.get("scope_source") == "full_course":
        ssot = state.setdefault("core_ssot", {})
        if isinstance(ssot, dict):
            ssot["allowed_scope"] = ", ".join(map(str, state.get("allowed_scope") or []))
            ssot["forbidden_scope"] = ", ".join(map(str, state.get("forbidden_scope") or []))
        return state

    full_curriculum_str = state.get("full_curriculum", "")
    if full_curriculum_str:
        try:
            import json
            from core.scope_calculator import calculate_lesson_scope_contract
            sessions = json.loads(full_curriculum_str) if isinstance(full_curriculum_str, str) else full_curriculum_str
            syllabus_data = {"sessions": sessions}
            
            s_idx = 0
            l_idx = 0
            session_id_curr = state.get("session_id", "")
            lesson_id_curr = state.get("lesson_id", "")
            
            for i, s in enumerate(sessions):
                if s.get("session_id") == session_id_curr:
                    s_idx = i
                    for j, l in enumerate(s.get("lessons", [])):
                        if l.get("lesson_id") == lesson_id_curr or l.get("title") == lesson_id_curr or l.get("lesson_title") == lesson_id_curr:
                            l_idx = j
                            break
                    break
                    
            allowed, forbidden = calculate_lesson_scope_contract(syllabus_data, s_idx, l_idx)
            state["allowed_scope"] = list(allowed)
            state["forbidden_scope"] = list(forbidden)
            
            ssot = state.setdefault("core_ssot", {})
            if isinstance(ssot, dict):
                ssot["allowed_scope"] = ", ".join(allowed)
                ssot["forbidden_scope"] = ", ".join(forbidden)
        except Exception as e:
            print(f"  [Scope Calculator Warning] Failed to compute dynamic scope bounds: {e}")
    return state

@component
def node_init_objectives(state: AgentState) -> AgentState:
    """Giai đoạn 1: ID Agent thiết lập chuẩn đầu ra dựa trên PM (Có vòng lặp phản biện sư phạm)"""
    state = ensure_dynamic_scope_calculated(state)
    approved = False
    for attempt in range(3):
        # Allow recovery if already approved in a previous execution
        if is_approved(state.get("artifacts_status", {}).get("objectives")) and not state.get("force_rebuild", False):
            approved = True
            break
            
        from core.state import require_tech_stack
        tech_stack = require_tech_stack(state, "node_init_objectives")
        previous_feedback = state.get("review_logs", [-1])[-1]["feedback"] if state.get("review_logs") and state["review_logs"][-1]["source"] == "Objective_Reviewer" else ""
        state["learning_outcomes"] = objective_architect_agent(state["pm_input"], tech_stack, previous_feedback)
        
        review = objective_reviewer_agent(state["learning_outcomes"], state["pm_input"], tech_stack)
        
        if review["status"] == "APPROVED":
            state.setdefault("artifacts_status", {})["objectives"] = ArtifactStatus.APPROVED
            save_state_checkpoint(state)
            approved = True
            break
        else:
            state.setdefault("review_logs", []).append({"source": "Objective_Reviewer", "feedback": review["feedback"]})
            save_state_checkpoint(state)
            
    if not approved:
        last_fb = state['review_logs'][-1]['feedback'] if state.get('review_logs') else 'Không có phản hồi.'
        raise ValueError(
            f"❌ [LỖI SƯ PHẠM NGHIÊM TRỌNG] Chuẩn đầu ra (Learning Outcomes) bị Reviewer từ chối sau 3 lần thử tại {state.get('session_id', 'Session')} - {state.get('lesson_id', 'Lesson')}.\n"
            f"Chi tiết phản hồi: {last_fb}\n"
            f"Pipeline bị dừng theo quy tắc kiểm định nghiêm ngặt (Strict Reviewer Enforcement)."
        )
    return state

@component
def node_allocate_schedule(state: AgentState) -> AgentState:
    """Giai đoạn 2: Lập lịch và bóc tách cấu trúc thời gian của Session"""
    from core.state import require_tech_stack
    state["program_structure"] = scheduler_agent(state["learning_outcomes"], state["time_reference"], require_tech_stack(state, "node_allocate_schedule"))
    save_state_checkpoint(state)
    return state

@component
def node_lock_ssot(state: AgentState) -> AgentState:
    """Giai đoạn 3: Khóa dữ liệu gốc (SSOT) và ghi vào Persistence"""
    from core.state import require_tech_stack
    kb = knowledge_base_agent(state["program_structure"], require_tech_stack(state, "node_lock_ssot"))
    
    # Merge existing core_ssot with kb
    ssot = state.setdefault("core_ssot", {})
    pm_title = ssot.get("session_title")
    ssot.update(kb)
    if pm_title:  # tên lesson theo PM, không lấy tên model viết lại qua các lượt gọi trước
        ssot["session_title"] = pm_title
    save_state_checkpoint(state)
    
    print(f"\n[SUCCESS] Đã thiết lập xong Lịch trình và Bản đồ Tri thức Gốc (SSOT)")
    return state

def skip_if_locked(state: AgentState, artifact: str) -> bool:
    """
    Tài nguyên đã được giảng viên duyệt (--approve) thì KHÔNG sinh lại: vừa tốn chi phí vừa
    có nguy cơ ghi đè bản đã duyệt/chỉnh tay. `--force` là lối thoát có chủ đích.
    """
    from core.approvals import is_state_artifact_locked

    if is_state_artifact_locked(state, artifact):
        print(f"  [Approval Lock] '{artifact}' đã được giảng viên duyệt, bỏ qua sinh lại (dùng --force để sinh lại).")
        state.setdefault("artifacts_status", {})[artifact] = ArtifactStatus.APPROVED
        return True
    if artifact in (state.get("kept_parts") or []):
        print(f"  [Giữ bản cũ] '{artifact}': {KEPT_NOTE} (dùng --force để sinh lại).")
        if not is_approved(state.setdefault("artifacts_status", {}).get(artifact)):  # đã duyệt ở lượt trước thì vẫn là đã duyệt
            state["artifacts_status"][artifact] = ArtifactStatus.KEPT
        return True
    return False


# Nội dung trong state của từng phần; các nhánh chạy song song chỉ được ghi phần của chính mình.
PART_CONTENT = {"html": ("html_content",), "quiz": ("quiz_json",), "reading_questions": ("reading_questions_markdown", "reading_questions_json"),
                 "video_script": ("video_script_markdown",)}


def _write_part(state: AgentState, part: str) -> Dict[str, str]:
    """Ghi riêng `part`. Nhánh câu hỏi bài đọc còn mang bộ quiz của lượt trước: ghi cả state thì đè lên bộ mà nhánh quiz vừa sinh."""
    others = {key for other, keys in PART_CONTENT.items() if other != part for key in keys}
    view = {key: value for key, value in state.items() if key not in others}
    written = write_state_artifacts_to_disk(view) or {}
    if "written_hashes" in view:
        state["written_hashes"] = view["written_hashes"]
    return written


def _review_reading_on_disk(state: AgentState) -> bool:
    """Kiểm bài đọc đang có trên đĩa (đã nạp vào state) và ghi trạng thái; False kèm phản hồi khi chưa đạt."""
    review = html_ux_reviewer(state)
    if review["status"] != "APPROVED":
        state.setdefault("review_logs", []).append({
            "source": "UX_Reviewer",
            "feedback": f"Bản trên đĩa chưa đạt chuẩn: {review['feedback']}"
        })
        set_retry_feedback(state, "html", review["feedback"])
        save_state_checkpoint(state)
        return False
    # Bản trên đĩa có thể do người chỉnh tay nên KHÔNG tự sinh lại đè lên; nhưng
    # vi phạm phạm vi vẫn phải hiện ra thay vì được duyệt âm thầm.
    disk_audit = audit_artifact_scope(state.get("html_content", ""), state, "html")
    if disk_audit.is_clean:
        state["artifacts_status"]["html"] = ArtifactStatus.APPROVED
    else:
        record_scope_audit(state, disk_audit)
        state["artifacts_status"]["html"] = STATUS_SCOPE_WARNING
    save_state_checkpoint(state)
    return True


def review_edited_part(state: AgentState, part: str) -> bool:
    """
    Phần có thể đã sửa tay (core/draft_guard.py): chỉ kiểm lại bản trên đĩa, không sinh và không ghi đè. Đạt thì được duyệt;
    chưa đạt thì chờ người duyệt. False khi `part` không thuộc diện này.
    """
    reason = (state.get("edited_parts") or {}).get(part)
    if not reason:
        return False
    statuses = state.setdefault("artifacts_status", {})
    if is_approved(statuses.get(part)):
        return True  # đã duyệt ở lượt trước và không có dấu hiệu đổi từ đó
    if part == "html":
        problems = [] if _review_reading_on_disk(state) else [state["review_logs"][-1]["feedback"]]
    else:
        problems = _edited_quiz_problems(state) if part == "quiz" else _edited_questions_problems(state)
        statuses[part] = ArtifactStatus.PENDING_HUMAN_REVIEW if problems else ArtifactStatus.APPROVED
    if problems:
        statuses[part] = ArtifactStatus.PENDING_HUMAN_REVIEW
        if part != "html":
            state.setdefault("review_logs", []).append({"source": "Edited_Draft_Review", "feedback": "; ".join(problems)})
        print(f"  [Giữ bản trên đĩa] {state.get('session_id', '')} {state.get('lesson_id', '')} '{part}' {reason}: chưa đạt kiểm duyệt, "
              f"giữ nguyên và chờ duyệt tay (dùng --force để sinh lại). Lý do: {problems[0][:300]}")
    else:
        print(f"  [Giữ bản trên đĩa] {state.get('session_id', '')} {state.get('lesson_id', '')} '{part}' {reason}: kiểm lại đạt, giữ nguyên.")
    if part == "html":
        _write_part(state, part)  # bản sửa không bị ghi lại; chỉ reading.md theo kịp khi bài đọc đạt
    save_state_checkpoint(state)
    return True


def _edited_quiz_problems(state: AgentState) -> list:
    """Lỗi của bộ quiz đã sửa trên đĩa: cổng quiz_lesson trước, rồi người phản biện đọc đúng tệp đã sửa."""
    from agents.creator_agents import get_lesson_dir
    from core.draft_guard import edited_files, edited_quiz_questions, part_files
    from core.harness.gates.quiz import check_quiz_lesson
    from core.harness.options import VerifyOptions
    from core.harness.quiz_rules import needs_review_path
    from core.quiz_excel import sync_lesson_quiz_marker

    unit_dir = get_lesson_dir(state)
    files = part_files(unit_dir, "quiz")
    xlsx = next((p for p in files.values() if p.suffix == ".xlsx"), None)
    problems = []
    if state.get("lesson_id"):  # quiz của buổi thực hành chưa có cổng
        folder = next(iter(files.values())).parent
        marker = needs_review_path(xlsx).name if xlsx else ""
        problems = [f.message for f in check_quiz_lesson(folder, VerifyOptions()).findings
                    if f.severity == "error" and not (marker and marker in f.message)]
    if not problems:
        changed = edited_files(unit_dir, "quiz", (state.get("written_hashes") or {}).get("quiz"), str(state.get("technology_stack") or ""))
        questions = edited_quiz_questions(unit_dir, changed or list(files))
        review = sandbox_testing_agent({**state, "quiz_json": questions})
        problems = [] if review["status"] == "APPROVED" else [review["feedback"]]
    if xlsx:
        sync_lesson_quiz_marker(xlsx, problems)
    return problems


def _edited_questions_problems(state: AgentState) -> list:
    """Lỗi của câu hỏi bài đọc đã sửa trên đĩa, theo đúng cổng reading_questions."""
    from agents.creator_agents import get_lesson_dir
    from agents.creators.reading_questions_creator import sync_needs_review_marker
    from core.draft_guard import part_files
    from core.harness.gates.reading_questions import check_reading_questions
    from core.harness.options import VerifyOptions

    path = next(iter(part_files(get_lesson_dir(state), "reading_questions").values()))
    problems = [f.message for f in check_reading_questions(path, VerifyOptions()).findings if f.severity == "error"]
    sync_needs_review_marker(state, problems)
    return problems


def skip_unrequested(state: AgentState, part: str) -> None:
    """
    Phần không được yêu cầu: bỏ qua, nhưng phần dở của lượt trước (`unfinished_parts`, hoặc còn hỏng hay chờ duyệt) không được
    biến mất khỏi báo cáo, và phần giai đoạn 1 đã đạt vẫn là đã đạt để lượt sau không phải kiểm lại.
    """
    status = state.setdefault("artifacts_status", {}).get(part)
    if part in (state.get("unfinished_parts") or []) or is_failed(status) or needs_human_review(status):
        return
    if part != "video_script" and is_approved(status):
        return
    state["artifacts_status"][part] = ArtifactStatus.SKIPPED


@component
def pipeline_html_production(state: AgentState) -> AgentState:
    """Vòng lặp phản biện (Critique Loop) tự động cho bài đọc HTML"""
    if "requested_parts" in state and "html" not in state["requested_parts"]:
        skip_unrequested(state, "html")
        return state
    if skip_if_locked(state, "html") or review_edited_part(state, "html"):
        return state
    approved = False
    scope_audit = None
    for attempt in range(3):
        # Chỉ khôi phục từ lần chạy trước ở vòng ĐẦU TIÊN. Ở các vòng sau, bản vừa sinh
        # chưa được ai duyệt (hoặc đã bị từ chối) nên không được coi là "đã duyệt".
        if attempt == 0 and is_approved(state.get("artifacts_status", {}).get("html")) and not state.get("force_rebuild", False):
            approved = True
            break
            
        # Nếu đây là lần đầu chạy và đã nạp sẵn html_content từ đĩa (qua sync)
        # thì ưu tiên kiểm định trực tiếp nội dung trên đĩa trước
        if attempt == 0 and not state.get("force_rebuild", False) and not is_placeholder_html(state.get("html_content") or ""):
            print("  [HTML_Production] Phát hiện nội dung bài đọc từ đĩa. Đang kiểm định trực tiếp...")
            if _review_reading_on_disk(state):
                approved = True
                break
            # Tiếp tục vòng lặp để AI sinh/sửa đổi tự động
            continue

        state = html_writer_agent(state)
        # Ghi đĩa bản nháp HTML lập tức kể cả khi lỗi để người dùng sửa đổi/theo dõi; băm của nó vào điểm lưu ngay,
        # nếu không lượt chạy bị ngắt giữa chừng để lại bản nháp mà lượt sau tưởng là có người sửa.
        _write_part(state, "html")
        save_state_checkpoint(state)

        review = html_ux_reviewer(state)
        if review["status"] == "APPROVED":
            # Đạt chuẩn trình bày vẫn chưa đủ: bài đọc còn phải nằm đúng phạm vi kiến
            # thức đã dạy và đúng bối cảnh nghiệp vụ của session. Trước đây phần kiểm
            # định này chỉ in cảnh báo rồi vẫn xuất bản như thường.
            audit = audit_artifact_scope(state.get("html_content", ""), state, "html")
            if audit.is_clean:
                state["artifacts_status"]["html"] = ArtifactStatus.APPROVED
                clear_retry_feedback(state, "html")
                save_state_checkpoint(state)
                approved = True
                break

            record_scope_audit(state, audit)
            scope_audit = audit
            set_retry_feedback(state, "html", audit.as_feedback())
            save_state_checkpoint(state)
        else:
            state.setdefault("review_logs", []).append({"source": "UX_Reviewer", "feedback": review["feedback"]})
            set_retry_feedback(state, "html", review["feedback"])
            save_state_checkpoint(state)

    # Ghi đĩa bản nháp HTML lập tức kể cả khi lỗi để người dùng sửa đổi
    _write_part(state, "html")

    if not approved:
        # Phân biệt 2 loại hỏng: sai phạm vi kiến thức (nội dung sai về sư phạm) khác
        # với chưa đạt chuẩn trình bày. Gộp chung một nhãn sẽ giấu mất loại nghiêm trọng hơn.
        if scope_audit is not None and not scope_audit.is_clean:
            print(
                f"\n[CẢNH BÁO PHẠM VI] Bài đọc ở {state.get('session_id', 'Session')} - {state.get('lesson_id', 'Lesson')} "
                f"vẫn vi phạm phạm vi kiến thức sau {3} lần sinh lại.\n"
                f"Chi tiết: {scope_audit.as_feedback()}\n"
                f"Hệ thống xuất bản bản tốt nhất và đánh dấu CẦN NGƯỜI RÀ LẠI."
            )
            state["artifacts_status"]["html"] = STATUS_SCOPE_WARNING
        else:
            print(
                f"\n[CẢNH BÁO TỪ PM] Bài đọc HTML (reading.html) chưa đạt chuẩn kiểm duyệt ở {state.get('session_id', 'Session')} - {state.get('lesson_id', 'Lesson')}.\n"
                f"Phản hồi cuối: {state['review_logs'][-1]['feedback'] if state.get('review_logs') else 'Không có phản hồi.'}\n"
                f"Bài đọc CHƯA ĐẠT sau {3} lần sinh lại: bản trên đĩa là bản nháp CẦN DUYỆT TAY, không phải bản đã duyệt "
                f"(trạng thái {ArtifactStatus.PENDING_HUMAN_REVIEW.value}; báo cáo cuối lượt chạy sẽ liệt kê lại)."
            )
            state["artifacts_status"]["html"] = ArtifactStatus.PENDING_HUMAN_REVIEW
        save_state_checkpoint(state)
    return state



def resolve_session_kind(state: AgentState) -> SessionType:
    """
    Xác định loại buổi học của state hiện tại.

    Ưu tiên trường `session_kind` do CLI khai báo sẵn từ PM. Chỉ khi thiếu mới suy
    ra từ TÊN buổi — tuyệt đối không suy ra từ số thứ tự buổi.

    Bản trước nhận diện buổi định hướng bằng chuỗi "SESSION 01" trong mã buổi, tức
    coi MỌI môn học đều có buổi định hướng ở buổi đầu. Phần lớn môn không như vậy:
    chúng vào thẳng kiến thức ngay buổi 1, và toàn bộ quiz, bài thực hành, câu hỏi
    đọc hiểu của buổi đó bị bỏ qua trong im lặng. Ngược lại, môn nào đặt buổi định
    hướng ở vị trí khác thì không bao giờ được nhận ra.
    """
    declared = str(state.get("session_kind", "")).strip()
    if declared:
        try:
            return SessionType(declared.upper())
        except ValueError:
            pass

    core_ssot = state.get("core_ssot", {}) if isinstance(state.get("core_ssot"), dict) else {}
    return detect_session_type(
        {
            "session_title": core_ssot.get("session_title", ""),
            "session_type": state.get("lesson_type", ""),
        }
    )


def skip_part_for_session_kind(state: AgentState, part: str) -> bool:
    """
    Phần học liệu `part` có bị loại khỏi loại buổi này không; nếu có thì ghi luôn
    trạng thái bỏ qua kèm LÝ DO vào state.

    Trước đây mỗi pipeline tự lặp lại cùng một khối if-else, mỗi nơi một bản sao;
    thêm một loại tài nguyên là phải nhớ sửa đủ bốn chỗ.
    """
    kind = resolve_session_kind(state)
    if is_part_allowed(kind, part):
        return False

    print(f"  [{kind.value}] Bỏ qua '{part}': không thuộc bộ tài nguyên của loại buổi này.")
    state.setdefault("artifacts_status", {})[part] = skipped(f"{kind.value} session")
    return True


@component
def pipeline_quiz_production(state: AgentState) -> AgentState:
    """Vòng lặp phản biện cơ chế Sandbox cho cấu phần Quiz & Lab bài tập"""
    if skip_part_for_session_kind(state, "quiz"):
        return state

    if "requested_parts" in state and "quiz" not in state["requested_parts"]:
        skip_unrequested(state, "quiz")
        return state
    if skip_if_locked(state, "quiz") or review_edited_part(state, "quiz"):
        return state
    approved = False
    for attempt in range(3):
        # Chỉ khôi phục từ lần chạy trước ở vòng đầu tiên (xem pipeline_html_production).
        if attempt == 0 and is_approved(state.get("artifacts_status", {}).get("quiz")):
            approved = True
            break
        try:
            state = quiz_agent(state)
        except GenerationError as err:
            # Mô hình không trả đủ 5 câu hợp lệ: KHÔNG ghi quiz mẫu chung. Ghi nhận lỗi
            # và để vòng sau sinh lại kèm phản hồi.
            state.setdefault("review_logs", []).append({"source": "Quiz_Agent", "feedback": str(err)})
            set_retry_feedback(state, "quiz", str(err))
            save_state_checkpoint(state)
            continue
        _write_part(state, "quiz")
        save_state_checkpoint(state)
        review = sandbox_testing_agent(state)
        if review["status"] == "APPROVED":
            state.setdefault("artifacts_status", {})["quiz"] = ArtifactStatus.APPROVED
            clear_retry_feedback(state, "quiz")
            save_state_checkpoint(state)
            approved = True
            break
        else:
            state.setdefault("review_logs", []).append({"source": "Sandbox_Agent", "feedback": review["feedback"]})
            set_retry_feedback(state, "quiz", review["feedback"])
            save_state_checkpoint(state)
    if not approved and not state.get("quiz_json"):
        # Không có bản quiz hợp lệ nào sau mọi lần thử: đánh dấu hỏng thay vì "duyệt kèm cảnh báo".
        state.setdefault("artifacts_status", {})["quiz"] = ArtifactStatus.FAILED
        save_state_checkpoint(state)
        return state
    if not approved:
        print(
            f"\n[CẢNH BÁO TỪ PM] Đáp án Quiz/Code Sandbox chưa hoàn toàn phù hợp ở {state.get('session_id', 'Session')} - {state.get('lesson_id', 'Lesson')}.\n"
            f"Phản hồi phản biện: {state['review_logs'][-1]['feedback'] if state.get('review_logs') else 'Không có phản hồi.'}\n"
            f"Quiz CHƯA ĐẠT sau 3 lần sinh lại: bản trên đĩa là bản nháp CẦN DUYỆT TAY "
            f"(trạng thái {ArtifactStatus.PENDING_HUMAN_REVIEW.value}; báo cáo cuối lượt chạy sẽ liệt kê lại)."
        )
        state.setdefault("artifacts_status", {})["quiz"] = ArtifactStatus.PENDING_HUMAN_REVIEW
        save_state_checkpoint(state)
    written = _write_part(state, "quiz")
    if str(written.get("quiz", "")).endswith(".xlsx"):
        from core.quiz_excel import sync_lesson_quiz_marker

        sync_lesson_quiz_marker(Path(written["quiz"]), [] if approved else [state["review_logs"][-1]["feedback"]])
    return state

@component
def pipeline_reading_questions_production(state: AgentState) -> AgentState:
    """Trích xuất câu hỏi bài đọc (reading questions) ra file JSON riêng biệt"""
    if skip_part_for_session_kind(state, "reading_questions"):
        return state

    requested = state.get("requested_parts", ["all"])
    if "reading_questions" not in requested and "all" not in requested and "html" not in requested and "quiz" not in requested:
        skip_unrequested(state, "reading_questions")
        return state
    
    if skip_if_locked(state, "reading_questions") or review_edited_part(state, "reading_questions"):
        return state

    # Import inside function to avoid circular imports
    from agents.creator_agents import reading_questions_creator_agent
    try:
        state = reading_questions_creator_agent(state)
    except Exception as err:
        # Bộ sinh câu hỏi bài đọc không còn dự phòng cứng: lỗi phải hiện ra, không được ghi nhận là đã duyệt.
        print(f"  [Reading Questions] Không sinh được câu hỏi bài đọc: {err}")
        state.setdefault("artifacts_status", {})["reading_questions"] = ArtifactStatus.FAILED
        return state
    # Hết lượt thử mà câu hỏi vẫn vi phạm cổng: giữ bản nháp nhưng chờ người duyệt, không ghi nhận đã duyệt.
    needs_review = state.get("reading_questions_needs_review")
    state.setdefault("artifacts_status", {})["reading_questions"] = (
        ArtifactStatus.PENDING_HUMAN_REVIEW if needs_review else ArtifactStatus.APPROVED
    )
    _write_part(state, "reading_questions")
    save_state_checkpoint(state)
    return state


def _video_feedback(issues: list) -> str:
    return chr(10).join(f"- {issue}" for issue in issues)


def _video_warning(state: AgentState, issues: list) -> str:
    where = f"{state.get('session_id', 'Session')} - {state.get('lesson_id', 'Lesson')}"
    return (
        chr(10) + f"[CẢNH BÁO] Kịch bản video ở {where} chưa đạt sau 3 lần sinh:" + chr(10)
        + _video_feedback(issues) + chr(10)
        + f"Bản nháp được ghi ra đĩa nhưng trạng thái là {ArtifactStatus.PENDING_HUMAN_REVIEW.value}: CẦN DUYỆT TAY."
    )


@component
def pipeline_video_script_production(state: AgentState) -> AgentState:
    """Soạn kịch bản quay video (video script) cấp Lesson ra file Markdown riêng biệt"""
    if skip_part_for_session_kind(state, "video_script"):
        return state

    requested = state.get("requested_parts", ["all"])
    if "video_script" not in requested and "video" not in requested and "all" not in requested:
        skip_unrequested(state, "video_script")
        return state

    if skip_if_locked(state, "video_script"):
        return state

    # Import inside function to avoid circular imports
    from agents.creator_agents import video_script_creator_agent
    from core.state import require_tech_stack
    from core.validators.video_script_validator import validate_video_script

    # Sinh -> kiểm (khung 3 phần, câu mở/kết, thời lượng, từ cấm, chuẩn mã) -> trả lỗi cụ thể cho model,
    # tối đa 3 lần. Hết lượt vẫn lỗi thì KHÔNG duyệt: bản nháp nằm trên đĩa, trạng thái cần duyệt tay.
    tech_stack = require_tech_stack(state, "pipeline_video_script_production")
    issues: list = []
    generated = False
    for attempt in range(3):
        try:
            state = video_script_creator_agent(state)
        except GenerationError as err:
            state.setdefault("review_logs", []).append({"source": "Video_Script_Agent", "feedback": str(err)})
            set_retry_feedback(state, "video_script", str(err))
            continue
        generated = True
        issues = validate_video_script(state.get("video_script_markdown", ""), tech_stack)
        if not issues:
            state.setdefault("artifacts_status", {})["video_script"] = ArtifactStatus.APPROVED
            clear_retry_feedback(state, "video_script")
            break
        feedback = _video_feedback(issues)
        state.setdefault("review_logs", []).append({"source": "Video_Script_Validator", "feedback": feedback})
        set_retry_feedback(state, "video_script", feedback)
        if attempt < 2:
            print(f"  [Video Script] Chưa đạt ({len(issues)} lỗi) - đang sinh lại kịch bản video...")
    else:
        if generated:
            print(_video_warning(state, issues))
            state.setdefault("artifacts_status", {})["video_script"] = ArtifactStatus.PENDING_HUMAN_REVIEW
        else:
            state.setdefault("artifacts_status", {})["video_script"] = ArtifactStatus.FAILED
    _write_part(state, "video_script")
    save_state_checkpoint(state)
    return state


@component
def session_compiler_node(state: AgentState) -> AgentState:
    """Node 7: Tiến hành thu gom dữ liệu, biên dịch bài đọc và xuất tệp câu hỏi JSON sạch ra ổ đĩa tại thư mục dist/"""
    state = session_compiler_agent(state)
    
    import os
    import json
    
    # Create dist folder
    os.makedirs("dist", exist_ok=True)
    
    # Write reading.html
    html_content = state.get("html_content", "")
    if html_content:
        with open(os.path.join("dist", "reading.html"), "w", encoding="utf-8") as f:
            f.write(html_content)
            
    # Write quiz.json
    quiz_data = state.get("quiz_json", {})
    if quiz_data:
        with open(os.path.join("dist", "quiz.json"), "w", encoding="utf-8") as f:
            json.dump(quiz_data, f, ensure_ascii=False, indent=2)
            
    save_state_checkpoint(state)
    return state

@component
def lessons_learned_refiner(state: AgentState) -> AgentState:
    """
    Giai đoạn cuối: Đúc rút kinh nghiệm từ review_logs.
    - Gọi knowledge_memory_agent (SQLite-backed, phân loại có cấu trúc)
    - Vẫn gọi lessons_learned_agent (Markdown SKILL.md) để tương thích ngược
    """
    # Kho tri thức có cấu trúc mới (SQLite)
    state = knowledge_memory_agent(state)
    # Kho tri thức cũ (Markdown) — tương thích ngược với loader cũ
    state = lessons_learned_agent(state)
    save_state_checkpoint(state)
    return state


@component
def node_generate_master_content(state: AgentState) -> AgentState:
    """Giai đoạn 3.5: Sinh Master Content tuần tự trước khi rẽ nhánh đa luồng để tránh lỗi Rate Limit và Cache Miss"""
    from agents.creator_agents import get_lesson_content, get_lesson_dir
    
    session_id = state.get("session_id", "Session 01")
    lesson_id = state.get("lesson_id", "")
    core_ssot = state.get("core_ssot", {})
    lesson_title = core_ssot.get("session_title", "Course Session")
    lesson_details = core_ssot.get("lesson_details", "")
    expected_output = core_ssot.get("expected_output", "")
    
    # Đồng bộ hóa Bài đọc HTML từ đĩa (nếu có và không rỗng)
    try:
        lesson_dir = get_lesson_dir(state)
        html_path = reading_path(lesson_dir)
        # Bài đọc được giữ: các phần còn thiếu phải bám đúng bản trên đĩa, không điều kiện gì thêm.
        kept = "html" in (state.get("kept_parts") or [])
        if kept:
            html_path = to_long_path(html_path)
        # --force chỉ bỏ bản trên đĩa khi bài đọc cũng được sinh lại; sinh lại riêng quiz/câu hỏi thì phải bám bài đọc đã có.
        parts = state.get("requested_parts") or ["all"]
        reading_kept = "all" not in parts and "html" not in parts
        if kept or "html" in (state.get("edited_parts") or {}) or ((not state.get("force_rebuild", False) or reading_kept) and html_path.exists() and html_path.stat().st_size > 300):
            disk_html = read_text(html_path) or ""
            if not is_placeholder_html(disk_html):
                # Chỉ nạp nếu nội dung trong state trống hoặc khác với đĩa
                if not state.get("html_content") or state["html_content"] != disk_html:
                    print(f"  [Sync] Tự động nạp file reading.html từ đĩa: {html_path} ({len(disk_html)} ký tự)")
                    state["html_content"] = disk_html
                    # Đặt lại status của html thành Pending nếu nó chưa được duyệt Approved trong state cũ
                    # (bài đọc còn dở mà lượt này không yêu cầu thì giữ nguyên trạng thái đã biết).
                    if not is_approved(state.get("artifacts_status", {}).get("html")) and "html" not in (state.get("unfinished_parts") or []):
                        state.setdefault("artifacts_status", {})["html"] = ArtifactStatus.PENDING
    except Exception as e:
        print(f"  [Sync Warning] Lỗi khi nạp bài đọc từ đĩa: {e}")

    # Tự động nạp kinh nghiệm (Lessons Learned) từ Knowledge Memory Agent vào Prompt
    try:
        from agents.knowledge_memory_agent import get_relevant_memories_for_creator
        from core.state import require_tech_stack
        current_stack = require_tech_stack(state, "node_generate_master_content")
        memories_context = get_relevant_memories_for_creator(
            tech_stack=current_stack,
            scope="all",
            query=lesson_title,
            limit=3
        )
        if memories_context:
            state["lessons_learned_prompt"] = memories_context
            print(f"  [Memory Engine] Đã nạp tri thức kinh nghiệm quá khứ cho {lesson_title}")
    except Exception as e:
        print(f"  [Memory Warning] Lỗi nạp memory kinh nghiệm: {e}")
    
    # Call get_lesson_content to trigger LLM and populate state["master_content"]
    # It handles its own caching if already generated.
    try:
        get_lesson_content(
            session_id=session_id,
            lesson_id=lesson_id,
            lesson_title=lesson_title,
            lesson_details=lesson_details,
            expected_output=expected_output,
            attempt_num=1,
            core_ssot=core_ssot,
            state=state
        )
    except GenerationError as err:
        # Chưa có master_content: các nhánh chỉ cần blueprint/bài đọc vẫn chạy được; nhánh nào
        # cần master_content sẽ tự thử lại và tự đánh dấu FAILED nếu vẫn không sinh được.
        print(f"  [Master Content] {err}")
        state.setdefault("review_logs", []).append({"source": "Master_Content", "feedback": str(err)})
    return state

@component
def node_generate_blueprint(state: AgentState) -> AgentState:
    """Giai đoạn 3.6: Sinh JSON Blueprint chứa kịch bản thống nhất trước khi chạy song song"""
    from agents.creator_agents import blueprint_creator_agent
    return blueprint_creator_agent(state)

@dataclass(frozen=True)
class DerivedPipeline:
    """
    Một nhánh sản xuất dẫn xuất chạy song song sau khi Blueprint đã sẵn sàng.

    `artifact_key` bắt buộc phải có: khi nhánh chết, đây là khoá dùng để đánh dấu
    trạng thái hỏng trong `artifacts_status`. Trước đây danh sách nhánh và ánh xạ
    tên-nhánh-sang-artifact nằm rời nhau nên không có gì bảo đảm chúng khớp; gộp
    vào một khai báo khiến việc thêm nhánh mới mà quên khai báo artifact là bất khả.
    """

    name: str
    artifact_key: str
    run: Any


DERIVED_PIPELINES: tuple = (
    DerivedPipeline("HTML", "html", pipeline_html_production),
    DerivedPipeline("Quiz", "quiz", pipeline_quiz_production),
    DerivedPipeline("ReadingQuestions", "reading_questions", pipeline_reading_questions_production),
    DerivedPipeline("VideoScript", "video_script", pipeline_video_script_production),
)


# Các nhánh PHỤ THUỘC vào bài đọc đã được duyệt (nội dung cuối cùng, không phải bản nháp
# hay blueprint): quiz phải hỏi đúng thứ bài đọc nói, câu hỏi bài đọc và kịch bản video
# phải bám đúng bài. Chạy cùng lúc với HTML thì chúng chỉ thấy bản cũ/rỗng và rơi về
# master_content - một bản nháp LLM độc lập, có thể khác domain và ví dụ.
DEPENDS_ON_READING: frozenset = frozenset({"Quiz", "ReadingQuestions", "VideoScript"})


def plan_pipeline_stages(branches) -> list:
    """Chia nhánh thành 2 giai đoạn: độc lập với bài đọc chạy trước, phụ thuộc chạy sau."""
    first = [b for b in branches if b.name not in DEPENDS_ON_READING]
    second = [b for b in branches if b.name in DEPENDS_ON_READING]
    return [stage for stage in (first, second) if stage]


def record_branch_failures(state: AgentState, failures: Dict[str, BaseException]) -> AgentState:
    """
    Ghi trạng thái hỏng của các nhánh sản xuất vào state.

    Hai việc, cố ý tách bạch:
      1. `artifacts_status[<artifact>] = FAILED` — để báo cáo cuối và dashboard rà
         soát nhìn thấy. "Hỏng vì exception" khác hẳn "bỏ qua có chủ đích" và khác
         "chưa chạy tới"; gộp cả ba vào một trạng thái là giấu lỗi.
      2. `review_logs` giữ traceback rút gọn — người sửa cần biết hỏng ở đâu, mà
         console thì cuộn mất sau vài phút chạy.
    """
    by_name = {b.name: b for b in DERIVED_PIPELINES}
    status_map = state.setdefault("artifacts_status", {})
    logs = state.setdefault("review_logs", [])

    for branch_name, error in failures.items():
        branch = by_name.get(branch_name)
        if branch is None:
            continue
        status_map[branch.artifact_key] = ArtifactStatus.FAILED
        logs.append(
            {
                "source": f"Parallel_Engine::{branch_name}",
                "feedback": (
                    f"Nhánh sản xuất {branch_name} ném ngoại lệ "
                    f"{type(error).__name__}: {error}"
                ),
            }
        )
    return state


@component
def node_parallel_derived_production(state: AgentState) -> AgentState:
    """
    Giai đoạn Parallel Derived Production:
    Cho phép 4 Creator Pipelines dẫn xuất (HTML Reading, Slide, Quiz, Lab, Questions)
    chạy song song sau khi Blueprint đã được sinh làm SSOT ngữ cảnh.
    """
    import copy
    import time
    import asyncio
    from concurrent.futures import ThreadPoolExecutor, as_completed
    
    print("\n[Parallel Engine] 🚀 Kích hoạt luồng sản xuất song song tất cả tài nguyên từ JSON Blueprint (HTML Reading, Quiz, Lab, ReadingQuestions, VideoScript)...")
    start_t = time.time()
    
    branch_results: Dict[str, AgentState] = {}
    failures: Dict[str, BaseException] = {}

    # Về việc copy.deepcopy(state) cho từng nhánh dưới đây — ĐỪNG "tối ưu" nó thành
    # shallow copy. Đã đo trên state kích thước thật (~1 MB, gồm bài đọc HTML và
    # master_content đầy đủ): 5 nhánh tốn 0,7 ms và 0,05 MB bộ nhớ đỉnh.
    #
    # Lý do rẻ đến vậy: deepcopy trả về CHÍNH đối tượng cũ cho các giá trị bất biến,
    # nên html_content, full_curriculum và mọi chuỗi lớn khác vốn đã được chia sẻ —
    # tức là hành vi copy-on-write đã có sẵn, không cần tự dựng lại. Thứ thực sự
    # được nhân bản chỉ là các container mutable (dict trạng thái, list nhật ký),
    # và đó đúng là thứ BẮT BUỘC phải tách riêng để hai nhánh không ghi đè nhau.
    #
    # Đổi sang shallow copy sẽ đánh đổi 0,7 ms lấy nguy cơ nhánh này ghi vào
    # artifacts_status của nhánh kia — đúng loại lỗi mà state reducer sinh ra để
    # ngăn. tests/test_parallel_branch_failures.py có test khoá bất biến này lại.
    def _run_pipelines_threaded(branches) -> Dict[str, AgentState]:
        """Chạy các nhánh song song bằng ThreadPool. Nhánh chết được ghi vào `failures`."""
        collected: Dict[str, AgentState] = {}
        futures_map = {}
        with ThreadPoolExecutor(max_workers=max(1, len(branches))) as executor:
            for branch in branches:
                futures_map[executor.submit(branch.run, copy.deepcopy(state))] = branch.name
            for future in as_completed(futures_map):
                name = futures_map[future]
                try:
                    collected[name] = future.result()
                    print(f"  ✓ [Parallel Engine] Nhánh dẫn xuất {name} hoàn tất.")
                except Exception as e:
                    failures[name] = e
                    print(f"  ❌ [Parallel Engine] Nhánh dẫn xuất {name} lỗi: {e}")
        return collected

    async def _run_async_pipeline(branches):
        async def _run_one(branch):
            # Bắt lỗi NGAY TRONG task để giữ lại tên nhánh. Nếu để asyncio.gather
            # trả exception thô (return_exceptions=True), đối tượng exception không
            # còn mang thông tin nhánh nào đã chết — đúng lỗi của bản trước.
            try:
                return branch.name, await asyncio.to_thread(branch.run, copy.deepcopy(state))
            except Exception as e:
                return branch.name, e

        return await asyncio.gather(*[_run_one(b) for b in branches])

    # Gom kết quả tất cả các nhánh rồi merge MỘT LẦN qua STATE_REDUCERS.
    # Trước đây mỗi nhánh được merge ngay khi xong bằng _merge_sub_state (copy tay
    # từng tên field) — vừa trùng lặp với reducer registry, vừa để lọt artifact.
    for branches in plan_pipeline_stages(DERIVED_PIPELINES):
        branch_results = {}
        stage_failures: Dict[str, BaseException] = {}
        print(f"  [Parallel Engine] Giai đoạn: {', '.join(b.name for b in branches)}")
        try:
            try:
                loop = asyncio.get_running_loop()
            except RuntimeError:
                loop = None

            if loop and loop.is_running():
                branch_results = _run_pipelines_threaded(branches)
            else:
                for name, outcome in asyncio.run(_run_async_pipeline(branches)):
                    if isinstance(outcome, BaseException):
                        stage_failures[name] = outcome
                        print(f"  ❌ [Parallel Engine] Nhánh dẫn xuất {name} lỗi: {outcome}")
                        continue
                    branch_results[name] = outcome
                    print(f"  ✓ [Parallel Engine] Nhánh dẫn xuất {name} hoàn tất.")
        except Exception as err:
            print(f"  ⚠️ [Parallel Engine Fallback] Async execution fallback to ThreadPool: {err}")
            stage_failures.clear()
            branch_results = _run_pipelines_threaded(branches)

        state = merge_branch_states(state, branch_results)
        failures.update(stage_failures)

    # Nhánh chết PHẢI để lại dấu vết trong trạng thái artifact. Trước đây lỗi chỉ
    # được print rồi trôi: artifact giữ nguyên trạng thái "Pending" từ lúc khởi tạo,
    # và báo cáo cuối cùng không phân biệt được "chưa làm" với "đã thử và hỏng".
    # Ghi SAU khi merge, nếu không reducer sẽ ghi đè bằng trạng thái của nhánh khác.
    if failures:
        record_branch_failures(state, failures)

    elapsed = time.time() - start_t
    if failures:
        print(
            f"[Parallel Engine] ⚠️ Hoàn tất trong {elapsed:.2f}s nhưng {len(failures)}/"
            f"{len(DERIVED_PIPELINES)} nhánh bị lỗi: {', '.join(sorted(failures))}. "
            f"Các tài nguyên này được đánh dấu {ArtifactStatus.FAILED} và cần xử lý lại.\n"
        )
    else:
        print(f"[Parallel Engine] ✅ Tất cả tài nguyên đã hoàn tất song song trong {elapsed:.2f}s!\n")

    save_state_checkpoint(state)
    return state


def compile_learning_content_workflow():
    workflow = Workflow()

    # Khai báo các Node trục dọc trong hệ thống Antigravity
    workflow.add_node("pm_review", node_pm_review)
    workflow.add_node("prerequisite_check", node_prerequisite_check)
    workflow.add_node("init_objectives", node_init_objectives)
    workflow.add_node("allocate_schedule", node_allocate_schedule)
    workflow.add_node("lock_ssot", node_lock_ssot)
    workflow.add_node("generate_master_content", node_generate_master_content)
    workflow.add_node("generate_blueprint", node_generate_blueprint)
    workflow.add_node("parallel_derived_production", node_parallel_derived_production)
    workflow.add_node("final_compiler_and_publish", session_compiler_node)
    workflow.add_node("lessons_learned_refiner", lessons_learned_refiner)

    # Thiết lập đồ thị liên kết (Edges)
    workflow.set_entry_point("pm_review")
    workflow.add_edge("pm_review", "prerequisite_check")
    workflow.add_edge("prerequisite_check", "init_objectives")
    workflow.add_edge("init_objectives", "allocate_schedule")
    workflow.add_edge("allocate_schedule", "lock_ssot")
    workflow.add_edge("lock_ssot", "generate_master_content")
    
    # generate_master_content -> generate_blueprint -> parallel_derived_production (5 nhánh song song)
    workflow.add_edge("generate_master_content", "generate_blueprint")
    workflow.add_edge("generate_blueprint", "parallel_derived_production")
    workflow.add_edge("parallel_derived_production", "final_compiler_and_publish")
    workflow.add_edge("final_compiler_and_publish", "lessons_learned_refiner")

    return workflow.compile()