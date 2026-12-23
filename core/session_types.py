"""
core/session_types.py
Standardized Session Types & Deliverables Schema for Elearning Agent Framework.

Supported Session Types & Deliverables:
1. THEORY (Session Lý Thuyết):
   - Per-Lesson: Interactive Reading HTML, Slide HTML, Lesson Labs (3-5 exercises)
   - Per-Session: Entry Quiz, Session Comprehensive Practice (5 large exercises), Session Quiz Excel (.xlsx), Session Homework, Video Script (kịch bản quay video)
2. PRACTICE (Session Thực Hành):
   - Practice Labs (Basic -> Advanced), Homework, Data Tasks
3. MINI_PROJECT (Session Mini Project):
   - 4 Entry Tests, SRS Spec, Mini Project Prompt & Rubric (100 pts)
4. FINAL_PROJECT (Session Dự Án Cuối Khóa):
   - Capstone Spec, Full SRS, System Architecture, Capstone Rubric (100 pts)
"""

import os
import re
from enum import Enum
from core.utils.text_match import has_any_term
from typing import Any, Dict, List, Optional, Tuple


class SessionType(str, Enum):
    THEORY = "THEORY"
    PRACTICE = "PRACTICE"
    MINI_PROJECT = "MINI_PROJECT"
    FINAL_PROJECT = "FINAL_PROJECT"
    # Buổi định hướng/nhập môn: giới thiệu lộ trình, demo sản phẩm cuối khoá, cài đặt
    # môi trường. Chưa dạy kiến thức chuyên môn nào nên không có gì để khảo thí.
    ORIENTATION = "ORIENTATION"


# Từ khoá nhận diện buổi định hướng, so trên TÊN và HÌNH THỨC buổi học.
#
# Vì sao không dùng số thứ tự: bản trước nhận diện bằng 'SESSION 01' nằm trong mã
# buổi, tức MỌI môn học đều bị coi là có buổi định hướng ở buổi đầu. Điều đó sai với
# phần lớn môn: rất nhiều môn vào thẳng kiến thức ngay buổi 1, và khi đó toàn bộ
# quiz, bài thực hành và câu hỏi bài đọc của buổi 1 bị bỏ qua trong im lặng. Ngược
# lại, môn nào đặt buổi định hướng ở buổi 2 (sau một buổi kiểm tra đầu vào chẳng
# hạn) thì lại không được nhận ra.
#
# Bộ từ khoá này cố ý thiên về ĐỘ CHÍNH XÁC hơn độ bao phủ, vì hai loại sai có hậu
# quả rất khác nhau: nhận nhầm một buổi kiến thức thành buổi định hướng sẽ âm thầm
# xoá sổ quiz, bài thực hành và câu hỏi đọc hiểu của buổi đó; còn bỏ sót một buổi
# định hướng thật thì cùng lắm sinh thừa vài tài nguyên, người biên soạn nhìn ra ngay.
# Vì vậy KHÔNG đưa "nhập môn" vào danh sách mặc định: trong học thuật Việt Nam đó
# thường là một phần TÊN MÔN HỌC ("Nhập môn Lập trình", "Nhập môn Cơ sở dữ liệu"),
# không phải buổi định hướng.
#
# Bổ sung từ khoá cho môn học đặc thù qua biến môi trường ORIENTATION_SESSION_KEYWORDS
# (ngăn cách bằng dấu phẩy) thay vì sửa mã nguồn.
_DEFAULT_ORIENTATION_KEYWORDS: List[str] = [
    "định hướng",
    "tổng quan lộ trình",
    "tổng quan môn học",
    "lộ trình và demo",
    "giới thiệu môn học",
    "giới thiệu khóa học",
    "giới thiệu khoá học",
    "khai giảng",
    "orientation",
    "onboarding",
    "course introduction",
    "kick-off",
    "kickoff",
]


