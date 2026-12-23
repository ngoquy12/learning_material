"""
scripts/scaffold_course_resources.py

Tạo toàn bộ cấu trúc thư mục và file tài nguyên rỗng (placeholder scaffolding)
cho một môn học dựa trên file PM Excel / Markdown chi tiết.
"""

import os
import re
import sys
from pathlib import Path
import openpyxl

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # chạy trực tiếp: tìm được gói agents
from agents.creators.homework_creator import LEVEL_PREFIXES  # noqa: E402
from cli.curriculum_parser import lesson_dir_for, session_dir_for  # noqa: E402
from core.course_layout import LayoutError, file_name, folder_name  # noqa: E402
from core.course_migration import LegacyLayoutError, ensure_ks26_layout  # noqa: E402
from core.session_types import declared_session_type, session_quiz_sets  # noqa: E402

try:
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')
except Exception:
    pass

def sanitize_name(name: str) -> str:
    if not name:
        return ""
    cleaned = re.sub(r'[\\/:*?"<>|]', '-', name)
    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
    return cleaned

def split_numbered_title(kind: str, title: str, fallback_id: str) -> tuple[str, str]:
    """("Lesson 01", "Biến") từ "Lesson 1: Biến"; tiêu đề không mang số thì dùng `fallback_id`."""
    title = sanitize_name(title)
    match = re.match(rf"^{kind}\s*(\d+)[\s:.-]*", title, re.IGNORECASE)
    if not match:
        return fallback_id, title
    return f"{kind} {int(match.group(1)):02d}", title[match.end():]

def create_empty_file(file_path: Path, header_comment: str = ""):
    file_path.parent.mkdir(parents=True, exist_ok=True)
    if not file_path.exists():
        with open(file_path, "w", encoding="utf-8") as f:
            if header_comment:
                f.write(header_comment.strip() + "\n")
            else:
                f.write("")

def parse_pm_excel(excel_path: str):
    wb = openpyxl.load_workbook(excel_path)
    ws = wb.active

    sessions = []
    current_session = None

    for r in range(6, ws.max_row + 1):
        vals = [ws.cell(r, c).value for c in range(1, 11)]
        if not any(vals):
            continue

        sess_col = vals[0]
        ht_col = vals[1]
        stitle_col = vals[3]
        ltitle_col = vals[4]

        if sess_col and str(sess_col).strip():
            if current_session:
                sessions.append(current_session)
            current_session = {
                "session_num": str(sess_col).strip(),
                "hinh_thuc": str(ht_col).strip() if ht_col else "Lý thuyết",
                "type_missing": not ht_col,
                "session_title": str(stitle_col).strip() if stitle_col else str(sess_col).strip(),
                "lessons": []
            }

        if current_session and ltitle_col and str(ltitle_col).strip():
            lt_str = str(ltitle_col).strip()
            if "Lý thuyết" in current_session["hinh_thuc"] or lt_str.lower().startswith("lesson"):
                current_session["lessons"].append(lt_str)

    if current_session:
        sessions.append(current_session)

    return sessions

