"""
cli/curriculum_parser.py — Excel PM / Syllabus parsing and curriculum structure utilities.
"""

import re
from pathlib import Path
from datetime import datetime
import openpyxl

from core.course_layout import file_name, folder_name, lesson_path, session_path, to_long_path

def sanitize_folder_name(name: str) -> str:
    """Loại bỏ các ký tự không hợp lệ cho tên thư mục trên mọi hệ điều hành và an toàn cho URL."""
    name = name.replace("\n", " ").replace("\r", " ").replace("&", "va").replace("%", "").replace("^", "").replace("#", "")
    sanitized = re.sub(r'[\\/*?:"<>|]', "", name).strip()
    # Loại bỏ dấu gạch nối/dấu gạch thừa ở cuối (ví dụ "Session 01 -" -> "Session 01")
    sanitized = re.sub(r'[\s\-_]+$', '', sanitized).strip()
    # Thay thế nhiều khoảng trắng liên tiếp bằng một khoảng trắng duy nhất
    sanitized = re.sub(r'\s+', ' ', sanitized)
    # Giới hạn độ dài tối đa để tránh lỗi WinError 123 / MAX_PATH trên Windows
    if len(sanitized) > 120:
        sanitized = sanitized[:120].rstrip(" .-_")
    return sanitized

def session_dir_for(course_dir: Path, session: dict) -> Path:
    """Thư mục của buổi: giữ thư mục đang có, chưa có thì đặt theo `title_en` (không tạo)."""
    return to_long_path(session_path(course_dir, session["session_id"], session.get("title_en", "")))

def lesson_dir_for(session_dir: Path, lesson: dict) -> Path:
    """Thư mục của lesson, cùng quy tắc với session_dir_for."""
    return to_long_path(lesson_path(session_dir, lesson["lesson_id"], lesson.get("title_en", "")))

PTIT_DETAIL_SHEET = "Chương trình đào tạo chi tiết"

def pm_sheet_names(excel_path: str) -> tuple[list[str], str]:
    """(mọi sheet, sheet mà parse_all_sessions đọc khi không chỉ định); PM dạng JSON không có sheet."""
    if str(excel_path).endswith(".json"):
        return [], ""
    wb = openpyxl.load_workbook(excel_path, read_only=True)
    try:
        return list(wb.sheetnames), PTIT_DETAIL_SHEET if PTIT_DETAIL_SHEET in wb.sheetnames else wb.active.title
    finally:
        wb.close()

_LESSON_CELL_RE = re.compile(
    r"^(lesson\s*\d+(?:\.\d+)*(?:\s*[-–—&+,/]\s*\d+(?=\s*:))?)\s*[:\-–—.]*\s*(.*)$", re.I | re.S)


def _split_lesson_cell(cell: str) -> tuple[str, str]:
    """'Lesson 01 - Vòng lặp for: cú pháp' -> ('Lesson 01', 'Vòng lặp for: cú pháp'): tách ở dấu đầu tiên sau số."""
    match = _LESSON_CELL_RE.match(cell)
    if match:
        return match.group(1).strip(), match.group(2).strip() or cell
    head, sep, tail = cell.partition(":")
    return (head.strip(), tail.strip()) if sep else (cell, cell)