def get_orientation_keywords() -> List[str]:
    """Danh sách từ khoá nhận diện buổi định hướng, có thể mở rộng qua môi trường."""
    extra = os.getenv("ORIENTATION_SESSION_KEYWORDS", "")
    custom = [kw.strip().lower() for kw in extra.split(",") if kw.strip()]
    return _DEFAULT_ORIENTATION_KEYWORDS + custom

# Full list of deliverables mapped per session type
SESSION_DELIVERABLES: Dict[SessionType, List[str]] = {
    SessionType.THEORY: [
        "1. Bài đọc HTML tương tác (Per-Lesson)",
        "2. Slide bài giảng HTML + Narration Script (Per-Lesson)",
        "3. Bài thực hành cho từng Lesson (Số lượng linh hoạt theo nội dung trọng tâm)",
        "4. Quiz trắc nghiệm cho từng Lesson (Đúng 5 câu / Lesson)",
        "5. Bài kiểm tra trắc nghiệm đầu giờ (Entry Quiz / Đúng 45 câu Excel .xlsx)",
        "6. Bài kiểm tra trắc nghiệm cuối giờ (Exit Quiz / Đúng 45 câu Excel .xlsx)",
        "7. Bài tập về nhà Session (5 bài tập phân 5 cấp độ + 1 bài tập tổng hợp)"
    ],
    SessionType.PRACTICE: [
        "1. Bộ bài tập thực hành phân cấp (Phân loại Nhận biết -> Vận dụng cao)",
        "2. Bài tập thực hành xử lý dữ liệu thực tế",
        "3. Bài tập về nhà (Session Homework + Lời giải mẫu AST check)",
        "4. Kịch bản kiểm tra trạng thái bài tập"
    ],
    SessionType.MINI_PROJECT: [
        "1. 4 Bài kiểm tra đầu giờ (Entry Tests)",
        "2. Tài liệu đặc tả yêu cầu phần mềm SRS tinh gọn",
        "3. Đề bài Mini Project (Task Cards)",
        "4. Thang điểm Rubric chấm AI (Đúng 100 điểm)"
    ],
    SessionType.ORIENTATION: [
        "1. Bài đọc HTML tương tác giới thiệu lộ trình môn học",
        "2. Slide bài giảng định hướng",
        "3. Kịch bản thuyết minh video giới thiệu"
    ],
    SessionType.FINAL_PROJECT: [
        "1. Đề tài Đồ án Capstone cuối khóa",
        "2. Sơ đồ Kiến trúc hệ thống tổng thể & CSDL",
        "3. Tài liệu đặc tả yêu cầu phần mềm SRS đầy đủ",
        "4. Thang điểm Rubric chấm Đồ án tốt nghiệp (Đúng 100 điểm)",
        "5. Hướng dẫn báo cáo & Trình chiếu bảo vệ Đồ án"
    ]
}

# Standardized exact quantity parameters
SESSION_QUANTITIES: Dict[str, int] = {
    "LESSON_QUIZ_COUNT": 5,
    "ENTRY_QUIZ_COUNT": 45,
    "EXIT_QUIZ_COUNT": 45,
    "HOMEWORK_LEVEL_COUNT": 5,
    "HOMEWORK_COMPREHENSIVE_COUNT": 1,
    "TOTAL_HOMEWORK_COUNT": 6
}

# Hình thức buổi học người soạn PM ghi (tiếng Việt, tiếng Anh hoặc tên enum), so theo đầu chuỗi đã casefold.
# "EXAM", "TEST", "HACKATHON" không có SessionType riêng nhưng vẫn là loại đã khai báo, không phải lý thuyết.
_DECLARED_TYPE_PREFIXES: Tuple[Tuple[str, Tuple[str, ...]], ...] = (
    ("THEORY", ("lý thuyết", "theory")),
    ("PRACTICE", ("thực hành", "practice")),
    ("MINI_PROJECT", ("mini project", "mini-project", "mini_project")),
    ("HACKATHON", ("hackathon",)),
    ("FINAL_PROJECT", ("dự án", "đồ án", "project", "capstone", "final project", "final_project")),
    ("EXAM", ("thi ", "midterm", "final exam", "exam")),
    ("TEST", ("kiểm tra",)),
    ("ORIENTATION", ("định hướng", "orientation", "khai giảng")),
)