def scaffold_course_resources(excel_path: str, output_base_dir: str = None):
    p_excel = Path(excel_path).resolve()
    if not p_excel.exists():
        raise FileNotFoundError(f"Không tìm thấy file Excel PM: {excel_path}")

    # Default: Scaffold inside the exact parent directory where the PM Excel file lives
    if output_base_dir:
        course_root = Path(output_base_dir).resolve()
    else:
        if p_excel.parent.name in ["output", "pms"]:
            course_name = p_excel.stem.replace("PM_", "").replace("PM_Generated_", "").replace("_Updated", "")
            course_root = p_excel.parent / sanitize_name(course_name)
        elif p_excel.parent.name == "CLO-PLO":
            course_root = p_excel.parent / sanitize_name(p_excel.stem)
        else:
            course_root = Path("output/pms") / sanitize_name(p_excel.stem)

    ensure_ks26_layout(course_root)  # kiểm trước khi tạo: khung tên mới cạnh thư mục cũ làm bước chuyển đổi báo xung đột
    course_root.mkdir(parents=True, exist_ok=True)
    course_name = course_root.name

    print(f"\n[Scaffold Engine] Khởi tạo cấu trúc tài nguyên cho môn học: '{course_name}'")
    print(f"  - Thư mục khóa học: {course_root.resolve()}")

    sessions = parse_pm_excel(excel_path)
    print(f"  - Tổng số Session cần khởi tạo: {len(sessions)} buổi\n")

    # Loại buổi cho quiz buổi: cùng quy tắc với pipeline.
    quiz_sessions = [
        {"session_id": s["session_num"], "session_type": s["hinh_thuc"], "type_missing": s["type_missing"],
         "title": s["session_title"], "lessons": []}
        for s in sessions
    ]

    total_files_created = 0
    total_dirs_created = 0

    for s_idx, session in enumerate(sessions, 1):
        s_num = session["session_num"]
        s_ht = session["hinh_thuc"]
        s_title = session["session_title"]
        lessons = session["lessons"]

        # Cùng cách tìm thư mục với pipeline: buổi đã có thư mục đánh số thì dùng lại, không tạo thư mục thứ hai theo tên tiếng Việt.
        _, clean_title = split_numbered_title("Session", s_title, s_num)
        session_dir = session_dir_for(course_root, {"session_id": sanitize_name(s_num), "title_en": clean_title})
        session_folder_name = session_dir.name
        session_dir.mkdir(parents=True, exist_ok=True)
        total_dirs_created += 1

        print(f"  📁 [{s_num}] {session_folder_name} ({s_ht})")

        # -------------------------------------------------------------
        # 1. PHÂN LOẠI THEO HÌNH THỨC BUỔI HỌC
        # -------------------------------------------------------------
        # Hình thức ghép lý thuyết + thực hành là buổi thực hành, như pipeline.
        combined = declared_session_type({"session_type": s_ht}) == "COMBINED"
        if combined:
            print(f"    Hình thức ghép '{s_ht}': dựng như buổi thực hành.")

        if "Lý thuyết" in s_ht and not combined:
            # Session-level files
            create_empty_file(session_dir / folder_name("slide_pptx") / "outline_bai_giang.md", f"# Đề cương Slide bài giảng: {session_folder_name}\n")
            create_empty_file(session_dir / folder_name("slide_html") / "slides.html", f"<!-- Bài giảng trên lớp: {session_folder_name} -->")
            create_empty_file(session_dir / "Visualizer" / "index.html", f"<!-- Visualizer: {session_folder_name} -->\n")
            
            # Quiz của buổi: mỗi bộ (đầu giờ, cuối giờ) một thư mục
            quiz_sets = session_quiz_sets(quiz_sessions, s_num)
            for kind, label in (("entrance_quiz", "đầu giờ"), ("exit_quiz", "cuối giờ")):
                if kind not in quiz_sets:
                    continue
                quiz_dir = session_dir / folder_name(kind)
                create_empty_file(quiz_dir / file_name(kind, "md"), f"# Quiz {label}: {session_folder_name}\n")
                create_empty_file(quiz_dir / file_name(kind, "json"), "[]\n")
            # Bài thực hành: MỘT lab_guide.md cấp buổi (không còn bài thực hành theo lesson)
            create_empty_file(session_dir / folder_name("lab_guide") / "lab_guide.md", f"# Hướng dẫn thực hành: {session_folder_name}\n")
            total_files_created += 4 + 2 * len(quiz_sets)

            # Bài tập: 15 bài theo cấp độ + bài 16 tổng hợp trên lớp (chỉ đề + tiêu chí) + tiêu chí tổng hợp ở gốc
            hw_dir = session_dir / folder_name("homework")
            hw_dir.mkdir(parents=True, exist_ok=True)
            create_empty_file(hw_dir / "tieu_chi_danh_gia.md", f"# Bảng tiêu chí đánh giá tổng hợp: {session_folder_name}\n")
            total_files_created += 1

            # Tiền tố thư mục bài lấy từ một nguồn duy nhất của bộ sinh: `N_co_ban_K_...`, bài 16 là bài tổng hợp trên lớp.
            hw_slugs = sorted(LEVEL_PREFIXES.items())
            for hw_idx, hw_slug in hw_slugs:
                sub_hw = hw_dir / hw_slug
                create_empty_file(sub_hw / "de_bai_bai_tap.md", f"# Đề bài tập {hw_idx}: {session_folder_name}\n")
                create_empty_file(sub_hw / "tieu_chi_cham_diem_ai.md", f"# Tiêu chí chấm điểm (AI) bài {hw_idx}: {session_folder_name}\n")
                total_files_created += 2
                total_dirs_created += 1

            # Lesson-level files (3 thư mục chuẩn: reading, reading_questions, lesson_quiz)
            for l_idx, lesson_title in enumerate(lessons, 1):
                lesson_id, clean_lesson = split_numbered_title("Lesson", lesson_title, f"Lesson {l_idx:02d}")
                lesson_dir = lesson_dir_for(session_dir, {"lesson_id": lesson_id, "title_en": clean_lesson})
                lesson_folder_name = lesson_dir.name
                lesson_dir.mkdir(parents=True, exist_ok=True)
                total_dirs_created += 1

                create_empty_file(lesson_dir / folder_name("reading") / "reading.html", f"<!-- Bài đọc: {lesson_folder_name} -->\n")
                create_empty_file(lesson_dir / folder_name("reading_questions") / "reading_questions.md", f"# Câu hỏi bài đọc: {lesson_folder_name}\n")
                create_empty_file(lesson_dir / folder_name("lesson_quiz") / "quiz.md", f"# Quiz lesson: {lesson_folder_name}\n")
                create_empty_file(lesson_dir / folder_name("lesson_quiz") / "quiz.json", "[]\n")
                total_files_created += 4

        elif combined or "Thực hành" in s_ht:
            practice_dir = session_dir / folder_name("practice_exercises")
            practice_dir.mkdir(parents=True, exist_ok=True)
            create_empty_file(practice_dir / "tieu_chi_danh_gia.md", f"# Bảng tiêu chí đánh giá thực hành: {session_folder_name}\n")
            total_files_created += 1
            for i, level_label in enumerate(["de", "trung_binh", "kha", "gioi", "xuat_sac"], 1):
                ex_folder = practice_dir / f"{i}_bai_tap_muc_do_{level_label}"
                create_empty_file(ex_folder / "de_bai_thuc_hanh.md", f"# Đề bài thực hành mức {level_label.title()}: {session_folder_name}\n")
                create_empty_file(ex_folder / "tieu_chi_cham_diem_ai.md", f"# Tiêu chí chấm điểm (AI): {session_folder_name}\n")
                total_files_created += 2
                total_dirs_created += 1

        elif "Mini project" in s_ht:
            test_dir = session_dir / folder_name("entrance_test")
            for i in range(1, 5):
                create_empty_file(test_dir / f"bai_kiem_tra_{i:02d}_archetype_{i}.md", f"# Bài kiểm tra đầu giờ {i}: {session_folder_name}\n")
                total_files_created += 1

            create_empty_file(session_dir / folder_name("srs") / "tai_lieu_dac_ta_yeu_cau_srs.md", f"# Tài liệu đặc tả yêu cầu (SRS): {session_folder_name}\n")
            mp_dir = session_dir / folder_name("mini_project")
            create_empty_file(mp_dir / "de_bai_mini_project.md", f"# Đề bài Mini Project: {session_folder_name}\n")
            create_empty_file(mp_dir / "tieu_chi_cham_diem_ai.md", f"# Tiêu chí chấm điểm (AI): {session_folder_name}\n")
            total_files_created += 3

        elif "Project" in s_ht:
            create_empty_file(session_dir / folder_name("srs") / "tai_lieu_dac_ta_yeu_cau_srs.md", f"# Tài liệu đặc tả yêu cầu Capstone Project (SRS): {session_folder_name}\n")
            mp_dir = session_dir / folder_name("mini_project")
            create_empty_file(mp_dir / "de_bai_mini_project.md", f"# Đề bài Capstone Project: {session_folder_name}\n")
            create_empty_file(mp_dir / "tieu_chi_cham_diem_ai.md", f"# Tiêu chí chấm điểm (AI): {session_folder_name}\n")
            total_files_created += 3

        elif "Thi" in s_ht or "giữa môn" in s_ht or "cuối môn" in s_ht or "MIDTERM" in s_ht or "FINAL" in s_ht:
            create_empty_file(session_dir / folder_name("exam_practical") / "de_thi_thuc_hanh.md", f"# Đề thi thực hành: {session_folder_name}\n")
            create_empty_file(session_dir / folder_name("exam_practical") / "exam.md", f"# Đề thi thực hành: {session_folder_name}\n")
            create_empty_file(session_dir / folder_name("exam_mcq") / "de_thi_trac_nghiem.json", "[]\n")
            create_empty_file(session_dir / folder_name("exam_oral") / "cau_hoi_van_dap.md", f"# Câu hỏi vấn đáp: {session_folder_name}\n")
            create_empty_file(session_dir / "Hướng dẫn chấm và Đáp án" / "grading_guide.md", f"# Hướng dẫn chấm và Đáp án: {session_folder_name}\n")
            create_empty_file(session_dir / "Tiêu chí đánh giá" / "rubric.md", f"# Tiêu chí đánh giá bài thi: {session_folder_name}\n")
            total_files_created += 6

    print(f"\n✅ [Hoàn tất] Đã khởi tạo thành công cấu trúc cho toàn bộ môn học!")
    print(f"  - Thư mục: {course_root.resolve()}")
    print(f"  - Tổng số Session: {len(sessions)}")
    print(f"  - Tổng số Thư mục con đã tạo: {total_dirs_created}")
    print(f"  - Tổng số File tài nguyên rỗng đã tạo: {total_files_created}")

if __name__ == "__main__":
    excel_file = "output/pms/Phát_triển_ứng_dụng_web/PM_IT106.xlsx"
    if len(sys.argv) > 1:
        excel_file = sys.argv[1]
    try:
        scaffold_course_resources(excel_file)
    except (LayoutError, LegacyLayoutError) as exc:
        print(f"Lỗi: {exc}")
        sys.exit(1)