def parse_all_sessions(excel_path: str, sheet: str | None = None, unread: list | None = None):
    """
    Parses all sessions and their corresponding lessons
    from the PM software engineering spreadsheet or a JSON syllabus template.
    `unread` (nếu có) nhận (số hàng, tên cột, nội dung) của mỗi ô buổi/lesson không đọc được.
    """
    if excel_path.endswith(".json"):
        import json
        with open(excel_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        sessions = []
        for s in data.get("sessions", []):
            sess = {
                "session_id": s.get("session_id", ""),
                "session_type": s.get("session_type", "THEORY"),
                "type_missing": not s.get("session_type"),
                "session_code": s.get("session_id", ""),
                "title": s.get("session_title", ""),
                "forbidden_scope": "",
                "allowed_scope": "",
                "tech_stack_convention": "",
                "lessons": []
            }
            for l in s.get("lessons", []):
                sess["lessons"].append({
                    "lesson_id": l.get("lesson_id", ""),
                    "title": l.get("title", ""),
                    "details": ", ".join(l.get("topics", [])),
                    "expected_output": "",
                    "forbidden_scope": "",
                    "allowed_scope": "",
                    "tech_stack_convention": ""
                })
            sessions.append(sess)
        return sessions

    wb = openpyxl.load_workbook(excel_path)
    
    target_sheet = sheet or PTIT_DETAIL_SHEET
    if sheet and sheet not in wb.sheetnames:
        raise ValueError(f"PM không có sheet '{sheet}'; các sheet đang có: {', '.join(wb.sheetnames)}")
    ws = wb[target_sheet] if target_sheet in wb.sheetnames else wb.active
    
    # Auto-detect PTIT detailed module sheet layout
    is_ptit_layout = False
    header_row = 3
    if ws.cell(row=3, column=1).value == "STT" or ws.cell(row=3, column=2).value == "Hình thức học":
        is_ptit_layout = True
        header_row = 3
    elif ws.cell(row=4, column=1).value == "STT" or ws.cell(row=4, column=2).value == "Hình thức học":
        is_ptit_layout = True
        header_row = 4
        
    if is_ptit_layout:
        sessions = []
        current_session = None
        rows = list(ws.iter_rows(values_only=True))
        
        # Start reading from row after header
        for r_idx in range(header_row, len(rows)):
            row = rows[r_idx]
            if not any(row):
                continue
                
            stt = row[0]
            hinh_thuc = row[1]
            session_title = row[4]
            lesson_idx = row[5]
            lesson_title = row[6]
            note = row[7] if len(row) > 7 else ""
            
            # If stt is present, it's a new Session
            if stt is not None and str(stt).strip() != "":
                stt_str = str(stt).strip()
                current_session = {
                    "session_id": f"Session {stt_str.zfill(2)}" if stt_str.isdigit() else f"Session {stt_str}",
                    "session_type": str(hinh_thuc).strip() if hinh_thuc else "Lý thuyết",
                    "type_missing": not hinh_thuc,
                    "session_code": f"SESS_{stt_str}",
                    "title": str(session_title).strip() if session_title else "",
                    "forbidden_scope": "",
                    "allowed_scope": "",
                    "tech_stack_convention": "",
                    "note": str(note or "").strip() if not str(lesson_title or "").strip() else "",
                    "lessons": []
                }
                sessions.append(current_session)
                
            # If lesson_title is present and we have a session
            if lesson_title and str(lesson_title).strip() and current_session:
                l_id = f"Lesson {str(lesson_idx).strip()}" if lesson_idx else f"Lesson {len(current_session['lessons'])+1:02d}"
                current_session["lessons"].append({
                    "lesson_id": l_id,
                    "title": str(lesson_title).strip(),
                    "details": str(lesson_title).strip(),
                    "note": str(note or "").strip(),
                    "expected_output": "",
                    "forbidden_scope": "",
                    "allowed_scope": "",
                    "tech_stack_convention": ""
                })
        return sessions

    # 1. Identify header mapping dynamically for ALL 10 PM columns by scanning first 15 rows
    headers = {}
    header_row_idx = 1
    for r_idx, row_cells in enumerate(ws.iter_rows(min_row=1, max_row=15), start=1):
        for col_idx, cell in enumerate(row_cells, start=0):
            if cell.value and "session" in str(cell.value).strip().lower():
                header_row_idx = r_idx
                for c_idx, c_cell in enumerate(row_cells, start=0):
                    if c_cell.value:
                        val = str(c_cell.value).strip().lower()
                        if val == "session" or val == "stt session":
                            headers["session"] = c_idx
                        elif "loại session" in val or "loại" in val:
                            headers["session_type"] = c_idx
                        elif "mã session" in val:
                            headers["session_code"] = c_idx
                        elif "tên tiêu đề" in val or "tiêu đề session" in val or "chủ đề" in val:
                            headers["session_title"] = c_idx
                        elif "tên lesson" in val or val == "lesson" or val == "bài học":
                            headers["lesson"] = c_idx
                        elif "chi tiết" in val or "lesson scope" in val:
                            headers["details"] = c_idx
                        elif "kết quả mong đợi" in val or "expected" in val or "sản phẩm" in val:
                            headers["expected_output"] = c_idx
                        elif "cấm" in val or "forbidden" in val:
                            headers["forbidden_scope"] = c_idx
                        elif "đã học" in val or "allowed" in val:
                            headers["allowed_scope"] = c_idx
                        elif "tech stack" in val or "quy chuẩn" in val or "convention" in val:
                            headers["tech_stack_convention"] = c_idx
                break
        if headers:
            break

    # Fallback to hardcoded indexes matching PM_Python.xlsx standard columns [0..9]
    h_sess = headers.get("session", 0)
    h_s_type = headers.get("session_type", 1)
    h_s_code = headers.get("session_code", 2)
    h_s_title = headers.get("session_title", 3)
    h_lesson = headers.get("lesson", 4)
    # Đã nhận ra hàng tiêu đề thì cột nội dung không có tên là KHÔNG CÓ: không lấy nhầm cột khác (vd. "Ghi chú") làm phạm vi.
    absent = ws.max_column + 1
    def content_column(name: str, position: int) -> int:
        return headers.get(name, absent if headers else position)
    h_details = content_column("details", 5)
    h_out = content_column("expected_output", 6)
    h_forbidden = content_column("forbidden_scope", 7)
    h_allowed = content_column("allowed_scope", 8)
    h_tech = content_column("tech_stack_convention", 9)
    
    sessions = []
    current_session = None
    
    for row_idx, row in enumerate(ws.iter_rows(min_row=header_row_idx + 1, values_only=True), start=header_row_idx + 1):
        if not any(row): continue # Skip empty rows
        
        session_val = str(row[h_sess]).strip() if h_sess < len(row) and row[h_sess] else ""
        type_val = str(row[h_s_type]).strip() if h_s_type < len(row) and row[h_s_type] else ""
        code_val = str(row[h_s_code]).strip() if h_s_code < len(row) and row[h_s_code] else ""
        content_val = str(row[h_s_title]).strip() if h_s_title < len(row) and row[h_s_title] else ""
        lesson_val = str(row[h_lesson]).strip() if h_lesson < len(row) and row[h_lesson] else ""
        details_val = str(row[h_details]).strip() if h_details < len(row) and row[h_details] else ""
        output_val = str(row[h_out]).strip() if h_out < len(row) and row[h_out] else ""
        forbidden_val = str(row[h_forbidden]).strip() if h_forbidden < len(row) and row[h_forbidden] else ""
        allowed_val = str(row[h_allowed]).strip() if h_allowed < len(row) and row[h_allowed] else ""
        tech_val = str(row[h_tech]).strip() if h_tech < len(row) and row[h_tech] else ""
        
        is_lesson = lesson_val.lower().startswith("lesson")
        is_header = session_val.lower() in ["session", "session / stt", "stt session"]
        if unread is not None and not is_header:
            if session_val and not session_val.lower().startswith("session"):
                unread.append((row_idx, "Session", session_val))
            # Buổi không có lesson: PM mẫu ghi lại tên buổi ở cột lesson.
            repeats_session = lesson_val == content_val or lesson_val.lower().startswith("session")
            if lesson_val and not repeats_session and not (is_lesson and (current_session or session_val)):
                unread.append((row_idx, "Lesson", lesson_val))
        # If a new Session is found (and not the table header row)
        if session_val.lower().startswith("session") and not is_header:
            session_val = "Session" + session_val[len("Session"):]
            # Check if we already have it
            existing = [s for s in sessions if s["session_id"] == session_val]
            if existing:
                current_session = existing[0]
                if content_val and content_val != current_session["title"]:
                    # Cùng số buổi nhưng khác tên: gộp như cũ, nơi gọi tự quyết định có báo lỗi không.
                    current_session.setdefault("other_titles", []).append(content_val)
            else:
                current_session = {
                    "session_id": session_val,
                    "session_type": type_val,
                    "session_code": code_val,
                    "title": content_val,
                    "forbidden_scope": forbidden_val,
                    "allowed_scope": allowed_val,
                    "tech_stack_convention": tech_val,
                    # Dòng của chính session (buổi không có lesson: thực hành, mini project...): yêu cầu và sản phẩm của buổi.
                    "details": details_val if not is_lesson else "",
                    "expected_output": output_val if not is_lesson else "",
                    "own_row": not is_lesson,
                    "lessons": []
                }
                sessions.append(current_session)
            
        # Add lessons under the current session
        if is_lesson and current_session:
            l_id, l_title = _split_lesson_cell(lesson_val)
            current_session["lessons"].append({
                "lesson_id": l_id.strip(),
                "title": l_title.strip(),
                "details": details_val,
                "expected_output": output_val,
                "forbidden_scope": forbidden_val,
                "allowed_scope": allowed_val,
                "tech_stack_convention": tech_val,
                "session_type": current_session["session_type"]
            })
            
    return sessions

def parse_lesson_filter(raw) -> set:
    """`--lesson 1,3` hoặc `--lesson "Lesson 02"` -> tập số lesson cần chạy; rỗng nghĩa là chạy tất cả."""
    if raw is None or not str(raw).strip():
        return set()
    wanted = set()
    for part in str(raw).split(","):
        nums = re.findall(r"\d+", part)
        if not nums:
            raise ValueError(f"--lesson chỉ nhận số hoặc dạng 'Lesson 02', không nhận '{part.strip()}'.")
        wanted.add(int(nums[-1]))
    return wanted


def lesson_matches(lesson_id: str, wanted: set) -> bool:
    """True nếu không lọc, hoặc số trong id lesson (ví dụ 'Lesson 02') nằm trong tập cần chạy."""
    if not wanted:
        return True
    nums = re.findall(r"\d+", str(lesson_id))
    return bool(nums) and int(nums[-1]) in wanted


def run_session_level_assets(wanted_lessons: set) -> bool:
    """Chạy thử một vài lesson (`--lesson`) thì KHÔNG sinh tài nguyên cấp session (bài giảng, bài tập
    về nhà, quiz đầu/cuối giờ): chúng tổng hợp từ cả session nên chỉ có nghĩa khi chạy đủ các lesson."""
    return not wanted_lessons


def get_context_curriculum(sessions: list, current_session_id: str) -> list:
    """
    To prevent LLM context window overflow, this function returns a truncated version
    of the curriculum containing only the previous, current, and next session.
    """
    idx = next((i for i, s in enumerate(sessions) if s["session_id"] == current_session_id), -1)
    if idx == -1: return sessions
    
    start = max(0, idx - 1)
    end = min(len(sessions), idx + 2)
    return sessions[start:end]


def is_exam_session(session: dict) -> bool:
    """Kiểm tra xem session có phải là dạng bài thi (Thi giữa kỳ, Thi thực hành, Thi cuối kỳ...)"""
    from core.session_types import flow_session_type

    declared = flow_session_type(session)
    if declared is not None:
        return declared == "EXAM"

    session_code = str(session.get("session_code", "")).strip().upper()
    session_title = str(session.get("title", "")).strip().lower()
    session_type = str(session.get("session_type", "")).strip().lower()

    if "ôn tập" in session_title or "ôn tập" in session_type:
        return False

    if session_code in ["MIDTERM", "FINAL", "EXAM"]:
        return True

    exam_keywords = ["thi giữa kỳ", "thi thực hành", "thi cuối kỳ", "thi giữa môn", "thi cuối môn", "midterm exam", "final exam"]
    if any(kw in session_type for kw in exam_keywords):
        return True

    # Avoid substring collision with 'thực hành thiết lập' by checking explicit exam title phrases
    if any(kw in session_title for kw in ["thi giữa kỳ", "thi cuối kỳ", "thi thực hành cuối kỳ", "thi thực hành giữa kỳ", "thi giữa môn", "thi cuối môn", "bài thi thực hành", "midterm exam", "final exam"]):
        return True

    return False


def is_project_or_hackathon_session(session: dict) -> bool:
    """Kiểm tra xem session có phải là dạng Mini Project / Capstone Project / Hackathon hay không"""
    from core.session_types import flow_session_type

    declared = flow_session_type(session)
    if declared is not None:
        return declared in ("MINI_PROJECT", "FINAL_PROJECT", "HACKATHON")

    session_code = str(session.get("session_code", "")).strip().upper()
    session_title = str(session.get("title", "")).strip().lower()
    session_type = str(session.get("session_type", "")).strip().lower()

    if session_code in ["MINI_PROJECT", "FINAL_PROJECT", "PROJECT", "HACKATHON"]:
        return True

    if session_type in ["mini project", "dự án cuối khóa", "đồ án", "hackathon"]:
        return True

    project_keywords = ["mini project", "hackathon", "dự án cuối khóa", "đồ án môn học", "đồ án tốt nghiệp", "capstone project"]
    if any(kw in session_title for kw in project_keywords) or any(kw in session_type for kw in project_keywords):
        return True

    return False


def is_orientation_session(session: dict) -> bool:
    """
    Kiểm tra buổi định hướng/nhập môn, dựa trên TÊN và HÌNH THỨC buổi học.

    Cố ý KHÔNG dựa vào số thứ tự buổi: không phải môn nào cũng mở đầu bằng buổi
    định hướng, và môn nào đặt buổi định hướng ở vị trí khác vẫn phải được nhận ra.
    """
    from core.session_types import SessionType, detect_session_type

    if is_exam_session(session) or is_project_or_hackathon_session(session):
        return False
    return detect_session_type(session) is SessionType.ORIENTATION


def is_practice_session(session: dict) -> bool:
    """Kiểm tra xem session có phải là dạng Thực hành (Practice Lab) hay không"""
    if is_exam_session(session) or is_project_or_hackathon_session(session):
        return False
    if is_orientation_session(session):
        return False

    from core.session_types import flow_session_type

    declared = flow_session_type(session)
    if declared is not None:
        return declared == "PRACTICE"

    session_code = str(session.get("session_code", "")).strip().upper()
    session_title = str(session.get("title", "")).strip().lower()
    session_type = str(session.get("session_type", "")).strip().lower()

    if session_code == "PRACTICE":
        return True

    if "thực hành" in session_type or "thực hành" in session_title:
        return True

    return False


def _session_flow(session: dict) -> str:
    """Luồng sinh học liệu của buổi, theo đúng thứ tự xét của pipeline."""
    if is_exam_session(session):
        return "bài thi"
    if is_project_or_hackathon_session(session):
        return "dự án"
    if is_orientation_session(session):
        return "buổi định hướng"
    return "buổi thực hành" if is_practice_session(session) else "buổi bài đọc"


def type_title_conflict(session: dict) -> str | None:
    """
    Lời cảnh báo khi loại buổi PM khai báo và tên buổi chỉ hai luồng khác nhau; None nếu không có gì trái nhau.

    Loại khai báo luôn thắng. Tên buổi không gợi ý luồng nào thì không phải là trái nhau.
    """
    from core.session_types import flow_session_type

    if flow_session_type(session) is None:
        return None
    title = str(session.get("title", "") or "")
    used, suggested = _session_flow(session), _session_flow({"title": title})
    if suggested in (used, "buổi bài đọc"):
        return None
    kind = session.get("session_code") if session.get("type_missing") else session.get("session_type") or session.get("session_code")
    return (f"{session.get('session_id', '')} ghi loại '{kind}' nên xử lý như {used}, nhưng tên buổi '{title}' gợi ý {suggested}. "
            "Nếu tên buổi mới đúng, hãy sửa loại buổi trong PM.")


# Phần của --parts làm chạy bộ sinh của buổi thi, dự án, hackathon và buổi thực hành ("all" gồm cả hai).
EXERCISE_PARTS = frozenset({"homework", "practical_lab"})


def session_work_not_requested(session: dict, requested_parts: list) -> str:
    """
    Tên phần việc bị bỏ qua của buổi thi, dự án, hackathon, thực hành khi --parts không gồm phần bài tập; rỗng nếu buổi được xử lý.

    Các bộ sinh này ghi đè, xóa hoặc cất tệp đang có, nên lượt chỉ làm bài đọc và quiz không được chạm tới buổi đó.
    """
    if EXERCISE_PARTS & set(requested_parts):
        return ""
    if is_exam_session(session):
        return "bộ đề thi"
    if is_project_or_hackathon_session(session):
        return "bộ mini project, hackathon"
    return "bộ bài thực hành" if is_practice_session(session) else ""


def initialize_skeleton_structure(sessions, course_dir: Path, requested_parts: list, requested_session: str):
    from core.session_types import session_quiz_sets

    print("\n=====================================================================")
    print(">>> GIAI ĐOẠN 1.1: KHỞI TẠO KHUNG CẤU TRÚC THƯ MỤC & FILE RỖNG <<<")
    print("=====================================================================")
    for session in sessions:
        session_id = session["session_id"]
        session_title = session.get("title", "")
        req_sess_list = [r.strip().lower() for r in requested_session.split(",")] if requested_session != "all" else ["all"]
        if "all" not in req_sess_list and not any(rs in session_id.lower() for rs in req_sess_list):
            continue
        if session_work_not_requested(session, requested_parts):
            continue

        session_dir = session_dir_for(course_dir, session)
        session_dir.mkdir(parents=True, exist_ok=True)
        print(f"  [Folder] Khởi tạo session: {session_dir.name}")

        is_exam = is_exam_session(session)
        is_project_or_hackathon = is_project_or_hackathon_session(session)
        is_practice = is_practice_session(session)

        if is_exam:
            (session_dir / folder_name("exam_practical")).mkdir(parents=True, exist_ok=True)
            (session_dir / folder_name("exam_mcq")).mkdir(parents=True, exist_ok=True)
            (session_dir / folder_name("exam_oral")).mkdir(parents=True, exist_ok=True)
            continue
        elif is_project_or_hackathon:
            (session_dir / folder_name("entrance_test")).mkdir(parents=True, exist_ok=True)
            (session_dir / folder_name("srs")).mkdir(parents=True, exist_ok=True)
            (session_dir / folder_name("mini_project")).mkdir(parents=True, exist_ok=True)
            continue
        elif is_practice:
            (session_dir / folder_name("practice_exercises")).mkdir(parents=True, exist_ok=True)
            continue

        if session["lessons"]:
            for lesson in session["lessons"]:
                lesson_id = lesson["lesson_id"]
                # Ô tiêu đề trong PM có thể ngắt dòng (Alt+Enter); tệp khung chỉ được mang tiêu đề một dòng.
                lesson_title = " ".join(str(lesson["title"]).split())
                
                lesson_dir = lesson_dir_for(session_dir, lesson)
                lesson_dir.mkdir(parents=True, exist_ok=True)

                # Loại buổi do BUỔI quyết định (không suy từ tiêu đề lesson: "Cấu trúc dự án..." không phải buổi dự án).
                is_lesson_project_or_hackathon = is_project_or_hackathon
                is_lesson_practice = is_practice

                if is_lesson_project_or_hackathon:
                    (lesson_dir / folder_name("entrance_test")).mkdir(parents=True, exist_ok=True)
                    (lesson_dir / folder_name("srs")).mkdir(parents=True, exist_ok=True)
                    (lesson_dir / folder_name("mini_project")).mkdir(parents=True, exist_ok=True)
                    continue
                elif is_lesson_practice:
                    (lesson_dir / folder_name("practice_exercises")).mkdir(parents=True, exist_ok=True)
                    continue
                
                if "html" in requested_parts:
                    sub = lesson_dir / folder_name("reading")
                    sub.mkdir(parents=True, exist_ok=True)
                    if not (sub / "reading.html").exists():
                        with open(sub / "reading.html", "w", encoding="utf-8") as f:
                            f.write(f"<!-- Empty outline for {session_id} - {lesson_id}: {lesson_title} -->\n")
                    
                    # Câu hỏi bài đọc chỉ có một nguồn là reading_questions.md (artifact_writer ghi); không tạo json.
                    (lesson_dir / folder_name("reading_questions")).mkdir(parents=True, exist_ok=True)
                
                # Note: Lesson-level Slides removed (Moved to Session level)
                
                if "quiz" in requested_parts:
                    sub = lesson_dir / folder_name("lesson_quiz")
                    sub.mkdir(parents=True, exist_ok=True)
                    q_json = sub / file_name("lesson_quiz", "json")
                    if not q_json.exists():
                        with open(q_json, "w", encoding="utf-8") as f:
                            f.write("[]\n")
                    q_md = sub / file_name("lesson_quiz", "md")
                    if not q_md.exists():
                        with open(q_md, "w", encoding="utf-8") as f:
                            f.write(f"# Quiz lesson: {lesson_title}\n")

        else:
            if "html" in requested_parts:
                sub = session_dir / folder_name("reading")
                sub.mkdir(parents=True, exist_ok=True)
                if not (sub / "reading.html").exists():
                    with open(sub / "reading.html", "w", encoding="utf-8") as f:
                        f.write(f"<!-- Empty outline for {session_id} -->\n")
            if "slide" in requested_parts:
                sub = session_dir / folder_name("slide_html")
                sub.mkdir(parents=True, exist_ok=True)
                if not (sub / "slides.html").exists():
                    with open(sub / "slides.html", "w", encoding="utf-8") as f:
                        f.write(f"<!-- Empty slide outline for {session_id} -->\n")
            if "quiz" in requested_parts:
                quiz_sets = session_quiz_sets(sessions, session_id)
                for kind, label in (("entrance_quiz", "đầu giờ"), ("exit_quiz", "cuối giờ")):
                    if kind not in quiz_sets:
                        continue
                    sub = session_dir / folder_name(kind)
                    sub.mkdir(parents=True, exist_ok=True)
                    q_md = sub / file_name(kind, "md")
                    if not q_md.exists():
                        with open(q_md, "w", encoding="utf-8") as f:
                            f.write(f"# Quiz {label}: {session_id}\n")

def project_structure_reviewer_agent(sessions, course_dir: Path, requested_parts: list, requested_session: str):
    from core.session_types import session_quiz_sets

    print("\n=====================================================================")
    print(">>> GIAI ĐOẠN 1.2: AGENT QUÉT & THẨM ĐỊNH CẤU TRÚC KHUNG HỌC LIỆU <<<")
    print("=====================================================================")
    missing_elements = []
    for session in sessions:
        session_id = session["session_id"]
        req_sess_list = [r.strip() for r in requested_session.split(",")] if requested_session != "all" else ["all"]
        if "all" not in req_sess_list and not any(rs in session_id.lower() for rs in req_sess_list):
            continue
        if session_work_not_requested(session, requested_parts):
            continue

        session_dir = session_dir_for(course_dir, session)
        if not session_dir.exists():
            missing_elements.append(f"Thiếu thư mục session: {session_id}")
            continue

        is_exam = is_exam_session(session)
        is_project_or_hackathon = is_project_or_hackathon_session(session)
        is_practice = is_practice_session(session)

        if is_exam:
            if not (session_dir / folder_name("exam_practical")).exists():
                missing_elements.append(f"Thiếu thư mục '{folder_name('exam_practical')}' tại {session_id}")
            if not (session_dir / folder_name("exam_mcq")).exists():
                missing_elements.append(f"Thiếu thư mục '{folder_name('exam_mcq')}' tại {session_id}")
            if not (session_dir / folder_name("exam_oral")).exists():
                missing_elements.append(f"Thiếu thư mục '{folder_name('exam_oral')}' tại {session_id}")
            continue
        elif is_project_or_hackathon:
            if not (session_dir / folder_name("entrance_test")).exists():
                missing_elements.append(f"Thiếu thư mục '{folder_name('entrance_test')}' tại {session_id}")
            if not (session_dir / folder_name("srs")).exists():
                missing_elements.append(f"Thiếu thư mục '{folder_name('srs')}' tại {session_id}")
            if not (session_dir / folder_name("mini_project")).exists():
                missing_elements.append(f"Thiếu thư mục '{folder_name('mini_project')}' tại {session_id}")
            continue
        elif is_practice:
            if not (session_dir / folder_name("practice_exercises")).exists():
                missing_elements.append(f"Thiếu thư mục '{folder_name('practice_exercises')}' tại {session_id}")
            continue

        if session["lessons"]:
            for lesson in session["lessons"]:
                lesson_id = lesson["lesson_id"]
                lesson_dir = lesson_dir_for(session_dir, lesson)
                if not lesson_dir.exists():
                    missing_elements.append(f"Thiếu thư mục lesson: {session_id} -> {lesson_id}")
                    continue

                # Loại buổi do BUỔI quyết định (không suy từ tiêu đề lesson: "Cấu trúc dự án..." không phải buổi dự án).
                is_lesson_project_or_hackathon = is_project_or_hackathon
                is_lesson_practice = is_practice

                if is_lesson_project_or_hackathon:
                    if not (lesson_dir / folder_name("entrance_test")).exists():
                        missing_elements.append(f"Thiếu thư mục '{folder_name('entrance_test')}' tại {session_id} -> {lesson_id}")
                    if not (lesson_dir / folder_name("srs")).exists():
                        missing_elements.append(f"Thiếu thư mục '{folder_name('srs')}' tại {session_id} -> {lesson_id}")
                    if not (lesson_dir / folder_name("mini_project")).exists():
                        missing_elements.append(f"Thiếu thư mục '{folder_name('mini_project')}' tại {session_id} -> {lesson_id}")
                    continue
                elif is_lesson_practice:
                    if not (lesson_dir / folder_name("practice_exercises")).exists():
                        missing_elements.append(f"Thiếu thư mục '{folder_name('practice_exercises')}' tại {session_id} -> {lesson_id}")
                    continue

                if "html" in requested_parts and not (lesson_dir / folder_name("reading") / "reading.html").exists():
                    missing_elements.append(f"Thiếu file reading.html tại {session_id} -> {lesson_id}")
                if "quiz" in requested_parts:
                    quiz_dir = lesson_dir / folder_name("lesson_quiz")
                    has_quiz = any((quiz_dir / file_name("lesson_quiz", ext)).exists() for ext in ("json", "md"))
                    if not has_quiz:
                        missing_elements.append(f"Thiếu file quiz tại {session_id} -> {lesson_id}")
        else:
            if "html" in requested_parts and not (session_dir / folder_name("reading") / "reading.html").exists():
                missing_elements.append(f"Thiếu file reading.html tại {session_id}")
            if "slide" in requested_parts and not (session_dir / folder_name("slide_html") / "slides.html").exists():
                missing_elements.append(f"Thiếu file slides.html tại {session_id}")
            if "quiz" in requested_parts:
                has_session_quiz = any(
                    (session_dir / folder_name(kind) / file_name(kind, "md")).exists() for kind in ("entrance_quiz", "exit_quiz")
                ) or (session_dir / folder_name("practice_quiz") / "quiz.json").exists()
                if session_quiz_sets(sessions, session_id) and not has_session_quiz:
                    missing_elements.append(f"Thiếu file quiz tại {session_id}")

    report_path = course_dir / "structure_review_report.md"
    status = "APPROVED" if not missing_elements else "REJECTED"
    
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    report_content = f"""# 📂 BÁO CÁO DUYỆT KHUNG CẤU TRÚC DỰ ÁN (PROJECT STRUCTURE REVIEW)
**Đường dẫn dự án:** `{course_dir}`

## 📊 Kết quả Thẩm định
* **Trạng thái:** `{status}`
* **Thời gian quét:** {now_str}

## 🔍 Chi tiết đánh giá
{"Mọi thư mục Session và Lesson rỗng đã được tạo lập thành công và đầy đủ cấu trúc khung rỗng." if not missing_elements else "Phát hiện các lỗi cấu trúc sau:"}

{chr(10).join([f"* ❌ {err}" for err in missing_elements]) if missing_elements else "* ✅ Cấu trúc thư mục đạt chuẩn outline ban đầu.*"}
"""
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(report_content)
    print(f"  [Structure Reviewer] Đã lưu báo cáo duyệt cấu trúc tại: {report_path.resolve()}")

    if missing_elements:
        raise ValueError(f"Duyệt cấu trúc thất bại. Xem chi tiết tại {report_path.name}")
    else:
        print("  [Structure Reviewer] ĐÃ PHÊ DUYỆT cấu trúc dự án. Tiếp tục giai đoạn xây dựng nội dung học liệu...")

def verify_previous_lessons_completed(sessions, current_session_id: str, current_lesson_id: str, course_dir: Path, requested_parts: list):
    # Flatten all lessons across sessions in sequence
    ordered_lessons = []
    for session in sessions:
        for lesson in session["lessons"] or [None]:
            ordered_lessons.append((session, lesson))
            
    # Find index of current
    current_idx = -1
    for idx, (session, lesson) in enumerate(ordered_lessons):
        s_id, l_id = session["session_id"], lesson["lesson_id"] if lesson else ""
        if s_id == current_session_id and (l_id == current_lesson_id or (not l_id and not current_lesson_id)):
            current_idx = idx
            break
            
    if current_idx <= 0:
        return
        
    # Check all lessons before current_idx
    for idx in range(current_idx):
        prev_session, prev_lesson = ordered_lessons[idx]
        prev_session_id = prev_session["session_id"]
        
        is_project_or_hackathon = is_project_or_hackathon_session(prev_session)
        is_practice = is_practice_session(prev_session)
        if is_project_or_hackathon or is_practice:
            continue
            
        prev_session_dir = session_dir_for(course_dir, prev_session)
        
        if prev_lesson:
            prev_dir = lesson_dir_for(prev_session_dir, prev_lesson)
            name_str = f"{prev_session_id} -> {prev_lesson['lesson_id']}"
        else:
            prev_dir = prev_session_dir
            name_str = prev_session_id
            
        uncompleted = []
        if "html" in requested_parts:
            html_file = prev_dir / folder_name("reading") / "reading.html"
            if not html_file.exists() or html_file.stat().st_size < 500 or "<!-- Empty outline" in html_file.read_text(encoding="utf-8"):
                uncompleted.append(f"{folder_name('reading')}/reading.html chưa được sinh nội dung chi tiết hoặc quá ngắn.")
        if "quiz" in requested_parts:
            # Quiz lesson nằm trong lesson; buổi không có lesson con thì quiz của cả buổi.
            quiz_dir = folder_name("lesson_quiz" if prev_lesson else "practice_quiz")
            quiz_file = prev_dir / quiz_dir / "quiz.json"
            if not quiz_file.exists() or quiz_file.stat().st_size < 20:
                uncompleted.append(f"{quiz_dir}/quiz.json chưa được sinh nội dung chi tiết.")
        if "video" in requested_parts or "video_script" in requested_parts:
            video_file = prev_dir / folder_name("video") / "SCRIPT.md"
            if not video_file.exists() or video_file.stat().st_size < 500 or "<!-- Empty video script outline" in video_file.read_text(encoding="utf-8"):
                uncompleted.append(f"{folder_name('video')}/SCRIPT.md chưa được sinh nội dung chi tiết hoặc quá ngắn.")
                
        if uncompleted:
            feedback_details = "\n".join([f"  - {item}" for item in uncompleted])
            raise ValueError(
                f"\n[RÀNG BUỘC TUẦN TỰ NGHIÊM NGẶT] Bắt buộc hoàn thành và phê duyệt học liệu trước đó:\n"
                f"📌 {name_str} chưa được sinh hoặc chưa đạt chuẩn phê duyệt:\n"
                f"{feedback_details}\n"
                f"Yêu cầu: AI phải tuân thủ kỷ luật sư phạm, thà làm chậm và chất lượng còn hơn làm ẩu làm nhanh!"
            )

def parse_program_structure_from_ptit(excel_path: str, target_course_id: str):
    """
    Scans the 5 semester overview sheets to find target_course_id,
    extracts its course metadata, PLOs, and CLOs.
    """
    wb = openpyxl.load_workbook(excel_path, data_only=True)
    
    # We will search the first 5 sheets (Semesters) for target_course_id
    semester_sheets = [s for s in wb.sheetnames if "Khung chương trình" in s]
    
    course_info = None
    
    for sheetname in semester_sheets:
        ws = wb[sheetname]
        rows = list(ws.iter_rows(values_only=True))
        
        # We need to find PLOs first (usually in row 3, index 2)
        # Let's search all rows for "PLO" title
        plos = []
        for r_idx, row in enumerate(rows[:5]):
            if row[0] and "plo" in str(row[0]).lower():
                # E3 is at column index 4
                plo_val = row[4] if len(row) > 4 else ""
                if plo_val:
                    plos = [p.strip() for p in str(plo_val).split("\n") if p.strip()]
                break
                
        # Now find the course row
        # Col 1 is "Mã môn". Let's scan all rows starting from row index 4 (5th row)
        current_semester_val = ""
        for r_idx in range(4, len(rows)):
            row = rows[r_idx]
            if not any(row):
                continue
            
            # Fill forward for semester (Col 2)
            if len(row) > 2 and row[2] is not None:
                current_semester_val = str(row[2]).strip()
                
            course_id_cell = row[1] if len(row) > 1 else None
            if course_id_cell and str(course_id_cell).strip().lower() == target_course_id.lower().strip():
                # Found the course!
                course_name = str(row[3]).strip().replace("\n", " ") if len(row) > 3 and row[3] else ""
                clos_raw = str(row[4]).strip() if len(row) > 4 and row[4] else ""
                clos = [c.strip() for c in clos_raw.split("\n") if c.strip()]
                
                main_content = str(row[5]).strip() if len(row) > 5 and row[5] else ""
                exam_type = str(row[6]).strip() if len(row) > 6 and row[6] else ""
                
                lt = int(row[7]) if len(row) > 7 and row[7] is not None else 0
                th_off = int(row[8]) if len(row) > 8 and row[8] is not None else 0
                th_on = int(row[9]) if len(row) > 9 and row[9] is not None else 0
                mini_proj = int(row[10]) if len(row) > 10 and row[10] is not None else 0
                exam = int(row[11]) if len(row) > 11 and row[11] is not None else 0
                proj = int(row[12]) if len(row) > 12 and row[12] is not None else 0
                
                course_info = {
                    "course_id": target_course_id.upper().strip(),
                    "course_name": course_name,
                    "semester_id": current_semester_val,
                    "semester_sheet": sheetname,
                    "plos": plos,
                    "clos": clos,
                    "main_content": main_content,
                    "exam_type": exam_type,
                    "hours": {
                        "theory": lt,
                        "practice_offline": th_off,
                        "practice_online": th_on,
                        "practice_total": th_off + th_on,
                        "mini_project": mini_proj,
                        "exam": exam,
                        "project": proj,
                        "total": lt + th_off + th_on + mini_proj + exam + proj,
                        "hours_per_session": 2.0
                    }
                }
                break
        if course_info:
            break
            
    return course_info


def detect_tech_stack_from_curriculum(sessions: list, excel_path: str) -> str:
    """
    Dynamically extracts technology stack and pedagogical domain for ANY course 
    by reading Excel metadata or querying the LLM Router.
    ABSOLUTELY NO hardcoded course names, keywords, or language arrays.
    Works dynamically for any subject (Git, Agile/Scrum, System Analysis & Design, AI Tools, Testing, UI/UX, etc.).
    """
    if not sessions:
        return "general/software_engineering"

    # 1. Read explicit tech_stack_convention from Excel PM metadata if provided by author
    for sess in sessions:
        if sess.get("tech_stack_convention"):
            return sess["tech_stack_convention"].strip().lower()

    # 2. Extract curriculum outline summary for dynamic LLM domain classification
    course_name = Path(excel_path).stem.replace("PM_Generated_", "").replace("_Updated", "").replace("_", " ")
    session_titles = [s.get("title", "") for s in sessions[:5] if s.get("title")]
    outline_summary = f"Môn học: {course_name}\nCác session tiêu biểu: " + ", ".join(session_titles)

    try:
        from core.llm import call_llm
        system_prompt = "Bạn là Chuyên gia Kiến trúc Sư phạm (Curriculum Domain Architect)."
        prompt = f"""Hãy phân tích thông tin môn học và xuất ra ĐÚNG 1 TỪ KHÓA ĐỊNH DẠNG DOMAIN/TECH-STACK ngắn gọn đại diện cho công nghệ/miền tri thức chính của môn học này.

Ví dụ định dạng trả về (chỉ trả về 1 chuỗi dạng category/domain, không giải thích):
- Môn Quản lý phiên bản Git -> vcs/git
- Môn Phân tích thiết kế hệ thống -> system_analysis/uml
- Môn Phương pháp Agile Scrum -> agile_scrum
- Môn Ứng dụng AI trong học tập -> ai_tools/prompting
- Môn Lập trình Python -> python/core
- Môn Cơ sở dữ liệu SQL -> database/sql
- Môn Lập trình Web Frontend -> web/frontend
- Môn Kiểm thử phần mềm -> software_testing/qa

Thông tin môn học:
{outline_summary}

Chỉ trả về 1 chuỗi domain/tech-stack dạng category/technology ngắn gọn:"""
        
        domain = call_llm(system_prompt, prompt, agent_name="Tech_Stack_Detector").strip().lower()
        domain = domain.replace("`", "").replace('"', '').replace("'", "").strip()
        if domain and len(domain) < 50:
            return domain
    except Exception as e:
        print(f"  [Warning] Dynamic LLM domain detection fallback: {e}")

    return "general/software_engineering"