# Hai loại đã khai báo nhưng KHÔNG tự chọn luồng sinh học liệu (tên buổi chọn, như khi chưa có khai báo):
# "TEST" ("Kiểm tra") và "COMBINED" (ghép lý thuyết với thực hành). Cả hai đều không có quiz đầu/cuối giờ.
_FLOW_BY_TITLE = ("TEST", "COMBINED")
# Dấu gạch chỉ tạo loại ghép khi hai vế là lý thuyết và thực hành, nên "mini-project" vẫn là một loại.
_COMBINED_SEPARATORS = re.compile(r"\s*(?:[+/,;&–—-]|\bvà\b)\s*")


def _is_combined_type(value: str) -> bool:
    """"Lý thuyết + Thực hành" và các cách viết tương tự (thứ tự bất kỳ)."""
    parts = _COMBINED_SEPARATORS.split(value)
    return all(
        any(part.startswith(prefixes) for part in parts)
        for kind, prefixes in _DECLARED_TYPE_PREFIXES if kind in ("THEORY", "PRACTICE")
    )


def flow_session_type(session_data: Dict[str, Any]) -> Optional[str]:
    """Loại khai báo dùng để chọn luồng; None nếu phải suy từ tên buổi (không khai báo, "Kiểm tra", loại ghép)."""
    declared = declared_session_type(session_data)
    return None if declared in _FLOW_BY_TITLE else declared


def declared_session_type(session_data: Dict[str, Any]) -> Optional[str]:
    """
    Loại buổi PM khai báo (một khoá của `_DECLARED_TYPE_PREFIXES` hoặc "COMBINED"), None nếu PM không ghi hoặc ghi giá trị lạ.

    Loại đã khai báo THẮNG từ khoá trong tên buổi ("REST API best practice" ghi "Lý thuyết" là buổi lý thuyết);
    chỉ khi trả None mới suy từ tên. `type_missing` đánh dấu giá trị mặc định bộ đọc PM tự điền.
    """
    fields = [] if session_data.get("type_missing") else ["session_type"]
    for field in fields + ["session_code"]:
        value = " ".join(str(session_data.get(field, "") or "").split()).casefold()
        if value == "thi":
            return "EXAM"
        if _is_combined_type(value):
            return "COMBINED"
        for kind, prefixes in _DECLARED_TYPE_PREFIXES:
            if value.startswith(prefixes):
                return kind
    return None


def detect_session_type(session_data: Dict[str, Any]) -> SessionType:
    """
    Detects the explicit SessionType based on session title, type field, or metadata.
    """
    declared = flow_session_type(session_data)
    if declared is not None:
        # Buổi thi không có SessionType riêng: như trước, không bỏ bớt phần học liệu nào của buổi.
        if declared == "EXAM":
            return SessionType.THEORY
        return SessionType.FINAL_PROJECT if declared == "HACKATHON" else SessionType[declared]

    title = str(session_data.get("session_title", "") or session_data.get("title", "")).lower()
    # Chi tiết của LESSON (mô tả PM) chỉ được xét khi người gọi truyền tường minh khoá
    # `lesson_details`. Cố ý KHÔNG đọc khoá "details" của dict buổi học: phân loại buổi
    # (quyết định bỏ quiz/bài thực hành) giữ nguyên như trước.
    lesson_details = str(session_data.get("lesson_details", "") or "").lower()
    
    explicit_code = str(session_data.get("session_code", "")).upper().strip()
    if explicit_code in SessionType.__members__:
        return SessionType[explicit_code]

    raw_type = str(session_data.get("session_type", "")).lower().strip()

    # Buổi định hướng xét TRƯỚC các loại khác: tên buổi định hướng thường kèm chữ
    # "giới thiệu"/"tổng quan" về lộ trình hoặc sản phẩm, dễ bị luật khác bắt nhầm.
    orientation_keywords = get_orientation_keywords()
    if (
        any(kw in title for kw in orientation_keywords)
        or any(kw in raw_type for kw in orientation_keywords)
        or any(kw in lesson_details for kw in orientation_keywords)
    ):
        return SessionType.ORIENTATION

    if any(kw in title for kw in ["dự án cuối khóa", "capstone", "final project", "đồ án cuối môn"]):
        return SessionType.FINAL_PROJECT
    elif any(kw in title for kw in ["mini project", "mini-project", "tiểu luận"]):
        return SessionType.MINI_PROJECT
    elif has_any_term(title, ["thực hành", "practice", "lab", "luyện tập"]):
        return SessionType.PRACTICE
        
    return SessionType.THEORY


