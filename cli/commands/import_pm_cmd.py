"""
cli/commands/import_pm_cmd.py
CLI handler nhập PM thô KS26 vào template PM của agent (--import-pm).
"""

import json
import re
from pathlib import Path

from cli.curriculum_parser import parse_program_structure_from_ptit
from core.pm_ks26_importer import import_ks26_pm


def handle_import_pm(args):
    """Nhập PM thô KS26 (không gọi LLM) và xuất Excel + Markdown theo template PM."""
    print("\n=======================================================")
    print(">>> Nhập PM thô KS26 vào template PM của agent <<<")
    print("=======================================================")

    config_path = Path(args.pm_config)
    if not config_path.exists():
        print(f"Lỗi: Không tìm thấy file cấu hình tại {config_path}")
        return
    try:
        with open(config_path, "r", encoding="utf-8") as f:
            config_data = json.load(f)
    except Exception as err:
        print(f"Lỗi khi đọc file cấu hình: {err}")
        return

    curriculum_excel = config_data.get("curriculum_excel_path")
    course_id = config_data.get("course_id")
    student_profile = config_data.get("student_profile", {})
    tech_stack = config_data.get("tech_stack")
    tech_stack_versions = config_data.get("tech_stack_versions", {})
    coding_standards = config_data.get("coding_standards", "")

    if tech_stack_versions:
        tech_stack_display = ", ".join(f"{lib} {ver}" for lib, ver in tech_stack_versions.items())
        if coding_standards:
            tech_stack_display += f" ({coding_standards})"
    else:
        tech_stack_display = tech_stack or ""

    if not tech_stack_display.strip():
        print("Lỗi: Thiếu 'tech_stack' trong file cấu hình JSON. Hệ thống KHÔNG tự động fallback công nghệ.")
        return
    if not curriculum_excel or not course_id:
        print("Lỗi: Thiếu 'curriculum_excel_path' hoặc 'course_id' trong file cấu hình.")
        return

    course_info = parse_program_structure_from_ptit(curriculum_excel, course_id)
    if not course_info:
        print(f"Không tìm thấy thông tin môn {course_id} trong tệp Excel {curriculum_excel}")
        return

    raw_name = course_info["course_name"]
    match = re.search(r'\(([^)]+)\)', raw_name)
    vi_name = match.group(1).strip() if match else raw_name.strip()
    course_dir_name = vi_name.replace(" ", "_").replace("-", "_").replace("/", "_")
    output_dir = Path("output") / "pms" / course_dir_name

    try:
        xlsx_path, md_path = import_ks26_pm(
            curriculum_excel, course_id, student_profile, tech_stack_display,
            str(output_dir), args.output_pm_name,
        )
    except ValueError as err:
        print(f"Lỗi: {err}")
        return

    print("Nhập PM thô thành công!")
    print(f"  - Bản thảo Markdown: {md_path}")
    print(f"  - Tệp Excel PM: {xlsx_path}")