def is_orientation_lesson(
    lesson_title: str, lesson_details: str = "", session_kind: Any = "", is_first_lesson: Any = False
) -> bool:
    """
    NGUỒN DUY NHẤT trả lời "lesson này có phải bài định hướng không".

    Bộ sinh bài đọc, vòng thử lại của reviewer và validator chạy sau đều phải gọi hàm
    này. Trước đây mỗi nơi tự đoán: classifier giữ một bản sao danh sách tín hiệu riêng,
    reviewer truyền `lesson_type = session_kind`, mà `detect_session_type` trả NGAY loại
    tường minh ("THEORY") và bỏ qua tiêu đề; còn validator chạy sau lại chỉ có tiêu đề.
    Kết quả: cùng một bài, nơi sinh coi là bài lập trình, nơi kiểm coi là định hướng.

    KS26: khi đã biết loại buổi (`session_kind`), chỉ buổi khai báo ORIENTATION được đi luồng định
    hướng; tiêu đề/chi tiết lesson không đổi được điều đó. Chỉ khi không có loại buổi (công cụ độc
    lập như cổng kiểm) mới xét từ khoá định hướng (`get_orientation_keywords()`) trong tiêu đề/chi
    tiết, trừ lesson đầu môn (`is_first_lesson`), vốn là bài đọc thường có khối định hướng riêng.
    """
    kind = str(getattr(session_kind, "value", session_kind) or "").upper().strip()
    if kind in SessionType.__members__:
        return kind == SessionType.ORIENTATION.value
    if is_first_lesson:
        return False
    return (
        detect_session_type({"session_title": lesson_title or "", "lesson_details": lesson_details or ""})
        is SessionType.ORIENTATION
    )


def is_theory_session(session: Dict[str, Any]) -> bool:
    """Buổi lý thuyết: theo loại PM khai báo; không khai báo thì không phải thi, dự án, thực hành hay định hướng theo tên."""
    declared = declared_session_type(session)
    if declared is not None:
        return declared == "THEORY"
    # Import tại chỗ: cli.curriculum_parser cũng import module này.
    from cli.curriculum_parser import is_exam_session, is_practice_session, is_project_or_hackathon_session

    return not (
        is_exam_session(session)
        or is_project_or_hackathon_session(session)
        or is_practice_session(session)
        or detect_session_type(session) is not SessionType.THEORY
    )


def quiz_skip_reason(session: Dict[str, Any]) -> str:
    """Vì sao buổi không có quiz đầu/cuối giờ (chỉ dùng khi `is_theory_session` trả False)."""
    if declared_session_type(session) == "COMBINED":
        return f"PM ghi hình thức ghép '{session.get('session_type')}', không tính là buổi lý thuyết"
    if declared_session_type(session) is not None and not session.get("type_missing"):
        return f"PM ghi hình thức '{session.get('session_type') or session.get('session_code', '')}', không phải buổi lý thuyết"
    kind = detect_session_type(session)
    label = {SessionType.PRACTICE: "buổi thực hành", SessionType.ORIENTATION: "buổi định hướng",
             SessionType.MINI_PROJECT: "buổi mini project", SessionType.FINAL_PROJECT: "buổi dự án"}.get(
                 kind, "buổi thi hoặc dự án")
    return f"PM không ghi hình thức nhận ra được, tên buổi cho thấy đây là {label}"


def first_theory_lesson(all_sessions: List[Dict[str, Any]]) -> Optional[Tuple[str, str]]:
    """
    (session_id, lesson_id) của lesson đầu môn: lesson đầu tiên của buổi lý thuyết đầu tiên.
    `all_sessions` phải là TOÀN BỘ PM, không phải danh sách đã lọc theo --session.
    """
    for session in all_sessions:
        lessons = session.get("lessons") or []
        if lessons and is_theory_session(session):
            return session["session_id"], lessons[0]["lesson_id"]
    return None


def session_quiz_sets(all_sessions: List[Dict[str, Any]], session_id: str) -> Tuple[str, ...]:
    """
    Các bộ quiz của buổi `session_id`: chỉ buổi lý thuyết có quiz; buổi lý thuyết đầu tiên chưa có bài cũ nên chỉ
    có bộ cuối giờ. `all_sessions` phải là TOÀN BỘ PM, không phải danh sách đã lọc theo --session.
    """
    has_previous = False
    for session in all_sessions:
        theory = is_theory_session(session)
        if session["session_id"] == session_id:
            if not theory:
                return ()
            return ("entrance_quiz", "exit_quiz") if has_previous else ("exit_quiz",)
        has_previous = has_previous or theory
    return ()


# ─────────────────────────────────────────────────────────────────────────────
# Phần học liệu cấp lesson được sinh cho từng loại buổi
# ─────────────────────────────────────────────────────────────────────────────
#
# Trước đây chính sách này nằm rải rác dưới dạng if-else lặp lại trong 4 pipeline
# của core/graph.py, mỗi nơi một bản sao cùng một điều kiện. Thêm một loại tài
# nguyên mới là phải nhớ sửa đủ 4 chỗ. Gom về một bảng khai báo để đọc được chính
# sách trong một cái nhìn và sửa ở đúng một nơi.
#
# None nghĩa là KHÔNG giới hạn: sinh mọi phần mà người dùng yêu cầu.
SESSION_KIND_PARTS: Dict[SessionType, Optional[Tuple[str, ...]]] = {
    # Buổi định hướng chưa dạy kiến thức chuyên môn nào, nên không có gì để khảo
    # thí: không quiz, không bài thực hành, không câu hỏi đọc hiểu.
    SessionType.ORIENTATION: ("html", "slide", "video_script"),
    SessionType.THEORY: None,
    SessionType.PRACTICE: None,
    SessionType.MINI_PROJECT: None,
    SessionType.FINAL_PROJECT: None,
}


def allowed_parts_for(session_kind: Any) -> Optional[Tuple[str, ...]]:
    """
    Trả về bộ phần học liệu được phép sinh cho loại buổi này, hoặc None nếu không
    giới hạn. Loại buổi lạ cũng trả None: không nhận ra thì sinh đầy đủ còn hơn là
    âm thầm bỏ bớt tài nguyên của một buổi học bình thường.
    """
    if isinstance(session_kind, SessionType):
        return SESSION_KIND_PARTS.get(session_kind)
    try:
        return SESSION_KIND_PARTS.get(SessionType(str(session_kind).upper().strip()))
    except ValueError:
        return None


def is_part_allowed(session_kind: Any, part: str) -> bool:
    """Phần học liệu `part` có được sinh cho loại buổi này không."""
    allowed = allowed_parts_for(session_kind)
    return True if allowed is None else part in allowed
